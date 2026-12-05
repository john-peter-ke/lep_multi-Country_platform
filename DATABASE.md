# Database

**Local dev:** SQLite (starter default). **Staging / production:**
PostgreSQL 16 via `DJANGO_DATABASE_URL`. Django ORM. Migrations are
version-controlled under each app's `migrations/` directory.

## ER diagram

```mermaid
erDiagram
    auth_user ||--|| UserProfile : "extended by"
    Country ||--o{ UserProfile : "assigned to"
    Country ||--|| CountryConfig : "configured by"
    Country ||--o{ OperationalRecord : "owns"
    auth_user ||--o{ OperationalRecord : "creates"

    Country {
        bigint id PK
        varchar(3) code UK
        varchar(100) name
        boolean is_active
        datetime created_at
    }

    CountryConfig {
        bigint id PK
        bigint country_id FK "UK"
        jsonb settings
    }

    UserProfile {
        bigint id PK
        bigint user_id FK "UK -> auth_user.id"
        varchar role "LEP_ADMIN | COUNTRY_ADMIN | COUNTRY_OFFICER"
        bigint country_id FK "nullable for LEP_ADMIN"
    }

    OperationalRecord {
        bigint id PK
        varchar(50) beneficiary_reference
        bigint country_id FK
        varchar(100) district
        varchar(100) program
        varchar(20) status
        date registration_date
        bigint created_by_id FK "nullable, SET_NULL"
        datetime created_at
    }
```

## Key design decisions

### `UniqueConstraint(country, beneficiary_reference)` — not global unique

Beneficiary references are country-local. `WES-0001` and `ESS-0001`
are distinct people in distinct countries. A global unique would
wrongly forbid this. The composite constraint enforces the correct
business rule: uniqueness *within* a country.

### `on_delete=PROTECT` for `OperationalRecord.country`

Deactivating a country is a deliberate data-migration decision, never
a cascade. `PROTECT` forces an explicit migration or archival step
before a country row can be removed.

### Composite indexes lead with `country`

Every scoped query filters on `country_id`, so:

- `idx_country_status (country_id, status)` — serves the per-country
  dashboard's status breakdown in one index.
- `idx_country_regdate (country_id, registration_date)` — serves
  records list ordering and date-range filters.

An index on `status` alone would not be used by scoped queries
because the cardinality within a single country is low.

### `CountryConfig.settings` as `JSONField`

The customization seam. Country-specific behavior
(`requires_district`, permitted programs, workflow flags) is stored
as data rather than expressed as code paths. Adding a country with
different rules is a row insert, not a deploy.

**Known gap:** `JSONField` is unvalidated. Documented production
improvement: JSON-schema validation at write time.

### `created_by` uses `SET_NULL`

An operator leaving the organization must not orphan their historical
records. The record survives; the creator reference becomes null.
Historical attribution is preserved via audit log (production
improvement).

### `UserProfile.country` nullable only for `LEP_ADMIN`

Enforced in `UserProfile.clean()`. A `COUNTRY_ADMIN` or
`COUNTRY_OFFICER` without a country binding would silently fail
isolation; the model refuses to create one. Uses `UserProfile`
(1:1 to `auth.User`) rather than a custom `AUTH_USER_MODEL`; see
`TECHNICAL_DECISIONS.md#roles--userprofile-over-custom-user`.

## Migration strategy across environments

- **Local development:** `makemigrations` after each model change,
  committed to the repo. `migrate` against SQLite (dev default) or
  Postgres (via `DJANGO_DATABASE_URL`).

  **Migration order** must be `countries.0001` → `accounts.0001` →
  `records.0001` (each app's FKs depend on the previous). Generate
  all three in one `makemigrations` invocation so Django sets the
  dependencies automatically; verify with
  `python manage.py showmigrations accounts`.

- **Review:** migration files are part of the diff; reviewers read
  them as schema changes, not generated noise. Any data migration is
  a separate, explicitly written migration.

- **Staging / Production (documented target):**
  - Migrations run as a pre-deploy job, not inside the app start.
  - Additive-only pattern for breaking changes: add column (nullable)
    → backfill via data migration → switch reads → drop old column in
    a later release.
  - Each country's instance runs its own migration; the aggregator
    service does not migrate country databases.

## Sample data

`seed_demo` creates:

- **Countries:** `WES` (Westeros), `ESS` (Essos), `ULT` (Ulthos).
- **`CountryConfig` per country:** Westeros sets
  `requires_district: true` to demonstrate the config seam.
- **Sample `OperationalRecord` counts:** matching the assessment
  brief (`120` / `85` / `95`) — derived from records, never hardcoded
  in views.
- **Demo users:** one per role.

The command is idempotent (`get_or_create`) and safe to re-run.