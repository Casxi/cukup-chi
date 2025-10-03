from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv
import os

from .scorer import norm, score_recipe
from .adapters import themealdb
from .cache import create_redis
from .icon_service import icon_service

load_dotenv()

PORT = int(os.getenv("PORT", "8001"))
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

app = FastAPI(title="FridgeWiz API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Prefs(BaseModel):
    cuisines: List[str] = []
    diet_tags: List[str] = []
    max_time: Optional[int] = None
    avoid: List[str] = []

class SuggestReq(BaseModel):
    pantry: List[str]
    prefs: Prefs = Prefs()
    top_k: int = 5
    provider: str = "themealdb"

class BrowseReq(BaseModel):
    category: Optional[str] = None
    area: Optional[str] = None
    top_k: int = 12

CACHE = None

@app.on_event("startup")
async def _startup():
    global CACHE
    CACHE = await create_redis(REDIS_URL)

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(content=b"", media_type="image/x-icon")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/cache-health", include_in_schema=False)
async def cache_health():
    try:
        pong = await CACHE.ping()  # real redis has ping()
        return {"backend": "redis", "ping": pong}
    except Exception:
        return {"backend": "memory"}

@app.post("/suggest")
async def suggest(req: SuggestReq):
    if req.provider != "themealdb":
        raise HTTPException(status_code=400, detail="Only 'themealdb' provider is supported in this MVP.")

    # app/main.py (inside suggest())
    meals = await themealdb.search_by_ingredients(
        req.pantry,
        cache_client=CACHE,
        limit=24,
        cuisines=req.prefs.cuisines,          # make Area help the match
        min_match=2 if len(req.pantry) > 1 else 1,
    )

    if not meals:
        return {"results": []}

    details = []
    for m in meals:
        det = await themealdb.get_detail(m.get("idMeal"), cache_client=CACHE)
        mapped = themealdb.map_detail(det)
        mapped["ingredients_norm"] = [norm(i) for i in mapped.get("ingredients", [])]
        details.append(mapped)

    ranked = sorted(details, key=lambda d: score_recipe(d, req.pantry, req.prefs.dict()), reverse=True)
    top = ranked[: req.top_k]

    pantry_norm = set(norm(x) for x in req.pantry)
    out = []
    for r in top:
        missing = [i for i in r.get("ingredients", []) if norm(i) not in pantry_norm]
        uses = [i for i in r.get("ingredients", []) if norm(i) in pantry_norm]
        out.append({
            "id": r["id"],
            "title": r.get("title"),
            "thumb": r.get("thumb"),
            "time_minutes": r.get("time_minutes"),
            "cuisines": r.get("cuisines", []),
            "diet_tags": r.get("diet_tags", []),
            "ingredients": r.get("ingredients", []),
            "steps": r.get("steps", []),
            "score": round(score_recipe(r, req.pantry, req.prefs.dict()), 3),
            "missing": missing,
            "uses": uses,
            "source": r.get("source"),
        })
    return {"results": out}


@app.get("/meta/categories")
async def meta_categories():
    cats = await themealdb.list_categories(CACHE)
    # tiny opinionated sort: common first, then alpha
    common = ["Beef","Chicken","Dessert","Pasta","Pork","Seafood","Vegetarian","Vegan","Breakfast"]
    cats_sorted = sorted(cats, key=lambda c: (c not in common, c.lower()))
    
    # Get icons from AWS service
    try:
        icons_data = await icon_service.get_icons("categories")
        icon_mapping = {item["name"]: item["icon"] for item in icons_data}
    except Exception as e:
        print(f"Error fetching category icons: {e}")
        # Fallback to hardcoded icons
        icon_mapping = {
            "Beef": "🥩", "Chicken": "🍗", "Dessert": "🍰", "Pasta": "🍝", "Pork": "🥓",
            "Seafood": "🦐", "Vegetarian": "🥗", "Vegan": "🌿", "Breakfast": "🍳", 
            "Miscellaneous": "🍽️", "Lamb": "🐑", "Goat": "🐐", "Side": "🥔",
            "Starter": "🥗", "Soup": "🍲", "Salad": "🥙", "Snack": "🍿"
        }
    
    categories_with_icons = [
        {"name": cat, "icon": icon_mapping.get(cat, "🍽️")} 
        for cat in cats_sorted
    ]
    
    return {"categories": categories_with_icons}

@app.get("/meta/areas")
async def meta_areas():
    areas = await themealdb.list_areas(CACHE)
    areas_sorted = sorted(areas)
    
    # Get icons from AWS service
    try:
        icons_data = await icon_service.get_icons("areas")
        icon_mapping = {item["name"]: item["icon"] for item in icons_data}
    except Exception as e:
        print(f"Error fetching area icons: {e}")
        # Fallback to hardcoded icons
        icon_mapping = {
            "Chinese": "🥡", "American": "🍔", "British": "🇬🇧", "Canadian": "🍁", 
            "Italian": "🍕", "Mexican": "🌮", "Thai": "🍜", "Japanese": "🍱", 
            "French": "🥖", "Indian": "🍛", "Spanish": "🥘", "Greek": "🧀",
            "German": "🥨", "Turkish": "🥙", "Lebanese": "🥙", "Jamaican": "🌶️"
        }
    
    areas_with_icons = [
        {"name": area, "icon": icon_mapping.get(area, "🌍")} 
        for area in areas_sorted
    ]
    
    return {"areas": areas_with_icons}

@app.get("/meta/ingredients")
async def meta_ingredients():
    ingredients = await themealdb.get_all_ingredients(CACHE)
    return {"ingredients": ingredients}

# --- NEW: browse endpoint ---
@app.post("/browse")
async def browse(req: BrowseReq):
    # If no filters, return random selection
    if not req.category and not req.area:
        mids = await themealdb.random_selection(CACHE, n=req.top_k or 12)
        out = []
        for mid in mids:
            det = await themealdb.get_detail(mid, CACHE)
            mapped = themealdb.map_detail(det)
            out.append({
                "id": mapped.get("id"),
                "title": mapped.get("title"),
                "thumb": mapped.get("thumb"),
                "cuisines": mapped.get("cuisines", []),
                "diet_tags": mapped.get("diet_tags", []),
                "ingredients": mapped.get("ingredients", []),
                "steps": mapped.get("steps", []),
                "time_minutes": mapped.get("time_minutes"),
                "score": 0.0,
                "source": mapped.get("source"),
            })
        out.sort(key=lambda x: (x["title"] or ""))
        return {"results": out[: req.top_k]}
        
    ids_by_cat, ids_by_area = set(), set()
    meals_cat, meals_area = [], []

    if req.category:
        try:
            meals_cat = await themealdb.filter_by_category(req.category, CACHE)
            ids_by_cat = {m["idMeal"] for m in meals_cat if m.get("idMeal")}
        except Exception:
            meals_cat, ids_by_cat = [], set()

    if req.area:
        try:
            meals_area = await themealdb.filter_by_area(req.area, CACHE)
            ids_by_area = {m["idMeal"] for m in meals_area if m.get("idMeal")}
        except Exception:
            meals_area, ids_by_area = [], set()

    # Combine
    if req.category and req.area:
        candidate_ids = list(ids_by_cat & ids_by_area) or list(ids_by_cat or ids_by_area)
    else:
        candidate_ids = [m["idMeal"] for m in (meals_cat or meals_area)]

    # hydrate & map, then basic sort (title). You could add custom ranking later.
    out = []
    seen = set()
    for mid in candidate_ids[: max(req.top_k*2, 24)]:  # hydrate a bit extra
        if mid in seen: continue
        seen.add(mid)
        det = await themealdb.get_detail(mid, CACHE)
        mapped = themealdb.map_detail(det)
        mapped["ingredients_norm"] = [norm(i) for i in mapped.get("ingredients", [])]
        out.append({
            "id": mapped["id"],
            "title": mapped.get("title"),
            "thumb": mapped.get("thumb"),
            "cuisines": mapped.get("cuisines", []),
            "diet_tags": mapped.get("diet_tags", []),
            "ingredients": mapped.get("ingredients", []),
            "steps": mapped.get("steps", []),
            "time_minutes": mapped.get("time_minutes"),
            "score": 0.0,  # browse mode: no pantry-based score
            "source": mapped.get("source"),
        })

    out.sort(key=lambda x: (x["title"] or ""))
    return {"results": out[: req.top_k]}
