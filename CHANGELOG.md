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
- Conversation and message pagination.
- Authenticated user ownership enforcement for conversation operations.
- Protection against writing messages to archived conversations.
- UTC timestamp normalization for conversation and message API responses.
- Conversation and message API tests covering CRUD operations, pagination, validation, and ownership isolation.

### Changed

- Backend configuration now supports an absolute SQLite database path anchored to the backend directory.
- Backend configuration now supports JWT authentication settings.
- Development dependencies now include pytest-cov for test coverage reporting.