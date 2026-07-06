# Security Policy

## Controls implemented

### Authentication & authorization
- **JWT** (HS256) with short-lived access tokens (30 min) and refresh tokens (7 days);
  token type is verified so refresh tokens cannot be used for API access and vice versa.
- **RBAC** with a five-tier hierarchy (`fan < volunteer < operator < commander < admin`)
  enforced by declarative FastAPI dependencies on every protected router.
- Self-registration is restricted to `fan`/`volunteer`; privileged roles are
  provisioned server-side only (no privilege self-escalation).
- Passwords hashed with **bcrypt** (passlib); generic error messages prevent
  user enumeration.

### Transport & headers
Every response carries: `Content-Security-Policy`, `Strict-Transport-Security`,
`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`,
`Permissions-Policy` (backend middleware and Next.js headers — Helmet-equivalent
coverage on both tiers).

### Input handling
- **Pydantic** validates every request body/query: enum-constrained types,
  length caps (chat 4 000 chars, history 20 turns), regex-constrained language
  codes and zone codes.
- SQLAlchemy parameterized queries throughout — no string-built SQL.
- React's default escaping + CSP; no `dangerouslySetInnerHTML` anywhere.

### Abuse prevention
- Redis-backed fixed-window **rate limiting** (120 req/min/IP, HTTP 429 +
  `Retry-After`), degrading to in-process limiting if Redis is unavailable.
- **CORS** allowlist from environment; credentials restricted to configured origins.
- WebSocket connections require a valid JWT before upgrade completes.

### Auditing & observability
- **Audit log** table records actor, action, resource and detail for logins,
  registrations, incident creation and status changes.
- Structured JSON logs with per-request correlation IDs (`x-request-id`).

### Secrets
- All secrets come from environment variables (`.env` is gitignored;
  `.env.example` documents every variable). Nothing sensitive is committed.
- Docker images run as non-root users.

### AI-specific safeguards
- Prompts embed only server-side telemetry; user text is length-capped and the
  system persona constrains outputs to grounded, safety-first responses.
- Model output that fails JSON validation is discarded in favor of the
  deterministic fallback — malformed or adversarial output cannot corrupt state.

## OWASP Top 10 mapping

| Risk | Mitigation |
|---|---|
| A01 Broken Access Control | Hierarchical RBAC dependencies; deny-by-default routers |
| A02 Cryptographic Failures | bcrypt, HS256 with ≥32-char key, HSTS |
| A03 Injection | Pydantic validation, parameterized ORM, React escaping, CSP |
| A04 Insecure Design | Clean architecture; single AI boundary; fallback parity |
| A05 Security Misconfiguration | Hardened headers, non-root containers, no debug in prod |
| A07 Auth Failures | Token-type checks, short TTLs, generic auth errors, rate limiting |
| A08 Data Integrity | Validated AI output; audit trail on privileged mutations |
| A09 Logging Failures | Structured JSON logs, request IDs, audit table |

## Reporting a vulnerability

Email **security@stadiummind.ai** with reproduction steps. You will receive an
acknowledgement within 48 hours. Please do not open public issues for
security reports.
