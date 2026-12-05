# Technical Decisions

Each section records the problem, the options considered, the choice, and the trade-off accepted. Rejected options are listed because the assessment grades ability to defend decisions, not just outcomes.


## Multi-tenancy

**Problem.** Isolate country data while permitting HQ aggregation and scaling to additional countries without a rewrite.

| Option                                          | Isolation             | HQ Aggregation           | Effort (2d) | Decision                                                               |
| ----------------------------------------------- | --------------------- | ------------------------ | ----------- | ---------------------------------------------------------------------- |
| Shared DB, shared schema (`country` FK)         | Medium (app-enforced) | One SQL query            | Low         | **Chosen for prototype**                                               |
| Shared DB, schema-per-tenant (`django-tenants`) | High                  | N-way fan-out            | High        | Rejected: aggregation complexity not justified for 3 tenants in |
| Database-per-country                            | Highest               | Cross-service federation | Very high   | **Production target** (see `ARCHITECTURE.md`) — not built in prototype |
| Thread-local tenant middleware                  | Medium                | Easy                     | Low         | Rejected: implicit, async-unsafe, hard to reason about in reviews      |


**Trade-off accepted.** Row-level isolation depends on every query using `for_user()`. Mitigations: single centralized manager method, one named bypass for HQ aggregation, negative tests for cross-country access, and a documented upgrade path to Postgres Row-Level Security.


## Query scoping

**Problem.** Prevent cross-country data leaks.

| Option                                        | Safety                        | Debuggability | Decision                                      |
|-----------------------------------------------|-------------------------------|---------------|-----------------------------------------------|
| Permission classes only                       | Low — one missed filter leaks | High          | Rejected                                      |
| `QuerySet.for_user(user)` on a custom manager | High — safe path is default   | High          | **Chosen**                                    |
| Thread-local middleware                       | High                          | Low           | Rejected (see above)                          |
| Postgres RLS                                  | Highest                       | Medium        | Documented upgrade, not built                 |


## Authentication

| Option          | Fit for UI | Fit for Service-to-Service | Decision                                |
| --------------- | ---------- | -------------------------- | --------------------------------------- |
| Session auth    | Excellent  | Poor                       | **Chosen for UI**                       |
| DRF Token auth  | Good       | Good                       | **Chosen for API**                      |
| JWT (simplejwt) | Good       | Excellent                  | Production upgrade — rotation and expiry |


Prototype uses Token auth for API because it is a single DRF import and provides a clean demonstration. Production would move to JWT with short-lived access tokens, refresh rotation, and per-country service tokens for the aggregator.


## Roles

| Option                      | Flexibility      | Simplicity | Decision                                            |
| --------------------------- | ---------------- | ---------- | --------------------------------------------------- |
| `role` field with choices   | Fixed to 3 roles | High       | **Chosen**                                          |
| Django Groups + permissions | Extensible       | Medium     | Rejected: over-engineering for a fixed role model   |
| Separate Role model + M2M   | Most flexible    | Low        | Rejected: complexity without a current use case     |


Roles: `LEP_ADMIN`, `COUNTRY_ADMIN`, `COUNTRY_OFFICER`. Enforced by a `CheckConstraint`-style validation that non-LEP roles must have a country.


## Country customization

| Option                             | Effort        | Reuse | Decision                                               |
| ---------------------------------- | ------------- | ----- | ------------------------------------------------------ |
| Fork per country                   | Low initially | None  | Rejected — the brief explicitly forbids duplication    |
| `CountryConfig.settings` JSONField | Low           | High  | **Chosen** — behavior as data                          |
| Dedicated config tables per concern| Medium        | High  | Rejected: premature schema for 3 tenants               |
| Feature-flag service               | High          | High  | Production upgrade                                     |


**Trade-off.** `JSONField` is unvalidated by default. Mitigation documented as a production improvement: JSON-schema-validate the `settings` payload at write time.


## API view structure

| Option                                        | Consistency | Explicitness | Decision               |
| --------------------------------------------- | ----------- | ------------ | ---------------------- |
| ViewSets + Router for all endpoints           | High        | Low          | Rejected for non-CRUD  |
| Explicit APIView per endpoint                 | Low         | High         | Rejected for CRUD      |
| **ViewSets for CRUD, APIView for aggregates** | High        | High         | **Chosen**             |


`records` and `countries` are ViewSets (router-friendly); the two dashboard endpoints are non-CRUD aggregates that benefit from explicit `APIView`. The mix is documented at the URL layer.


## Rate limiting

| Option                 | Persistence               | Decision                        |
| ---------------------- | ------------------------- | ------------------------------- |
| DRF in-memory throttle | Resets on process restart | **Chosen for prototype**        |
| Redis-backed throttle  | Durable across deploys    | Production upgrade (documented) |


Per-scope rates: `anon` 20/min, `user` 120/min, `records_write` 30/min, `dashboard` 60/min. Writes are stricter than reads because they mutate country-scoped state.


## Settings layout

`settings/` package with `base.py`, `dev.py`, `prod.py`, driven by `django-environ`. `prod.py` enforces `DEBUG=False`, HSTS, secure cookies, and JSON-only renderer (no browsable API in production).


## Commit strategy

Design documents land before implementation. Each subsequent feature commit references the decision it implements. Tests are committed alongside the code they cover. This produces a history where the *reasoning* is visible, which is the assessment's stated interest.


## Reflections

### 1. How would you deploy and maintain this across Westeros, Essos, and Ulthos?

One Django instance per country, each with its own PostgreSQL, deployed to infrastructure that satisfies that country's residency and regulatory requirements. 
A central LEP aggregator service — the only component that talks to all instances — pulls `/api/v1/countries/{id}/dashboard/` and `/api/v1/records/` over HTTPS using per-country service tokens, and writes consolidated stats into an HQ cache or warehouse for the central dashboard. 
Each instance uses the same codebase; country behavior is `CountryConfig` data.
Release cadence per instance; the aggregator tolerates version skew because it consumes stable API contracts. Secrets are managed per region. CI/CD pipelines are per instance with shared image promotion.

### 2. How would you accommodate a country introducing a substantially different operational workflow?

First extension: `CountryConfig.settings` flags. `requires_district` is already enforced this way. 
If the divergence is a different state machine, introduce a `WorkflowStrategy` registry keyed by country code, behind the same serializer/endpoint contract. The strategy module owns allowed transitions and validation; the endpoint and the aggregation queries stay unchanged. A fork is a last resort and is only justified if the workflow implies different *entities*, not different transitions.

### 3. Biggest architectural or technical risks?

- **Row-level isolation is only as strong as its weakest query.**
  Mitigation: single `for_user()` entry point, one named bypass, negative tests, and a documented RLS upgrade.
- **In-memory throttle resets on deploy.** A determined abuser could
  burst at deploy time. Mitigation: Redis-backed throttle in production.
- **Unvalidated `CountryConfig.settings`.** A malformed config could
  cause runtime errors. Mitigation: schema validation at write time.
- **HQ aggregation query performance at scale.** A per-request scan of
  all records will not scale. Mitigation: materialized views or nightly rollups feeding a `DailyCountryRollup` table.
- **Token auth has no expiry.** Mitigation: JWT with refresh rotation in production.

### 4. What would you improve with another week?

Postgres Row-Level Security as defense in depth; Redis throttling; JWT with refresh/rotation and service-token scoping for the aggregator; JSON-schema validation on `CountryConfig`; materialized aggregate views for the central dashboard; containerized CI; an audit log on every cross-country access by an LEP Administrator; and a rehearsal of the per-country-instance deployment with a live aggregator to validate the documented production target.
