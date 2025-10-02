from typing import List, Dict, Any
import re

SYNONYMS = {
    "scallion":"green onion","garbanzo bean":"chickpea","coriander":"cilantro",
    "capsicum":"bell pepper","confectioners sugar":"powdered sugar"
}

def norm(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"\b(fresh|chopped|diced|minced|large|small|medium)\b","", s)
    s = re.sub(r"[^a-z\s]","", s)
    s = re.sub(r"\s+"," ", s).strip()
    s = SYNONYMS.get(s, s)
    if s.endswith("es"):
        s = s[:-2]
    elif s.endswith("s"):
        s = s[:-1]
    return s

def coverage_score(recipe_ings: List[str], pantry: List[str]) -> float:
    pn = set(norm(x) for x in pantry)
    req = [norm(x) for x in recipe_ings if x]
    if not req:
        return 0.0
    have = sum(1 for r in req if r in pn)
    return have / max(1, len(req))

def score_recipe(recipe: Dict[str, Any], pantry: List[str], prefs: Dict[str, Any]) -> float:
    cov = coverage_score(recipe.get("ingredients_norm", []), pantry)
    time_penalty = 0.0
    max_time = (prefs or {}).get("max_time")
    if max_time and recipe.get("time_minutes"):
        over = max(0, recipe["time_minutes"] - max_time)
        time_penalty = -0.02 * over

    cuisine_bonus = 0.0
    wanted = set((prefs or {}).get("cuisines", []))
    cuisines = set(recipe.get("cuisines", []))
    if wanted and (wanted & cuisines):
        cuisine_bonus = 0.5

    diet_tags = set((prefs or {}).get("diet_tags", []))
    recipe_diet = set(recipe.get("diet_tags", []))
    diet_match = 1.0 if (not diet_tags or diet_tags.issubset(recipe_diet)) else -5.0

    missing_penalty = 0.0
    req = set(recipe.get("ingredients_norm", []))
    have = set(norm(x) for x in pantry)
    missing_penalty = -0.2 * len([x for x in req if x and x not in have])

    return cov + 0.7*0 + time_penalty + 2.0*diet_match + 0.5*cuisine_bonus + missing_penalty
