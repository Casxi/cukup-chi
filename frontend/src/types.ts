export type Recipe = {
  id: string;
  title: string;
  thumb?: string;
  time_minutes?: number | null;
  cuisines: string[];
  diet_tags: string[];
  ingredients: string[];
  steps: string[];
  score: number;
  missing: string[];
  uses: string[];
  source?: string;
};
