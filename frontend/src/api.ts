export const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8001';

export async function getMeta() {
  const [cats, areas, ingredients] = await Promise.all([
    fetch(`${API_BASE}/meta/categories`).then(r => r.json()),
    fetch(`${API_BASE}/meta/areas`).then(r => r.json()),
    fetch(`${API_BASE}/meta/ingredients`).then(r => r.json()),
  ]);
  return { 
    categories: cats.categories as Array<{name: string, icon: string}>, 
    areas: areas.areas as Array<{name: string, icon: string}>,
    ingredients: ingredients.ingredients as string[]
  };
}

export type SuggestRequest = {
  pantry: string[];
  prefs: { cuisines: string[]; diet_tags: string[]; max_time?: number; avoid: string[] };
  top_k: number;
  provider: 'themealdb';
};

export async function suggest(req: SuggestRequest) {
  const res = await fetch(`${API_BASE}/suggest`, {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(req)
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<{results: any[]}>;
}

export async function browse(category?: string, area?: string, top_k = 12) {
  const res = await fetch(`${API_BASE}/browse`, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ category, area, top_k })
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<{results: any[]}>;
}
