# Root AI — Architecture

## Architecture principle

Root AI uses a modular monolith initially. Frontend and backend are independently runnable and deployable.

## Initial system

Browser
  -> Vercel frontend
  -> HTTPS REST / SSE
  -> Ngrok tunnel
  -> FastAPI backend in WSL
  -> SQLite and local vLLM

## Frontend

- Vue 3
- Vite
- TypeScript
- Tailwind CSS

The frontend must render independently of backend availability. Backend-dependent actions should report connection errors clearly.

The backend URL is configured through VITE_API_BASE_URL. Vite environment variables are embedded at build time.

## Backend

- Python
- FastAPI
- SQLAlchemy
- Alembic

The backend owns authentication, authorization, persistence, inference access and generation state.

## Database

SQLite is the initial database. Use SQLAlchemy and Alembic to keep persistence structured and migration-aware.

A future PostgreSQL migration requires data migration and compatibility testing; changing the URL alone is insufficient.

## Inference

The frontend must never call vLLM directly. FastAPI communicates with the configured inference endpoint and protects provider credentials.

## Security

- Enforce authentication on protected endpoints.
- Scope user-owned records to the authenticated user.
- Restrict CORS to expected frontend origins.
- Keep secrets out of frontend environment variables.
- Do not expose vLLM directly.
- Apply request size and rate limits to public endpoints.

## Deployment

Vercel hosts the frontend. The backend initially runs in WSL and is exposed through Ngrok.

Ngrok is a deployment/access mechanism, not a business-logic dependency.
