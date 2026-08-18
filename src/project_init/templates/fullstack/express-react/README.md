# {{ project_name }}

{{ description }}

Fullstack application assembled by [Project-Init](https://github.com/project-init/project-init):
an Express MVC API backend and a React (Vite) frontend.

## Structure

```
├── backend/    Express MVC API (see backend/README.md)
├── frontend/   React + Vite application (see frontend/README.md)
├── docker-compose.yml   (optional, when Docker support is enabled)
└── .env        (optional)
```

## Development

Terminal 1 — API:

```bash
cd backend
npm install
npm run dev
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
cd backend && npm ci && npm start
cd frontend && npm ci && npm run build
```

Or, with Docker:

```bash
docker compose up --build
```