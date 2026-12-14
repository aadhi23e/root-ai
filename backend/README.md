
# Root AI Backend

FastAPI backend for the Root AI workspace.

## Requirements

- Python 3.14+
- uv

## Setup

```bash
uv sync
cp .env.example .env
```

## Run development server

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Health endpoints

- GET `/`
- GET `/api/v1/health`
- GET `/api/v1/health/ready`
- GET `/api/v1/health/live`

## Run tests

```bash
uv run pytest -v
```

## Code quality

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy app tests
```
