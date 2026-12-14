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

### Changed

- Backend configuration now supports an absolute SQLite database path anchored to the backend directory.