# Changelog

All notable changes to Root AI are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows Semantic Versioning.

## [Unreleased]

### Added

#### Backend and Data Management
- Established the FastAPI backend with centralized configuration and application lifecycle management.
- Introduced SQLAlchemy database integration and Alembic migration infrastructure.
- Implemented the initial relational data model for:
  - Users and authentication sessions.
  - Conversations and messages.
  - Providers and models.
  - Generations and generation events.
- Added UUID-based identifiers, UTC timestamps, database relationships, constraints, and indexes.
- Added database connectivity checks and automated database relationship and constraint tests.

#### Authentication and API Security
- Implemented user registration with email validation and password policy enforcement.
- Added Argon2id password hashing and verification.
- Implemented JWT-based authentication and authenticated user retrieval.
- Added centralized exception handling and consistent API error responses.
- Introduced authenticated user ownership enforcement for conversation operations.

#### Conversations and Messages
- Added conversation management endpoints for creation, retrieval, listing, renaming, archiving, restoring, and deletion.
- Implemented message creation, retrieval, pagination, and updates.
- Added response regeneration support.
- Added protection against writing messages to archived conversations.
- Implemented conversation and message API tests covering validation, pagination, CRUD operations, and ownership isolation.

#### AI Inference and Generation
- Introduced a provider abstraction and centralized provider registry.
- Implemented an OpenAI-compatible inference adapter architecture.
- Added vLLM and Ollama provider adapters.
- Implemented provider management endpoints for health checks, model discovery, and model synchronization.
- Added model management endpoints with provider and enabled-status filtering.
- Implemented the generation engine with Server-Sent Events (SSE) streaming.
- Added generation lifecycle management:
  - Generation creation and retrieval.
  - Streaming generation events.
  - Generation cancellation.
  - Response retry.
  - Generation history and event retrieval.
- Added generation event persistence and lifecycle metadata.

#### Frontend and User Experience
- Established the Vue 3, TypeScript, and Vite frontend application.
- Integrated Tailwind CSS for application styling.
- Implemented a typed API client with centralized request handling and API error management.
- Added backend connection monitoring.
- Implemented login and registration interfaces.
- Added frontend authentication state management, protected routes, and guest-only routes.
- Introduced the initial Root AI conversational workspace.
- Added conversation navigation and message history.
- Implemented provider and model selection interfaces.
- Integrated SSE-based assistant response streaming.
- Added generation stop controls.
- Added dark and light theme support.
- Implemented conversation deletion from the sidebar with confirmation and backend integration.
- Added retry controls for failed assistant generations.
- Introduced assistant response actions for copying responses and providing like/dislike feedback.

#### Developer Experience and Quality
- Added backend automated tests and coverage tooling.
- Established backend linting and static type checking with Ruff and Mypy.
- Established frontend type checking, linting, and production build verification.
- Added GitHub Actions workflows for backend and frontend CI.

### Changed

#### Backend Architecture
- Updated SQLite configuration to support an absolute database path anchored to the backend directory.
- Extended backend configuration with JWT authentication settings.
- Updated application lifespan management to initialize and close inference provider resources.
- Improved generation lifecycle handling and provider resource management.

#### Frontend Experience
- Made the frontend API endpoint configurable through `VITE_API_BASE_URL`.
- Separated the scrollable message area from the chat composer.
- Improved workspace layout and independent conversation-list scrolling.
- Improved sidebar navigation alignment and active conversation highlighting.
- Introduced themed global scrollbars for dark and light themes.
- Improved generation stop handling by waiting for backend cancellation confirmation before closing the stream.

### Fixed

#### Backend
- Resolved frontend and backend integration issues discovered during MVP implementation.
- Corrected database model tracking and repository configuration issues.

#### Frontend
- Fixed sidebar conversation menu visibility and positioning.
- Corrected sidebar spacing and alignment issues.
- Improved conversation navigation and workspace layout consistency.

---

<!-- Future versioned releases will be added below. -->