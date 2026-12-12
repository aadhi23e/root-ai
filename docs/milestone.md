# Root AI — Development Milestones

This document tracks the implementation status of Root AI.

Check a box only after the feature is implemented and verified.

---

# v0.0.1 — Application Foundation

**Goal:** Establish the frontend and backend foundations. The frontend must work independently, even when the backend is unavailable.

## Project setup
- [ ] Initialize Git repository.
- [ ] Create GitHub repository.
- [ ] Configure main and dev branches.
- [ ] Add project documentation.
- [ ] Add engineering standards.
- [ ] Configure GitHub Actions.

## Frontend foundation
- [ ] Initialize Vue 3 + Vite + TypeScript.
- [ ] Configure Tailwind CSS.
- [ ] Establish Root AI design tokens.
- [ ] Implement application layout.
- [ ] Implement sidebar.
- [ ] Implement main workspace.
- [ ] Implement welcome screen.
- [ ] Implement empty conversation state.
- [ ] Implement chat composer UI.
- [ ] Implement responsive layout.
- [ ] Implement light theme.
- [ ] Implement dark theme.
- [ ] Implement theme selection.
- [ ] Persist theme preference.
- [ ] Add loading skeletons.
- [ ] Add settings page.
- [ ] Add backend connection indicator.
- [ ] Handle backend unavailable state.

## Backend foundation
- [ ] Initialize Python project using uv.
- [ ] Configure pyproject.toml.
- [ ] Initialize FastAPI.
- [ ] Add environment configuration.
- [ ] Add health-check endpoint.
- [ ] Add structured logging.
- [ ] Add request IDs.
- [ ] Add initial backend tests.

## Integration and release
- [ ] Configure frontend API base URL.
- [ ] Verify frontend works without backend.
- [ ] Verify frontend detects backend availability.
- [ ] Verify local frontend/backend connection.
- [ ] Verify frontend production build.
- [ ] Configure Vercel deployment.
- [ ] Configure GitHub Actions checks.
- [ ] Verify deployed frontend.
- [ ] Update CHANGELOG.md.
- [ ] Tag v0.0.1.

---

# v0.1.0 — Chat and Conversation Management

**Goal:** Deliver the first usable multi-user AI chat application.

## Backend
- [ ] User registration.
- [ ] User login.
- [ ] Password hashing.
- [ ] Authentication dependencies.
- [ ] SQLAlchemy setup.
- [ ] Alembic migrations.
- [ ] User database model.
- [ ] Conversation database model.
- [ ] Message database model.
- [ ] Conversation creation endpoint.
- [ ] Conversation listing endpoint.
- [ ] Conversation retrieval endpoint.
- [ ] Message persistence.
- [ ] vLLM integration.
- [ ] Chat endpoint.
- [ ] SSE response streaming.
- [ ] User ownership enforcement.
- [ ] Backend unit tests.
- [ ] Backend integration tests.

## Frontend
- [ ] Registration page.
- [ ] Login page.
- [ ] Authentication state.
- [ ] Protected routes.
- [ ] Conversation creation.
- [ ] Conversation history.
- [ ] User message rendering.
- [ ] Assistant message rendering.
- [ ] Message submission.
- [ ] Streaming response rendering.
- [ ] Conversation restoration after refresh.
- [ ] Authentication error handling.

## Release
- [ ] Complete frontend/backend integration.
- [ ] Verify multi-user isolation.
- [ ] Verify persistent conversations.
- [ ] Verify SSE streaming.
- [ ] Verify production frontend build.
- [ ] Update documentation.
- [ ] Tag v0.1.0.

---

# v0.2.0 — Response Lifecycle and Generation Controls

**Goal:** Make response generation reliable and controllable.

## Backend
- [ ] Generation request tracking.
- [ ] Generation state management.
- [ ] Queued state.
- [ ] Running state.
- [ ] Completed state.
- [ ] Failed state.
- [ ] Cancelled state.
- [ ] Generation cancellation.
- [ ] Provider timeout handling.
- [ ] Provider disconnection handling.
- [ ] Safe retry behavior.
- [ ] Duplicate submission protection.
- [ ] Generation timing metrics.
- [ ] Lifecycle integration tests.

## Frontend
- [ ] Generation status indicator.
- [ ] Stop generation button.
- [ ] Cancelled response state.
- [ ] Failed response state.
- [ ] Retry action.
- [ ] Network error handling.
- [ ] Disconnection handling.
- [ ] Duplicate submission prevention.
- [ ] Generation status synchronization.

## Release
- [ ] Verify cancellation behavior.
- [ ] Verify timeout behavior.
- [ ] Verify failed generation recovery.
- [ ] Verify frontend/backend lifecycle synchronization.
- [ ] Tag v0.2.0.

---

# v0.3.0 — Conversation Lifecycle

- [ ] Rename conversations.
- [ ] Delete conversations.
- [ ] Archive conversations.
- [ ] Search conversations.
- [ ] Search message content.
- [ ] Conversation pagination.
- [ ] Recent activity sorting.
- [ ] Copy message.
- [ ] Response feedback.
- [ ] Edit user message.
- [ ] Regenerate assistant response.
- [ ] Handle downstream messages after edits.
- [ ] Tag v0.3.0.

---

# v0.4.0 — Model Selection and Usage Tracking

- [ ] Model catalog API.
- [ ] Model availability checks.
- [ ] Model selector UI.
- [ ] Default model setting.
- [ ] Per-conversation model selection.
- [ ] Persist model selection.
- [ ] Input token usage.
- [ ] Output token usage.
- [ ] Time to first token.
- [ ] Total response latency.
- [ ] Tokens per second.
- [ ] Estimated cost where supported.
- [ ] Usage display in chat.
- [ ] Tag v0.4.0.

---

# v0.5.0 — Stable Chat MVP

- [ ] Authentication security review.
- [ ] User isolation review.
- [ ] API integration tests.
- [ ] Streaming tests.
- [ ] Cancellation tests.
- [ ] Error recovery tests.
- [ ] Concurrent request tests.
- [ ] Basic load testing.
- [ ] Structured logs.
- [ ] Deployment documentation.
- [ ] Backup and recovery considerations.
- [ ] Known limitations documented.
- [ ] Stable MVP acceptance review.
- [ ] Tag v0.5.0.

---

# v0.6.0 — File and Artifact Management

- [ ] File upload API.
- [ ] File type validation.
- [ ] File size limits.
- [ ] File metadata persistence.
- [ ] Local storage adapter.
- [ ] File ownership enforcement.
- [ ] Conversation file association.
- [ ] File previews.
- [ ] File downloads.
- [ ] File deletion.
- [ ] Upload progress UI.
- [ ] File processing status.
- [ ] Tag v0.6.0.

---

# v0.7.0 — Context Management

- [ ] Context window configuration.
- [ ] Token estimation.
- [ ] Context budget management.
- [ ] Recent message selection.
- [ ] Message truncation.
- [ ] Conversation summarization.
- [ ] Rolling summary updates.
- [ ] Context source tracking.
- [ ] Context inspection UI.
- [ ] Context strategy display.
- [ ] Tag v0.7.0.

---

# v0.8.0 — RAG and File-Grounded Answers

- [ ] Document extraction.
- [ ] Document chunking.
- [ ] Embedding service.
- [ ] Vector storage.
- [ ] Retrieval service.
- [ ] User-scoped retrieval.
- [ ] Conversation/project permission filters.
- [ ] Retrieved context integration.
- [ ] Source citations.
- [ ] Source preview panel.
- [ ] File reference tracking.
- [ ] Retrieval evaluation tests.
- [ ] Tag v0.8.0.

---

# v0.9.0 — Projects and Project Context

- [ ] Project creation.
- [ ] Project renaming.
- [ ] Project deletion.
- [ ] Project instructions.
- [ ] Project file management.
- [ ] Multiple conversations per project.
- [ ] Move conversation into project.
- [ ] Project context boundaries.
- [ ] Recent projects.
- [ ] Project search.
- [ ] Tag v0.9.0.

---

# v1.0.0 — Stable Root AI Workspace

- [ ] Core feature review.
- [ ] Authentication and authorization review.
- [ ] Multi-user isolation verification.
- [ ] Database migration review.
- [ ] File security review.
- [ ] RAG access-control review.
- [ ] Frontend accessibility review.
- [ ] API documentation complete.
- [ ] Architecture documentation complete.
- [ ] Automated test suite passing.
- [ ] Deployment guide complete.
- [ ] Backup and recovery guide complete.
- [ ] Known limitations documented.
- [ ] Release acceptance review.
- [ ] Tag v1.0.0.

---

# Post-v1.0.0 — Future Capabilities

- [ ] Additional model providers.
- [ ] Provider management.
- [ ] User memory.
- [ ] External apps and connectors.
- [ ] Skills and tool registry.
- [ ] Permissioned tool execution.
- [ ] Notifications.
- [ ] Background jobs.
- [ ] Admin dashboard.
- [ ] Usage quotas.
- [ ] STT and TTS.
- [ ] Image generation.
- [ ] Isolated code execution.
- [ ] Data analysis.
- [ ] Project sharing.
- [ ] Organization workspaces.
- [ ] Advanced agent workflows.

Video generation is not currently supported or planned.
