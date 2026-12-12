# Root AI — Project Plan

## Vision

Build a multi-user AI workspace incrementally, beginning with an independent frontend and backend foundation and progressing toward a reliable AI chat and knowledge platform.

## Initial architecture

| Component | Technology |
|---|---|
| Frontend | Vue 3, Vite, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite initially |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Inference | Local vLLM initially |
| API communication | REST and SSE |
| Frontend hosting | Vercel |
| Initial backend access | Ngrok to WSL |

## Release roadmap

- v0.0.1 — Application foundation
- v0.1.0 — Chat and conversation management
- v0.2.0 — Response lifecycle and generation controls
- v0.3.0 — Conversation lifecycle
- v0.4.0 — Model selection and usage tracking
- v0.5.0 — Stable Chat MVP
- v0.6.0 — File and artifact management
- v0.7.0 — Context management
- v0.8.0 — RAG and citations
- v0.9.0 — Projects and project context
- v1.0.0 — Stable Root AI Workspace

See docs/milestone.md for detailed feature checklists.

## Engineering approach

1. Backend and frontend are independently runnable.
2. Define API contracts before frontend integration.
3. Complete backend milestones before their frontend integration milestones where appropriate.
4. Test the integrated application before releasing.
5. Keep deferred work in improvement.md.
6. Follow PROJECT_ENGINEERING_STANDARDS.md.
