# Pipeline_Generation

Pipeline_Generation is a full-stack Workflow Pipeline Execution System. It lets users define pipelines as task DAGs, execute them with dependency-aware scheduling, monitor task state through REST APIs, and receive live execution updates over WebSockets.

## Architecture

- React frontend runs on port `3000`.
- Django REST Framework backend runs on port `8000`.
- Django Channels uses Redis for WebSocket fanout and real-time execution updates.
- Celery workers use RabbitMQ as the task broker and Redis as the result backend for asynchronous pipeline runs.
- PostgreSQL 16 stores pipelines, tasks, dependencies, executions, and task execution state.
- Docker Compose provisions the full local stack with one command.

## Tech Stack

- Backend: Python 3.12, Django, Django REST Framework, Django Channels
- Database: PostgreSQL 16
- Frontend: React, JavaScript, React Router, Axios, native WebSocket API, Vite
- Infrastructure: Docker, Docker Compose

## Folder Structure

```text
Pipeline_Generation/
├── backend/
│   ├── apps/
│   ├── config/
│   ├── Dockerfile
│   ├── entrypoint.sh
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## One Command Setup

From the repository root:

```bash
docker compose up --build
```

This starts:

- PostgreSQL: `localhost:5432`
- Backend API and WebSockets: `http://localhost:8000`
- Frontend: `http://localhost:3000`

No local PostgreSQL installation or manual migration command is required.

## Environment Variables

Copy the example file when you want to customize values:

```bash
cp .env.example .env
```

Docker Compose also includes safe defaults, so the app can start without a local `.env`.

Backend variables:

- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `CORS_ALLOWED_ORIGINS`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `MAX_PARALLEL_WORKERS`
- `TASK_FAILURE_PROBABILITY`
- `DEFAULT_TASK_DURATION`
- `PIPELINE_RUN_WORKERS`
- `REDIS_URL`

Frontend variables:

- `REACT_APP_API_BASE_URL`
- `REACT_APP_WS_URL`

Vite-compatible aliases are also supported:

- `VITE_API_BASE_URL`
- `VITE_WS_BASE_URL`

## Docker Commands

Start and rebuild:

```bash
docker compose up --build
```

Run in the background:

```bash
docker compose up --build -d
```

View logs:

```bash
docker compose logs -f
```

Stop containers:

```bash
docker compose down
```

Stop containers and remove database data:

```bash
docker compose down -v
```

## Startup Behavior

The backend container waits for PostgreSQL before starting. It then automatically runs:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver 0.0.0.0:8000
```

The backend uses `DB_HOST=postgres` inside Docker Compose. The worker container starts Celery so pipeline runs can be processed asynchronously through RabbitMQ and Redis.

## Verified Execution Behavior

The current implementation has been verified for three execution modes:

- Parallel execution for independent tasks using the threaded execution engine.
- Dependency-aware sequential execution for chained tasks where each task waits for its predecessor.
- Graceful failure handling where a broken task marks both the pipeline and the task as failed and stores the error message.

Example outcomes from the live verification run:

- A heavy 10-task independent pipeline completed in about 6.2 seconds.
- A heavy 10-task chained pipeline completed in about 20.3 seconds.
- A deliberately failing task completed with status `FAILED` and error message `Simulated task failure.`

## Health Checks

Configured health checks:

- PostgreSQL uses `pg_isready`.
- Backend checks `GET http://127.0.0.1:8000/api/pipelines/`.
- Frontend checks `GET http://127.0.0.1:3000/`.

## API Documentation

Base URL:

```text
http://localhost:8000/api/
```

Main endpoints:

- `GET /api/pipelines/`
- `POST /api/pipelines/`
- `GET /api/pipelines/{pipeline_id}/`
- `POST /api/pipelines/{pipeline_id}/run/`
- `GET /api/executions/`
- `GET /api/executions/{execution_id}/`

Standard response shape:

```json
{
  "success": true,
  "message": "Request completed.",
  "data": {}
}
```

Error response shape:

```json
{
  "success": false,
  "message": "Validation failed.",
  "errors": {}
}
```

## WebSocket Endpoint

Execution updates stream from:

```text
ws://localhost:8000/ws/executions/{execution_id}/
```

Events include:

- `pipeline_start`
- `task_update`
- `pipeline_complete`
- `pipeline_failed`

If `REDIS_URL` is set, Django Channels uses Redis. Without `REDIS_URL`, it uses `InMemoryChannelLayer` for local development.

## Troubleshooting

If containers fail to rebuild cleanly:

```bash
docker compose down
docker compose up --build
```

If database state is stale:

```bash
docker compose down -v
docker compose up --build
```

If the frontend cannot reach the backend, confirm:

- Backend is healthy in `docker compose ps`
- `REACT_APP_API_BASE_URL=http://localhost:8000`
- `REACT_APP_WS_URL=ws://localhost:8000`

If WebSockets do not connect, confirm the backend is using ASGI through `manage.py runserver` in Docker and that the execution id exists.

## Future Improvements

- Add authentication and per-user pipeline permissions.
- Add OpenAPI schema generation.
- Add automated backend and frontend test suites in CI.
- Add richer dashboards, metrics, and historical performance charts.
