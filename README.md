# LEP Multi-Country Platform

Centralized operations platform for Let's End Poverty (LEP). Supports
country-level operations in **Westeros**, **Essos**, and **Ulthos**
with an HQ-level consolidated dashboard and a scoped REST API for the
central-to-country communication path.

## Architecture at a glance

Shared-schema multi-tenancy with row-level isolation enforced in a
single `CountryScopedQuerySet.for_user()` method. LEP Administrators
see across countries; Country Administrators and Country Officers are
strictly scoped to their assigned country.

See [ARCHITECTURE.md](ARCHITECTURE.md) for diagrams and the production
deployment story, and [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md)
for the options analysis behind every significant choice.

## Stack

- Python 3.12
- Django 5.2
- Django REST Framework
- **Local dev:** SQLite (starter default — zero external dependencies)
- **Staging / production:** PostgreSQL 16 via Docker Compose
- Bootstrap 5 (provided in starter)
- `django-filter`, `django-environ`, `psycopg2-binary`
- `TIME_ZONE = "Africa/Kigali"` (preserved from starter)

## Prerequisites

- Python 3.12 or newer
- Docker (optional — only needed for Postgres parity via `docker-compose.yml`)
- Git

## Quick start

```bash
git clone <repo> lep-platform && cd lep-platform

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env                 # then edit SECRET_KEY

python manage.py migrate
python manage.py seed_demo           # idempotent: countries, configs, users, sample records
python manage.py runserver
```

Open http://127.0.0.1:8000/


## Optional Docker Compose

PostgreSQL 16 is provisioned via docker-compose.yml. Common commands:

```bash
    docker compose up -d              # start Postgres in the background
    docker compose ps                 # confirm health
    docker compose logs -f db         # follow logs
    docker compose down               # stop (data persists in named volume)
    docker compose down -v            # stop AND delete data (fresh start)
```

The named volume pgdata persists data between down/up cycles. Use down -v when you need a clean database (e.g., after a schema change during development).


# Environment variables

The project preserves the starter's DJANGO_-prefixed names so existing .env files continue to work.

Variable	                Required	Description
DJANGO_SECRET_KEY	        yes	        Django secret key (default: dev-only placeholder)
DJANGO_DEBUG	            no	        True/False; dev.py forces True
DJANGO_ALLOWED_HOSTS	    no	        Comma-separated; default 127.0.0.1,localhost
DJANGO_DATABASE_URL	        no	    postgres://user:pass@host:port/db; unset = SQLite
DJANGO_SECURE_SSL_REDIRECT	no	    Production-only; default True in prod.py

# Demo credentials
Username	    Role	            Country	    Password
lep_admin	    LEP Administrator	—	        demo-pass-123
wes_admin	    Country Admin	    Westeros	demo-pass-123
wes_officer	    Country Officer	    Westeros	demo-pass-123
ess_officer	    Country Officer	    Essos	    demo-pass-123

## Tests

```bash
    python manage.py test
```

Test suite covers the permission matrix, cross-country denial, throttling, validation, and error-leak regressions. See [API.md](API.md) for the endpoint contract being verified.


## API
Base path: /api/v1/. Token auth via POST /api/v1/auth/token/(username + password → {"token": "..."}). Session auth also supported for the UI. Full contract in [API.md](API.md).


## Deployment

See [ARCHITECTURE.md#production-deployment-target](ARCHITECTURE.md#production-deployment-target).