# Contributing to OpenMcpHub

Thanks for your interest in contributing! This document explains how to propose changes and what we expect for issues and pull requests.

## Ways to contribute
- Report bugs and request features via GitHub Issues
- Improve documentation (README, guides, comments)
- Add tests or fix flaky ones
- Tackle open issues and TODOs

## Development setup
- Backend: Python 3.11+, FastAPI, SQLModel
- Frontend: Angular 20, Node 20+
- Run tests locally before opening a PR:
  - Backend: `pytest`
  - Frontend: `npm run test:ci` (headless)

## Pull requests
- Fork the repo and create a feature branch from `main`
- Keep PRs focused and small; include tests when public behavior changes
- Update docs for user-visible changes
- Ensure CI passes (backend + frontend)
- Use conventional commits when possible (e.g. `feat:`, `fix:`, `docs:`)

## Coding guidelines
- Backend: type hints where practical; keep public APIs stable
- Frontend: follow Angular style guide; prefer standalone components; tests with Jasmine/Karma
- Lint: run `npm run lint` if present; keep formatting consistent

## DCO or CLA
We use the Developer Certificate of Origin (DCO) model. Sign your commits using the `Signed-off-by` trailer:

```
Signed-off-by: Your Name <you@example.com>
```

You can add this automatically with `git commit -s`.

## Security & secrets
- Never commit secrets, keys or credentials
- Report vulnerabilities via the process in `SECURITY.md`

## Issue triage
- Provide clear reproduction steps and environment details
- Attach logs or screenshots where helpful
- Label issues appropriately (bug, feature, docs, good first issue)

Thanks for helping improve OpenMcpHub!