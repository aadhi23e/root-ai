# Root AI Workspace

**AI-07 — Root AI Workspace**

*Intelligence, grounded at the root.*

Root AI is a modular, multi-user AI workspace built to bring AI conversations, knowledge, files, projects and connected capabilities into one application.

## Technology

### Frontend
- Vue 3
- Vite
- TypeScript
- Tailwind CSS

### Backend
- Python
- FastAPI
- SQLAlchemy
- Alembic

### Initial infrastructure
- SQLite
- Local vLLM inference
- WSL Ubuntu
- Ngrok for external backend access
- Vercel for frontend hosting

## Project principles

- Independently deployable frontend and backend.
- Incremental, tested releases.
- Multi-user data isolation from the beginning.
- Configurable backend endpoints.
- Replaceable database, storage and inference infrastructure.
- Modular monolith before distributed services.
- No arbitrary code execution on the backend host.

## First milestone

`v0.0.1` — Application foundation.

See [PLAN.md](PLAN.md), [docs/milestone.md](docs/milestone.md) and [docs/architecture.md](docs/architecture.md).
