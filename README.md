# LEP Multi-Country Platform

Centralized operations platform for Let's End Poverty (LEP). Supports country-level operations in **Westeros**, **Essos**, and **Ulthos** with an HQ-level consolidated dashboard and a scoped REST API for the central-to-country communication path.


## Architecture at a glance

Shared-schema multi-tenancy on PostgreSQL with row-level isolation enforced in a single `CountryScopedQuerySet.for_user()` method. LEP Administrators see across countries; Country Administrators and Country Officers are strictly scoped to their assigned country.

See [ARCHITECTURE.md](ARCHITECTURE.md) for diagrams and the production deployment story, and [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md) for the options analysis behind every significant choice.


## Stack

- pip
- SQLite is configured for local development. You may change to PostgreSQL and document the setup.
- Python 3.12
- Django 5.2
- Django REST Framework
- PostgreSQL 16 (via Docker Compose)
- Bootstrap 5 (provided in starter)
- `django-filter`, `django-environ`


## Prerequisites

- Python 3.10 or newer
- Docker (for PostgreSQL)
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

docker compose up -d                 # PostgreSQL on :5432
cp .env.example .env                 # then edit SECRET_KEY

python manage.py migrate
python manage.py seed_demo           # idempotent: countries, configs, users, sample records
python manage.py runserver
```

Open http://127.0.0.1:8000/


## Demo credentials
Username	    Role	                Country	        Password
lep_admin	    LEP Administrator	    —	            demo-pass-123
wes_admin	    Country Admin	        Westeros	    demo-pass-123
wes_officer	    Country Officer	        Westeros	    demo-pass-123
ess_officer	    Country Officer	        Essos	        demo-pass-123


## Environment variables

Variable	        Required    Description
SECRET_KEY	        yes	        Django secret key
DEBUG	            no	        True/False, default False in base settings
ALLOWED_HOSTS	    no	        Comma-separated hostnames
DATABASE_URL	    es	        postgres://user:pass@host:port/db
SECURE_SSL_REDIRECT	no	        Production-only, default True in prod.py


## Docker Compose

PostgreSQL 16 is provisioned via docker-compose.yml. Common commands:

```bash
    docker compose up -d              # start Postgres in the background
    docker compose ps                 # confirm health
    docker compose logs -f db         # follow logs
    docker compose down               # stop (data persists in named volume)
    docker compose down -v            # stop AND delete data (fresh start)
```

The named volume pgdata persists data between down/up cycles. Use down -v when you need a clean database (e.g., after a schema change during development).


## Tests

```bash
    python manage.py test
```

Test suite covers the permission matrix, cross-country denial, throttling, validation, and error-leak regressions. See [API.md](API.md) for the endpoint contract being verified.


## API
Base path: /api/v1/. Token auth via POST /api/v1/auth/token/(username + password → {"token": "..."}). Session auth also supported for the UI. Full contract in [API.md](API.md).


## Deployment

The prototype runs as a single deployment with logical isolation. Production target — documented but not built here — is one Django instance per country with a central aggregator pulling each country's API over HTTPS with scoped service tokens. See [ARCHITECTURE.md](ARCHITECTURE.md).