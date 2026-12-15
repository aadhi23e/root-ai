# Root AI Workspace

**AI-07 — Root AI Workspace**

*Intelligence, grounded at the root.*

Root AI is a modular, multi-user AI workspace designed to bring AI conversations, knowledge, files, projects, and connected capabilities into one application.

The project aims to provide a unified environment for interacting with AI models while maintaining a modular backend, an independently deployable frontend, and replaceable infrastructure.

Root AI is being developed incrementally, beginning with a reliable conversational workspace and expanding toward a broader AI and knowledge platform.

---

## Vision

Build a unified AI workspace where users can interact with different AI providers, manage conversations, organize knowledge, and progressively connect additional capabilities.

Rather than building a collection of disconnected AI tools, Root AI aims to provide a consistent environment with a shared foundation for conversations, context, files, projects, and future integrations.

## Current Capabilities

### AI Conversations
- Conversational chat interface.
- Streaming assistant responses using Server-Sent Events.
- Conversation history and navigation.
- Conversation creation, renaming, archiving, restoration, and deletion.
- Message retrieval and pagination.

### Model and Provider Management
- Provider abstraction and registry.
- OpenAI-compatible inference architecture.
- vLLM and Ollama adapters.
- Provider health monitoring.
- Model discovery and synchronization.
- Provider-based model selection.

### Generation Management
- Generation lifecycle tracking.
- Streaming generation events.
- Generation cancellation.
- Response retry.
- Generation history and event persistence.

### Authentication and Data Management
- User registration and login.
- Argon2id password hashing.
- JWT-based authentication.
- Authenticated API endpoints.
- User ownership enforcement for conversation operations.

### Workspace Experience
- Vue-based conversational interface.
- Dark and light themes.
- Conversation sidebar and navigation.
- Assistant response streaming.
- Response copy and feedback controls.
- Responsive workspace layout.

---

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| Vue 3 | User interface |
| TypeScript | Type safety |
| Vite | Development and build tooling |
| Tailwind CSS | Styling |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API and SSE |
| SQLAlchemy | Database ORM |
| Alembic | Database migrations |
| Pydantic | Configuration and data validation |
| Pytest | Automated testing |
| Ruff | Linting |
| Mypy | Static type checking |

### Initial Infrastructure

| Component | Current approach |
|---|---|
| Database | SQLite |
| Inference | Local vLLM and Ollama adapters |
| Development environment | WSL Ubuntu |
| External backend access | Ngrok |
| Frontend hosting | Vercel |

Infrastructure choices are intentionally replaceable as the project evolves.

---

## Architecture

Root AI follows a modular monolith approach.

The backend is responsible for authentication, data management, provider integration, and generation orchestration. The frontend communicates with the backend through REST APIs and SSE streams.

The frontend and backend are independently runnable and designed to be independently deployable.

### High-level architecture

```text
                 ROOT AI WORKSPACE
                         |
              +----------+----------+
              |                     |
         FRONTEND                BACKEND
         Vue 3                    FastAPI
         TypeScript                   |
         Vite                         |
         Tailwind CSS          +------+------+
              |                |             |
              +--------------> API       SERVICES
                               |             |
                         Authentication  Conversations
                         REST APIs       Generation
                         SSE Streaming   Providers
                                             |
                                      Provider Registry
                                             |
                                      +------+------+
                                      |             |
                                    vLLM          Ollama
```

### Core Backend Domains

- Authentication and user management.
- Conversations and messages.
- Providers and models.
- Generation lifecycle and events.
- Database and migration management.

---

## Project Principles

- **Independent deployment:** Frontend and backend can be developed and deployed independently.
- **Incremental development:** Build and verify capabilities through manageable milestones.
- **Multi-user isolation:** Enforce user ownership and data isolation from the beginning.
- **Replaceable infrastructure:** Keep database, storage, and inference integrations replaceable.
- **Modular architecture:** Prefer a modular monolith before introducing distributed services.
- **Explicit API contracts:** Keep frontend and backend integration predictable.
- **Tested releases:** Verify individual components and integrated functionality before releasing.
- **Security-conscious execution:** No arbitrary code execution on the backend host.

---

## Project Roadmap

Root AI is being developed through incremental milestones.

| Version | Milestone |
|---|---|
| v0.0.1 | Application foundation |
| v0.1.0 | Chat and conversation management |
| v0.2.0 | Response lifecycle and generation controls |
| v0.3.0 | Conversation lifecycle |
| v0.4.0 | Model selection and usage tracking |
| v0.5.0 | Stable Chat MVP |
| v0.6.0 | File and artifact management |
| v0.7.0 | Context management |
| v0.8.0 | RAG and citations |
| v0.9.0 | Projects and project context |
| v1.0.0 | Stable Root AI Workspace |

See [PLAN.md](PLAN.md) and [docs/milestone.md](docs/milestone.md) for detailed milestone definitions.

---

## Repository Documentation

| Document | Description |
|---|---|
| [PLAN.md](PLAN.md) | Project vision, architecture direction, and release roadmap |
| [CHANGELOG.md](CHANGELOG.md) | Version history and notable changes |
| [improvement.md](improvement.md) | Deferred features and technical improvements |
| [PROJECT_ENGINEERING_STANDARDS.md](PROJECT_ENGINEERING_STANDARDS.md) | Development and engineering standards |
| [docs/architecture.md](docs/architecture.md) | Architecture documentation |
| [docs/milestone.md](docs/milestone.md) | Detailed milestone checklists |
| [docs/about.md](docs/about.md) | Product identity and brand direction |

---

## Development Status

Root AI is under active development.

The initial application foundation, authentication, conversation management, inference integration, and conversational workspace are being developed incrementally.

Some capabilities described in the long-term vision, including RAG, project context, file management, and external integrations, remain planned improvements rather than completed features.

---

## Versioning and Releases

Root AI uses Semantic Versioning:

`MAJOR.MINOR.PATCH`

- **MAJOR:** Significant architectural or compatibility changes.
- **MINOR:** New backward-compatible functionality.
- **PATCH:** Backward-compatible bug fixes.

Development follows a branch-based workflow:

- `feature/*` — Individual features and improvements.
- `dev` — Integration and testing.
- `main` — Stable application code.
- Git tags and GitHub Releases — Versioned milestones.

See [CHANGELOG.md](CHANGELOG.md) for development history and release notes.

---

## Project Identity

**Root AI Workspace**

*Intelligence, grounded at the root.*

A workspace built around the idea that useful intelligence should have a foundation: connected context, organized knowledge, and capabilities that grow together.

