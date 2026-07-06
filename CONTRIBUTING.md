# Contributing to StadiumMind AI

## Getting started

```bash
git clone <repo> && cd stadiummind-ai
docker compose up -d postgres redis
(cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt)
(cd frontend && npm install)
```

Run the stack: `uvicorn app.main:app --reload` (backend) and `npm run dev` (frontend).

## Standards

- **Python**: ruff (line length 110), full type hints, async throughout.
  Business logic lives in `app/services`, DB access only in `app/repositories`.
- **TypeScript**: strict mode, no `any`. Shared types in `src/lib/types.ts`
  must mirror backend Pydantic schemas.
- **Commits**: conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`).

## Before opening a PR

```bash
cd backend && ruff check app tests && pytest
cd frontend && npm run typecheck && npm run build
```

CI runs the same gates plus Playwright E2E and Docker builds; all must pass.

## Pull requests

1. Branch from `main` (`feat/<topic>`).
2. Add or update tests for any behavior change — new endpoints need pytest
   coverage; new UI flows need a Playwright spec.
3. Update docs (`docs/api.md`, `docs/architecture.md`) when contracts change.
4. Keep PRs focused; one logical change per PR.

## Code review checklist

- [ ] RBAC dependency present on any new endpoint
- [ ] Pydantic validation on all inputs
- [ ] Gemini call sites include a deterministic fallback
- [ ] ARIA labels / keyboard support on interactive UI
- [ ] No secrets, no TODOs, no dead code
