# {{ project_name }}

{{ description }}

Fullstack application assembled by [Project-Init](https://github.com/project-init/project-init):
a FastAPI layered backend and a React (Vite) frontend.

## Structure

```
├── backend/    FastAPI layered API (see backend/README.md)
├── frontend/   React + Vite application (see frontend/README.md)
├── docker-compose.yml   (optional, when Docker support is enabled)
└── .env        (optional)
```

## Development

Terminal 1 — API:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Terminal 2 — web app:

```bash
cd frontend
npm install
npm run dev
```

The frontend development server proxies API requests to the backend
(see `frontend/vite.config.js`).

## Production

```bash
cd backend && pip install -r requirements.txt && uvicorn app.main:app
cd frontend && npm ci && npm run build
```

Or, with Docker:

```bash
docker compose up --build
```