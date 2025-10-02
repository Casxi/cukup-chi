# FridgeWiz (API + UI + Redis)

A tiny recipes-by-pantry MVP you can run locally with Docker Compose **or** just run the API with uvicorn and the UI with Vite.

## Quick start (Docker Compose)

```bash
# From the project root
docker compose up --build
```

- API: http://localhost:8001/docs
- UI:  http://localhost:5174

> Compose runs three services:
> - **api** (FastAPI) on 8001
> - **redis** (internal only, no host port published)
> - **web** (Vite dev server) on 5174

## Local dev (without Docker)

**Backend**
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install --no-cache-dir --index-url https://pypi.org/simple -r requirements.txt

# optional: run redis locally
# docker run -d --name redis-local -p 6380:6379 redis:7.2-alpine
# export REDIS_URL=redis://127.0.0.1:6380/0

uvicorn app.main:app --reload --port 8001
```

**Frontend**
```bash
cd frontend
npm ci
npm run dev -- --host --port 5174
# UI at http://localhost:5174
```

Set API base (optional) via `frontend/.env`:
```
VITE_API_BASE=http://localhost:8001
```

## Project layout
```
fridgewiz/
  app/
    __init__.py
    main.py
    scorer.py
    cache.py
    adapters/
      __init__.py
      themealdb.py
  requirements.txt
  Dockerfile        # backend
  docker-compose.yml
  .env.example
  frontend/
    Dockerfile
    package.json
    tsconfig.json
    vite.config.ts
    index.html
    .env.example
    src/
      main.tsx
      App.tsx
      api.ts
      types.ts
      App.css
```

## Notes
- TheMealDB is free and needs no API key; results vary by ingredient wording.
- Redis is used for caching ingredient filters and meal details.
- CORS is enabled on the API so the UI can call it from a different origin.
