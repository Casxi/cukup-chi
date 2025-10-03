"""
TheMealDB adapter with caching and ingredient-variants union search.
Docs: https://www.themealdb.com/api.php
"""
# app/adapters/themealdb.py
from typing import List, Dict, Any, Optional, Set
import httpx, asyncio
from urllib.parse import quote_plus
from ..cache import get_json, set_json

BASE = "https://www.themealdb.com/api/json/v1/1"

VARIANTS = {
    "feta": ["feta", "feta cheese"],
    "green onion": ["green onion", "scallion", "spring onion"],
    "cilantro": ["cilantro", "coriander"],
    "chickpea": ["chickpea", "garbanzo bean"],
    "bell pepper": ["bell pepper", "capsicum"],
}

def _variants_for(ing: str) -> List[str]:
    ing_l = (ing or "").strip().lower()
    return VARIANTS.get(ing_l, [ing_l])

async def _filter_one(ing_term: str, cache_client) -> List[Dict[str, Any]]:
    ck = f"tmdb:filter:{ing_term}"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    q = quote_plus(ing_term).replace("+", "_")
    url = f"{BASE}/filter.php?i={q}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    meals = data.get("meals") or []
    await set_json(cache_client, ck, meals, ex=6*3600)
    return meals

async def _filter_area(area: str, cache_client) -> Set[str]:
    area_norm = area.strip().title()  # "chinese" -> "Chinese"
    ck = f"tmdb:area:{area_norm}"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return set(cached)
    url = f"{BASE}/filter.php?a={quote_plus(area_norm)}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    ids = [m["idMeal"] for m in (data.get("meals") or []) if m.get("idMeal")]
    await set_json(cache_client, ck, ids, ex=12*3600)
    return set(ids)


async def _get_json(url: str, *, retries: int = 2, timeout: float = 15.0) -> Optional[Dict[str, Any]]:
    """
    Robust GET that tolerates transient HTML/empty responses from TheMealDB.
    Returns parsed JSON dict or None on failure.
    """
    backoff = 0.5
    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                r = await client.get(url)
                # If the upstream is flaky, this raises on 4xx/5xx
                r.raise_for_status()
                # Some failures return HTML; guard before .json()
                ctype = r.headers.get("content-type", "")
                if "application/json" not in ctype and "json" not in ctype:
                    # Not JSON — treat as transient failure
                    raise ValueError(f"Non-JSON content-type: {ctype}")
                return r.json()
        except Exception:
            if attempt < retries:
                await asyncio.sleep(backoff)
                backoff *= 2
            else:
                return None


# --- NEW: lists (meta) ---
async def list_categories(cache_client) -> List[str]:
    ck = "tmdb:list:categories:v1"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    url = f"{BASE}/list.php?c=list"
    data = await _get_json(url)
    if not data:
        return []
    cats = [c["strCategory"] for c in (data.get("meals") or []) if c.get("strCategory")]
    # Cache only good data
    if cats:
        await set_json(cache_client, ck, cats, ex=24*3600)
    return cats


async def list_areas(cache_client) -> List[str]:
    ck = "tmdb:list:areas:v1"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    url = f"{BASE}/list.php?a=list"
    data = await _get_json(url)
    if not data:
        return []
    areas = [a["strArea"] for a in (data.get("meals") or []) if a.get("strArea")]
    if areas:
        await set_json(cache_client, ck, areas, ex=24*3600)
    return areas

# --- NEW: filters ---
async def filter_by_category(category: str, cache_client) -> List[Dict[str, Any]]:
    if not category:
        return []
    cat_norm = category.strip()
    ck = f"tmdb:filter:c:v1:{cat_norm}"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    url = f"{BASE}/filter.php?c={quote_plus(cat_norm)}"
    data = await _get_json(url)
    meals = (data or {}).get("meals") or []
    # Cache only valid lists
    if meals:
        await set_json(cache_client, ck, meals, ex=12*3600)
    return meals

async def filter_by_area(area: str, cache_client) -> List[Dict[str, Any]]:
    if not area:
        return []
    area_norm = area.strip().title()  # "chinese" -> "Chinese"
    ck = f"tmdb:filter:a:v1:{area_norm}"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    url = f"{BASE}/filter.php?a={quote_plus(area_norm)}"
    data = await _get_json(url)
    meals = (data or {}).get("meals") or []
    if meals:
        await set_json(cache_client, ck, meals, ex=12*3600)
    return meals


async def random_meal(cache_client) -> dict | None:
    """Get one random meal (free endpoint), prime detail cache if good."""
    url = f"{BASE}/random.php"
    data = await _get_json(url)
    meal = ((data or {}).get("meals") or [None])[0]
    if not meal:
        return None
    mid = meal.get("idMeal")
    if mid:
        # prime detail cache so hydration is instant later
        await set_json(cache_client, f"tmdb:detail:{mid}", meal, ex=24*3600)
    return meal

async def random_selection(cache_client, n: int = 10) -> list[str]:
    """Return up to n unique random meal IDs by calling /random.php repeatedly."""
    ids, seen = [], set()
    # Try a bit more than n to avoid duplicates
    for _ in range(n * 3):
        m = await random_meal(cache_client)
        if not m:
            continue
        mid = m.get("idMeal")
        if mid and mid not in seen:
            seen.add(mid)
            ids.append(mid)
            if len(ids) >= n:
                break
    return ids


async def search_by_ingredients(
    ingredients: List[str],
    cache_client,
    limit: int = 20,
    cuisines: Optional[List[str]] = None,
    min_match: int = 2,
) -> List[Dict[str, Any]]:
    if not ingredients:
        return []

    # stable cache key for the whole pantry request
    tokens = sorted({(t or "").strip().lower() for t in ingredients if t and t.strip()})
    qkey = f"tmdb:q:{'|'.join(tokens)}:{'|'.join(sorted((c or '').strip().lower() for c in (cuisines or [])))}:{min_match}"
    cached = await get_json(cache_client, qkey)
    if cached is not None:
        return [{"idMeal": mid} for mid in cached[: (limit or 20)]]

    # per-ingredient ID sets (union of its variants)
    per_ing_sets: List[Set[str]] = []
    for raw in tokens:
        ids_for_ing: Set[str] = set()
        for term in _variants_for(raw):
            for m in await _filter_one(term, cache_client):
                mid = m.get("idMeal")
                if mid:
                    ids_for_ing.add(mid)
        per_ing_sets.append(ids_for_ing)

    # optional cuisine narrowing via Area
    area_ids: Set[str] = set()
    if cuisines:
        # take the first cuisine only for now (e.g., "Chinese")
        area_ids = await _filter_area(cuisines[0], cache_client)

    # 1) intersection across ingredients (requires all)
    intersection_ids = set.intersection(*per_ing_sets) if per_ing_sets else set()
    if area_ids:
        intersection_ids &= area_ids

    if intersection_ids:
        ranked_ids = sorted(intersection_ids)[: (limit or 20)]
        await set_json(cache_client, qkey, ranked_ids, ex=2*3600)
        return [{"idMeal": mid} for mid in ranked_ids]

    # 2) fallback: union ranked by how many ingredients matched, but enforce min_match
    hits: Dict[str, int] = {}
    union_ids: Set[str] = set()
    for s in per_ing_sets:
        for mid in s:
            union_ids.add(mid)
            hits[mid] = hits.get(mid, 0) + 1

    # constrain to area if provided
    if area_ids:
        union_ids &= area_ids

    threshold = min(max(min_match, 1), max(len(tokens), 1))
    filtered = [mid for mid in union_ids if hits.get(mid, 0) >= threshold]
    ranked_ids = sorted(filtered, key=lambda mid: (-hits.get(mid, 0), mid))[: (limit or 20)]

    # if still empty, last resort: top hits regardless of threshold (so you get something)
    if not ranked_ids and union_ids:
        ranked_ids = sorted(union_ids, key=lambda mid: (-hits.get(mid, 0), mid))[: (limit or 20)]

    await set_json(cache_client, qkey, ranked_ids, ex=2*3600)
    return [{"idMeal": mid} for mid in ranked_ids]


async def get_detail(meal_id: str, cache_client) -> Dict[str, Any]:
    ck = f"tmdb:detail:{meal_id}"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    url = f"{BASE}/lookup.php?i={meal_id}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    meals = data.get("meals") or []
    detail = meals[0] if meals else {}
    await set_json(cache_client, ck, detail, ex=24*3600)
    return detail

def extract_ingredients(detail: Dict[str, Any]) -> List[str]:
    out = []
    for i in range(1, 21):
        ing = detail.get(f"strIngredient{i}")
        if ing and ing.strip():
            out.append(ing.strip())
    return out

def map_detail(detail: Dict[str, Any]) -> Dict[str, Any]:
    ings = extract_ingredients(detail)
    return {
        "id": detail.get("idMeal"),
        "title": detail.get("strMeal"),
        "cuisines": [detail.get("strArea")] if detail.get("strArea") else [],
        "diet_tags": [],  # not provided by API
        "time_minutes": None,  # not provided
        "ingredients": ings,
        "steps": [detail.get("strInstructions")] if detail.get("strInstructions") else [],
        "thumb": detail.get("strMealThumb"),
        "source": detail.get("strSource") or detail.get("strYoutube"),
    }

async def get_all_ingredients(cache_client) -> List[str]:
    """
    Get all unique ingredients from TheMealDB by sampling recipes
    """
    ck = "tmdb:all_ingredients"
    cached = await get_json(cache_client, ck)
    if cached is not None:
        return cached
    
    # Get a large sample of recipes to extract ingredients from
    all_ingredients = set()
    
    # Sample from different categories to get diverse ingredients
    categories = ["Beef", "Chicken", "Seafood", "Vegetarian", "Dessert", "Pasta", "Pork"]
    
    for category in categories:
        try:
            meals = await filter_by_category(category, cache_client)
            # Sample up to 50 recipes per category
            for meal in meals[:50]:
                meal_id = meal.get("idMeal")
                if meal_id:
                    detail = await get_detail(meal_id, cache_client)
                    ingredients = extract_ingredients(detail)
                    for ing in ingredients:
                        if ing and ing.strip():
                            all_ingredients.add(ing.strip())
        except Exception as e:
            print(f"Error sampling ingredients from category {category}: {e}")
            continue
    
    # Also get some random recipes for more variety
    try:
        random_ids = await random_selection(cache_client, n=100)
        for meal_id in random_ids:
            detail = await get_detail(meal_id, cache_client)
            ingredients = extract_ingredients(detail)
            for ing in ingredients:
                if ing and ing.strip():
                    all_ingredients.add(ing.strip())
    except Exception as e:
        print(f"Error sampling random ingredients: {e}")
    
    # Convert to sorted list
    ingredients_list = sorted(list(all_ingredients))
    
    # Cache for 24 hours
    await set_json(cache_client, ck, ingredients_list, ex=24*3600)
    return ingredients_list
