# {{ project_name }}

{{ description }}

## Stack

- Python 3.12+ / FastAPI
- Layered architecture: api, services, repositories, models, schemas, core

## Getting started

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```## Layout

```
app/
├── api/           HTTP routes and dependencies
├── services/      business logic
├── repositories/  data access
├── models/        domain / database models
├── schemas/       request & response schemas
├── core/          configuration and shared infrastructure
└── main.py        application entry point
```