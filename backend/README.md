# Backend

Django REST Framework backend for the Workflow Pipeline Execution System.

## Local Docker Usage

From the repository root:

```bash
docker compose up --build
```

The backend is available at `http://localhost:8000`.

## Environment

Copy `.env.example` to `.env` when running outside Docker and adjust values as needed.

Required database variables:

- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`

## Project Layout

- `config/`: Django project settings, URL routing, ASGI and WSGI entrypoints.
- `apps/`: Future Django apps for workflow pipeline domains.
- `requirements.txt`: Python dependencies.
