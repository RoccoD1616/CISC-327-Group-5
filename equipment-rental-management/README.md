# Equipment Rental Management (ERM)

A small Flask REST API for tracking equipment, renters, and rentals. Data is
stored **in memory** (plain Python objects, no database) and is reset every
time the app restarts — this project is meant to run before you've covered
databases.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete equipment and renters, and
check equipment in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Equipment | `/ui/equipment` |
| Renters | `/ui/renters` |
| Rentals | `/ui/rentals` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Equipment**: `id, name, category, total_units, available_units`
- **Renter**: `id, name, email, membership_date`
- **Rental**: `id, equipment_id, renter_id, rental_date, due_date, return_date, reminder_sent`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/equipment` or `/equipment?name=<search>` | List all equipment or search by case-insensitive partial name |
| POST | `/equipment` | Add an equipment item |
| GET | `/equipment/<id>` | Get one equipment item |
| PUT | `/equipment/<id>` | Update an equipment item |
| DELETE | `/equipment/<id>` | Delete an equipment item |
| GET | `/renters` | List all renters |
| POST | `/renters` | Create a renter |
| GET | `/renters/<id>` | Get one renter |
| PUT | `/renters/<id>` | Update a renter |
| DELETE | `/renters/<id>` | Delete a renter |
| POST | `/rentals` | Check out equipment (`equipment_id`, `renter_id`) |
| PUT | `/rentals/<id>/return` | Return rented equipment |
| GET | `/rentals?renter_id=&equipment_id=` | Look up rentals |
| POST | `/rentals/<id>/remind` | Send the renter a return reminder (only if the rental is active, due within 2 days or overdue, and not already reminded) |

## Notifications

`notification_service.py` (beside `run.py`, outside `app/`) is a local
simulator: it makes no network calls and keeps sent notifications in memory.
`POST /rentals/<id>/remind` calls `send_notification(renter.email, subject,
message)`:

- **Sent:** HTTP 200, `{"reminder_sent": true, ...}`; the rental's
  `reminder_sent` becomes `true`.
- **Conditions not met** (not due within 2 days, or already reminded): HTTP
  200, `{"reminder_sent": false, "reason": ...}`; no notification is sent.
- **Service failed** (`send_notification` returned `False`): HTTP 503,
  `{"reminder_sent": false, "error": ...}`; the rental is unchanged so the
  reminder can be retried.
- Unknown rental or renter: 404. Already returned: 400. No notification is
  sent in either case.

## Equipment Name Search

GET /equipment?name=kay searches equipment names using case-insensitive
partial matching. For example, it matches both "Touring Kayak" and
"KAYAK Double". Surrounding whitespace in the search is ignored.

The endpoint returns HTTP 200 with matching equipment records.
If nothing matches, it returns an empty list. An omitted, empty, or
whitespace-only name parameter returns all equipment.

Searching does not modify stored records. This enhancement supports R5.
Tests in tests/test_rocco.py verify matching, exclusion of unrelated
equipment, no matches, blank or omitted searches, and record preservation.

## Tests

Unit and integration tests (Flask test client, no server needed):

```bash
python -m pytest -v --ignore=tests/e2e
```

## Prerequisites

- Python 3.12 and `pip`
- Docker Desktop (Windows/macOS) or Docker Engine (Linux), checked with
  `docker --version`
- For the end-to-end tests: Playwright for Python and its Chromium browser.
  `pytest-playwright` is listed in `requirements.txt`; the browser is
  installed once with:

```bash
pip install -r requirements.txt     # includes pytest-playwright
python -m playwright install chromium
```

## Running with Docker

All commands are run from this folder (`equipment-rental-management/`,
where the `Dockerfile` is). The container serves the app on
`0.0.0.0:5000` inside the container; `-p 5000:5000` publishes it on
**port 5000** of the host.

| Step | Command |
|---|---|
| Build the image | `docker build -t cisc327-a4 .` |
| Run the container | `docker run --rm -p 5000:5000 cisc327-a4` |
| Open the app | <http://localhost:5000/> |
| Stop the container | `Ctrl+C` in its terminal, or `docker stop <container-id>` (from `docker ps`) |
| Run in the background instead | `docker run -d --rm --name erm -p 5000:5000 cisc327-a4`, then `docker stop erm` |

The published image can be run without building it:

```bash
docker pull dpassailaigue/cisc327-a4:latest
docker run --rm -p 5000:5000 dpassailaigue/cisc327-a4:latest
```

> **Data does not persist.** The app keeps everything in memory, exactly as
> in Assignment 3. All equipment, renters and rentals are lost when the
> container (or the local `python run.py` server) stops. There is no
> database, volume or Docker Compose setup.

The `.dockerignore` keeps `.git`, virtual environments, `__pycache__`,
tests, coverage/Playwright output and local secrets out of the build
context, and the image only copies `run.py`, `notification_service.py`
and `app/`.

## End-to-end (E2E) tests

The browser-based tests in `tests/e2e/` use Playwright to drive the real
HTML interface over HTTP. They do **not** start the app themselves, so
start it first in one terminal, then run the tests from a second terminal.

1. Start the app, **either** locally **or** in Docker (not both: they
   share port 5000):

   ```bash
   python run.py                                # local
   docker run --rm -p 5000:5000 cisc327-a4      # Docker
   ```

2. Run the tests (add `--headed` to watch the browser):

   ```bash
   python -m pytest tests/e2e -v --headed
   ```

The tests target `http://127.0.0.1:5000` by default. To use another
address, pass `--base-url http://host:port` or set `E2E_BASE_URL`. If the
app is not reachable, every E2E test fails with a message saying so.

Each test creates the equipment and renters it needs with unique names,
so the tests can run in any order, repeatedly, against a server that
already holds data. Restart the app (or container) to start from empty.

| File | Member | Scenarios |
|---|---|---|
| `tests/e2e/test_a4_dartagnan.py` | D'Artagnan Passailaigue | Check out and return equipment (success); check out an unknown equipment ID (error) |
| `tests/e2e/test_a4_rocco.py` | Rocco DeStefano | Delete a renter and verify the row stays absent after reload (success). Submit an email missing `@` and verify the form rejects it and creates no renter (invalid input). |

