# Kraken Energy Platform

A portfolio project built to demonstrate the exact tech stack described in the **Kraken Senior Software Engineer (Python/Django)** job posting in Wellington.

It simulates a real-world smart energy platform: customers have meters, submit readings, get placed on tariffs (including a live "Tracker" tariff that follows wholesale half-hourly prices), and receive auto-generated bills — all backed by async Celery workers.

---

## What's in here (and why it matters for the role)

| Feature | Tech | Job requirement addressed |
|---|---|---|
| Custom `User` + `CustomerProfile` with signals | Django auth, `post_save` signal | Domain modelling |
| `Meter` / `MeterReading` models with validation | Django models, DB constraints | Smart meter domain, robust fault-tolerant software |
| Async reading validation (anomaly detection) | Celery `shared_task`, exponential back-off | Celery & async processing |
| MPAN/MPRN format validators | Python validators | Attention to detail, domain modelling |
| `Tariff` / `Tracker` / `Agreement` models | Domain modelling | Tracker tariff (Agile-style wholesale price tracking) |
| Half-hourly `TrackerRate` table | Django ORM, UniqueConstraint | Millions of readings / rates per day at scale |
| Billing service (FIXED, VARIABLE, TRACKER) | Pure Python service layer, `transaction.atomic` | Domain modelling, billing |
| Async bill generation + retry on failure | Celery task, `max_retries`, `default_retry_delay` | Celery & async processing |
| REST API with JWT auth | DRF, `djangorestframework-simplejwt` | HTTP and REST APIs |
| OpenAPI schema + Swagger UI | `drf-spectacular` | HTTP and REST APIs |
| Filtering, ordering, pagination | `django-filter`, DRF | REST API best practices |
| Periodic task scheduler | `django-celery-beat` | Celery beat |
| HTML dashboard | Django templates, Bootstrap 5, Chart.js | Full-stack capability |
| 18 pytest tests (100% passing) | `pytest-django`, `factory-boy`, `pytest-mock` | Writing robust, tested software |
| Docker + docker-compose | Docker | DevOps / deployment |
| `.env`-based configuration | `django-environ` | Twelve-factor app config |

---

## Architecture

```
kraken/
├── accounts/      # Custom User + CustomerProfile, JWT auth endpoints, auto-profile signal
├── meters/        # Meter & MeterReading models, validation task, MPAN/MPRN validators
├── tariffs/       # Tariff (FIXED / VARIABLE / TRACKER), TrackerRate half-hourly slots,
│                  # Agreement (meter ↔ tariff for a date range), rate refresh task
├── billing/       # Bill + BillLineItem, billing service (pure Python, independently testable),
│                  # async bill generation task
├── dashboard/     # HTML views: usage chart, reading submission form, bills, tariff browser
└── mysite/        # Project settings, root URLs, Celery app entry point
tests/
├── factories.py                    # factory-boy factories for all domain models
├── test_api.py                     # REST API integration tests (auth, ownership, task dispatch)
├── test_billing_service.py         # Billing calculation unit tests (exact $ amounts)
├── test_meter_reading_validation.py # Validation logic: reject backwards reads, anomaly detection
└── test_tariff_tracker.py          # Tracker rate generation: 48 slots/day, negative rates
```

### Key design decisions

**Service layer separation** — `billing/services.py` contains pure billing logic with no Celery dependency. `billing/tasks.py` is just a thin async wrapper. This means the business logic is easily unit-tested without spinning up a message broker.

**Tracker tariff** — directly inspired by Octopus Agile: `TrackerRate` stores one row per half-hour slot per tariff. Rates can go negative (excess renewable generation). The billing service matches each reading interval to its slot's wholesale rate.

**Fault-tolerant async tasks** — both the reading validation task and the bill generation task use `bind=True`, `max_retries=3`, and `default_retry_delay` with `self.retry(exc=exc, countdown=2 ** self.request.retries * 60)` for exponential back-off.

**Per-customer data isolation** — every API queryset filters by `request.user.profile`, so customers can never see each other's meters, readings, or bills. Enforced at the model query level *and* validated in the serializer.

---

## Quick start (local)

### Prerequisites

- Python 3.11+
- Redis (for Celery broker — `brew install redis` on macOS)

### 1. Set up

```bash
git clone <repo>
cd kraken_portfolio_project

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env if needed — defaults use SQLite + local Redis
```

### 3. Migrate & seed

```bash
cd kraken
python manage.py migrate
python manage.py createsuperuser
```

### 4. Run

```bash
# Terminal 1 — Django dev server
python manage.py runserver

# Terminal 2 — Celery worker
celery -A mysite worker -l info

# Terminal 3 — Celery beat (periodic tasks)
celery -A mysite beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

Visit:
- **Dashboard** → http://127.0.0.1:8000/
- **Swagger UI** → http://127.0.0.1:8000/api/docs/
- **Django Admin** → http://127.0.0.1:8000/admin/

### 5. Run tests

```bash
cd kraken
pytest tests/ -v
# or with coverage:
pytest tests/ --cov --cov-report=term-missing
```

---

## Docker (full stack)

```bash
docker-compose up --build
```

Brings up: Django, Celery worker, Celery beat, Redis, Postgres.

---

## REST API overview

| Endpoint | Method | Description |
|---|---|---|
| `/api/auth/token/` | POST | Obtain JWT tokens |
| `/api/auth/token/refresh/` | POST | Refresh JWT |
| `/api/auth/register/` | POST | Register new customer |
| `/api/auth/profile/` | GET/PATCH | View/update profile |
| `/api/meters/` | GET | List own meters |
| `/api/meter-readings/` | GET/POST | List / submit readings |
| `/api/meter-readings/usage-summary/` | GET | Monthly kWh totals for chart |
| `/api/tariffs/` | GET | Browse available tariffs |
| `/api/agreements/` | GET | My meter-tariff agreements |
| `/api/bills/` | GET | My bills |
| `/api/schema/` | GET | OpenAPI 3.0 schema |
| `/api/docs/` | GET | Swagger UI |

---

## Tracker tariff explained

The `refresh_tracker_rates` Celery task runs daily and generates 48 half-hourly rate slots for each active Tracker tariff. Rates are seeded with a simulated wholesale price (base ± random volatility), and **can go negative** during periods of excess renewable generation — exactly like Octopus Agile does in production.

When a bill is generated for a Tracker meter, the billing service matches each reading interval to its corresponding rate slot via a DB lookup on `valid_from ≤ midpoint < valid_to`, rather than using a flat unit rate.
