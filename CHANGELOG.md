# Changelog

All notable changes to Root AI are documented here.

## [Unreleased]

### Added

- Initial project documentation and milestone plan.
- FastAPI backend foundation with application configuration and lifespan management.
- SQLAlchemy database foundation.
- SQLite database configuration with foreign-key enforcement.
- Alembic database migration infrastructure.
- Initial database schema:
  - Users
  - Authentication sessions
  - Conversations
  - Messages
  - Providers
  - Models
  - Generations
  - Generation events
- UUID-based primary keys and UTC timestamps.
- Database relationships, constraints, and indexes.
- Database connection health check during application startup.
- Initial database relationship and constraint tests.
- Argon2id password hashing and verification.
- User registration with email validation and password policy enforcement.
- User login with JWT access token generation.
- JWT bearer token validation and authenticated user retrieval.
- Centralized application exception handling and consistent API error responses.
- HTTP request logging with request IDs and request duration.
- Authentication tests covering registration, login, token validation, and authenticated user access.
- Conversation management API:
  - Create and list conversations.
  - Retrieve and rename conversations.
  - Archive and restore conversations.
  - Delete conversations.
- Message management API:
  - Create user messages.
  - Retrieve paginated conversation messages.
  - Update existing messages.
  - Regenerate responses.
- Conversation and message pagination.
- Authenticated user ownership enforcement for conversation operations.
- Protection against writing messages to archived conversations.
- UTC timestamp normalization for conversation and message API responses.
- Conversation and message API tests covering CRUD operations, pagination, validation, and ownership isolation.
- Inference provider abstraction with provider registry.
- OpenAI-compatible inference adapter architecture.
- vLLM and Ollama provider adapters.
- Provider management API:
  - List and retrieve providers.
  - Check provider health.
  - Discover and synchronize provider models.
- Model management API:
  - List and retrieve models.
  - Filter models by provider and enabled status.
- Generation and streaming engine.
- Server-Sent Events (SSE) generation API.
- Generation lifecycle management:
  - Start and retrieve generations.
  - Stream generation events.
  - Cancel and retry generations.
  - Retrieve generation history and events.
- Generation event persistence and lifecycle metadata.
- Vue 3, TypeScript, and Vite frontend foundation.
- Tailwind CSS frontend styling.
- Frontend API client with typed API errors and request handling.
- Frontend backend connection monitoring.
- Login and registration interfaces.
- Frontend authentication state management.
- Protected routes and guest-only routes.
- Initial Root AI chat workspace.
- Conversation navigation and message history interface.
- Provider and model selection interface.
- SSE-based assistant response streaming.
- Initial generation stop controls.
- Dark and light theme support.
- Conversation deletion from the sidebar with confirmation and API integration.
- Retry controls for failed assistant generations.
- Assistant response actions:
  - Copy response.
  - Like and dislike feedback controls.

### Changed

- Backend configuration now supports an absolute SQLite database path anchored to the backend directory.
- Backend configuration now supports JWT authentication settings.
- Development dependencies now include pytest-cov for test coverage reporting.
- Backend lifespan now initializes and closes inference provider resources.
- Frontend API configuration supports a configurable `VITE_API_BASE_URL`.
- Frontend workspace layout now separates the scrollable message area from the chat composer.
- Chat workspace layout improvements, including independent scrolling for the conversation list.
- Sidebar navigation alignment and active conversation highlighting.
- Global themed scrollbars for dark and light themes.
- Generation stop handling to wait for backend cancellation confirmation before closing the stream.

### Fixed

- Initial frontend and backend integration issues discovered during MVP implementation.
- Sidebar conversation menu visibility and positioning.
- Sidebar layout spacing and alignment issues.
