# Architecture

## Prototype (what is built)

Single Django deployment, shared schema (SQLite in local dev,
PostgreSQL in staging/production via `DJANGO_DATABASE_URL`),
row-level isolation via a reusable scoped queryset. The central
dashboard uses one intentionally named bypass
(`records.services.consolidated_stats`) accessible only to LEP
Administrators.

```mermaid
flowchart LR
    B[Browser / API client] -->|session or token| A[Django + DRF]
    subgraph Django application
        A --> AUTH[AuthN: Session + Token]
        AUTH --> THR[Throttle: anon / user / scoped]
        THR --> PERM[Permissions: role + country]
        PERM --> QS["CountryScopedQuerySet.for_user()"]
        PERM --> AGG["consolidated_stats() LEP-admin only"]
        QS --> ORM[Django ORM]
        AGG --> ORM
    end
    ORM --> PG[(SQLite dev / PostgreSQL prod)]
```

### Data flow — country user

1. Authenticate (session or token).
2. Request arrives at DRF.
3. Permission class confirms role and country binding via
   `accounts.utils.role_of` / `country_id_of`.
4. Queryset from `for_user(user)` →
   `filter(country_id=country_id_of(user))`.
5. Object-level `IsSameCountryObject` re-checks on detail routes.
6. Response is scoped by construction.

### Data flow — LEP Administrator

1. Authenticate.
2. `IsLEPAdmin` grants access.
3. `for_user(user)` returns the full queryset (LEP admins are the
   only role for which the filter is skipped).
4. The central dashboard calls `consolidated_stats()` — the single
   named bypass, docstring-guarded, grep-auditable.

### Isolation guarantees

- **Read:** enforced by `CountryScopedQuerySet.for_user()`. Every
  view's `get_queryset` must call it — reviewed and tested.
- **Write:** `perform_create` sets `country` from `request.user`,
  ignoring any client-supplied `country`. `country` is read-only in
  `OperationalRecordSerializer`. Tested.
- **Object detail:** `IsSameCountryObject` returns 404 (via scoped
  queryset) rather than 403 for cross-country access, avoiding ID
  enumeration.
- **Bypass auditability:** exactly one call site bypasses scoping
  (`consolidated_stats`), with a docstring naming the constraint.
- **Single accessor seam:** all role/country reads go through
  `accounts.utils` (`role_of`, `country_of`, `country_id_of`,
  `is_lep_admin`) rather than `user.profile.*` directly. If the
  project later migrates to a custom `AUTH_USER_MODEL`, only this
  module changes.

## Country-specific customization

`CountryConfig.settings` is a `JSONField` holding country-specific
behavior as **data, not forked code**: `requires_district`, permitted
`programs`, workflow flags. Adding a country with different rules is a
row, not a code path. The serializer consults
`country.config.get("requires_district")` — the config seam in action.

For a substantially different workflow (Reflection Q2), the extension
path is a `WorkflowStrategy` registry keyed by country code, behind
the same serializer/endpoint contract. The prototype ships the config
hook; it does not implement a second workflow to keep the 2-day scope
honest.

## App structure

- `core` — thin UI + health (starter). Dashboard routing, records
  list, unchanged health endpoint.
- `accounts` — UserProfile + `accounts.utils` accessor seam.
- `countries` — Country, CountryConfig.
- `records` — OperationalRecord + `for_user` scoping + aggregation
  services (with the one named bypass).
- `api` — DRF permissions, serializers glue, views, urls, exceptions.

See `TECHNICAL_DECISIONS.md#app-structure--thin-core-domain-apps`.

## Production deployment target (documented, not built)

The prototype uses a single deployment for speed of demonstration.
Production reality for LEP differs per country: data residency
requirements, potentially different cloud providers, independent
release cadences, and regulatory constraints. The target architecture
is:

```mermaid
flowchart LR
    HQ[HQ Dashboard + Aggregator] -->|HTTPS + service token| W[Westeros instance]
    HQ -->|HTTPS + service token| E[Essos instance]
    HQ -->|HTTPS + service token| U[Ulthos instance]
    W --- WDB[(WES PostgreSQL)]
    W --- WCFG[WES CountryConfig]
    E --- EDB[(ESS PostgreSQL)]
    U --- UDB[(ULT PostgreSQL)]
    HQ --- CACHE[(Aggregate cache / rollups)]
```

Properties:

- Each country's database is physically separate — satisfies
  residency requirements and limits blast radius.
- Central aggregator is **read-only** across countries, pulling
  `/api/v1/countries/{id}/dashboard/` and `/api/v1/records/` over
  HTTPS with a service token scoped to the aggregator.
- The same codebase deploys to every instance; country behavior is
  configuration, not branch.
- Release cadence per instance; HQ aggregator tolerates version skew
  because it consumes stable API contracts.
- Failure mode: a down country instance shows stale cached data in
  HQ, not a broken dashboard.

## Why not schema-per-tenant or DB-per-country for the prototype?

See `TECHNICAL_DECISIONS.md#multi-tenancy`. Short version: shared
schema makes HQ aggregation a single SQL query rather than an N-way
fan-out, and the 2-day budget is better spent on isolation
correctness and test coverage than on tenancy plumbing.