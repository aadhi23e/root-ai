# Project Engineering Standards

These rules apply to Root AI throughout its development.

## General
- Inspect existing code before modifying it.
- Prefer maintainable, proportionate solutions.
- Preserve existing naming unless a refactor is planned.
- Build complete, testable milestones.
- Record deferred improvements in improvement.md.

## Python
- Use pyproject.toml and uv.
- Commit uv.lock.
- Use type hints.
- Use Pydantic at API boundaries.
- Keep route handlers thin.
- Use services for application logic.
- Use SQLAlchemy and Alembic.
- Add structured logging and request IDs.
- Avoid blocking work in asynchronous request handlers.

## Frontend
- Use Vue 3 Composition API and TypeScript.
- Keep API calls in service modules.
- Define shared request and response types.
- Handle loading, empty, success and error states.
- Clean up streams and event listeners.
- Never put secrets in VITE_ variables.
- Support keyboard navigation and visible focus states.

## Database
- Use migrations for schema changes.
- Enforce foreign keys and ownership.
- Scope user data queries to the authenticated principal.
- Use transactions for related updates.
- Test database portability.

## AI integrations
- Put inference behind a backend gateway.
- Keep credentials server-side.
- Validate model identifiers.
- Normalize provider errors.
- Track measured metrics and label estimates.
- Set timeouts and resource limits.
- Treat model output and retrieved content as untrusted.

## Security
- Hash passwords securely.
- Authenticate protected routes.
- Enforce resource ownership server-side.
- Restrict CORS.
- Validate uploads.
- Never commit secrets.
- Apply rate and request limits.
- Never execute arbitrary code on the application host.

## Git
- main: released and verified code.
- dev: next-release integration.
- feature/*: feature branches.
- fix/*: targeted fixes.
- hotfix/*: urgent fixes.

Normal flow:
main -> dev -> feature branches -> dev -> main

Use pull requests. Avoid direct commits to main.
Use Conventional Commits:
feat, fix, docs, test, refactor, chore, ci.

## Releases
Use Semantic Versioning.
Create annotated tags such as v0.0.1.
Update CHANGELOG.md and verify release criteria.

## CI
Run backend linting, formatting, type checking and tests.
Run frontend linting, type checking and production builds.
Run integration tests where practical.
Deploy frontend from the approved main branch workflow.

## Configuration
- Use environment variables.
- Commit .env.example, never real .env files.
- Use pathlib for paths.
- Avoid OS-specific hard-coded paths.
- Keep hosting and tunnel providers configurable.

## Definition of Done
- Acceptance criteria pass.
- Tests pass.
- Authorization and failure cases are covered.
- Documentation is updated.
- No secrets are committed.
- Changes are merged through the agreed Git workflow.
