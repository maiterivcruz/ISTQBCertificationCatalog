# ISTQB Certification Catalog

A Django web app for browsing the full ISTQB® certification catalog and practicing sample exam questions, with per-certification navigation, radio-button answer selection, auto-grading, syllabus downloads, and a pass/fail score counter.

🌐 **Live Demo:** [https://istqbcertificationcatalog.onrender.com/](https://istqbcertificationcatalog.onrender.com/)

> **Note:** Because the app is hosted on Render's free tier, the service automatically spins down after a period of inactivity. If accessing the site for the first time or after idle time, please allow 1–2 minutes for the instance to spin up and load.

## Features

- Certification catalog landing page covering **26 ISTQB® certifications** (Core Foundation, Core Advanced, Specialist, and Expert Level), organized by category
- Category filter on the catalog page powered by the certifications API
- Each card links to its official **Syllabus PDF**, plus interactive **Exam** buttons for certifications with loaded sample exam questions
- Questions displayed as cards with radio-button answer options
- **Submit** button grades all answers at once; correct/wrong highlighted in green/red, and unanswered questions count as pending and earn zero points
- Sticky header with Correct / Wrong / Pending counters that filter questions after submission, and a Pass/Fail status badge. Ungraded questions appear under the Pending filter but are not included in its count.
- **Reset** button clears all selections and scores
- **Shuffle** button randomizes the question order; **Reset** restores the original order
- Left sidebar to switch between exam sets and jump to the syllabus PDF
- Exam button labels adapt automatically: certifications with a single loaded exam just show **Exam**; CTFL (which has multiple sets) shows **Exam A/B/C/D** plus **Appendix A**
- Admin panel to add, edit, and reorder questions
- External CSS files for shared, catalog, and exam-page styles
- Django REST Framework APIs list certifications and grade submissions; JavaScript handles results, reset, and shuffle

## Requirements

- Python 3.12+
- Django 6.x (installed via virtual environment)
- Django REST Framework (certification and exam APIs)
- `pypdf` (for parsing sample exam PDFs)

## Setup

```bash
# 1. Clone / navigate to the project
cd ISTQBCertificationCatalog

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Create your local environment file and replace its SECRET_KEY placeholder
cp .env.example .env
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'

# 5. Apply migrations
python manage.py migrate

# 6. (Optional) Create an admin superuser
python manage.py createsuperuser

# 7. Start the development server
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser. The database (`db.sqlite3`) already ships with sample exam questions seeded for 21 certifications — no seeding step is required to try the app.

## APIs

### List certifications

`GET /api/certifications/` returns a JSON array with each certification's `id`, `title`, `short`, `description`, `category`, and `category_slug`. Filter by category name or slug, without regard to case:

```text
/api/certifications/?category=core-foundation
/api/certifications/?category=core-advanced
/api/certifications/?category=specialist-technologies-and-approaches
```

The response includes the slugs for all other categories. An unknown category returns an empty array; an empty `category` returns HTTP 400. The catalog page uses this API when its category filter changes.

### Submit an exam

`POST /api/exam/<certification>/<exam>/submit/` accepts JSON containing question IDs and selected option letters:

```json
{"answers": {"123": ["a"], "124": ["b", "c"]}}
```

Omitted IDs and empty lists represent unanswered questions. The response includes `correct`, `wrong`, `pending`, and `ungraded` counts; `earned_points`, `max_points`, and `status` (`Passed` or `Failed`); and a `questions` list with each question's `id`, `status`, `correct_options`, and escaped, formatted `explanation_html`. Multiple-choice answers must match all correct options. Pending questions earn zero points. Questions without an answer key are excluded from the available points; if answered, they are reported as `ungraded`.

The endpoint requires a Django CSRF token: load an exam page to receive the cookie and send its token in the `X-CSRFToken` header. Invalid answers return HTTP 400, an unknown certification or exam returns 404, and a missing or invalid CSRF token returns 403. Results are not stored.

## Render Deployment

- **Live Service URL:** [https://istqbcertificationcatalog.onrender.com/](https://istqbcertificationcatalog.onrender.com/)  
  *(Free tier spins down when idle; cold starts may take ~1–2 minutes on first request).*

The WSGI application is `config.wsgi:application`. Set these Render environment variables:

| Key | Value |
|---|---|
| `SECRET_KEY` | Generate a fresh key; do not reuse the local key |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | `istqbcertificationcatalog.onrender.com,localhost,127.0.0.1` |

Use these service commands:

- **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput`
- **Start Command:** `python manage.py migrate --noinput && gunicorn config.wsgi:application`

SQLite remains configured at `BASE_DIR / "db.sqlite3"` and works with Django management commands, but Render's default filesystem is ephemeral. Use a persistent disk (and point SQLite at its mount path) or PostgreSQL if database contents must survive deploys/restarts or the service needs multiple instances.

## Managing Questions

Questions can be managed in two ways:

- **Admin panel** — visit http://127.0.0.1:8000/admin/ (requires a superuser account)
- **Seed command** — `python manage.py seed_questions --cert <id> --exam <letter>` parses a certification's sample exam PDFs and loads/updates its questions

```bash
# Load (or refresh) a certification's single sample exam
python manage.py seed_questions --cert ct-ai --exam A

# Load CTFL, which ships 4 exam sets plus an Appendix embedded in Exam A's PDF
python manage.py seed_questions --cert ctfl --exam A --start 1 --end 40
python manage.py seed_questions --cert ctfl --exam E --start 41 --end 66 \
  --questions-pdf "resources/certifications/CTFL/sample_exams/ISTQB_CTFL_v4.0_Sample-Exam-A-Questions_v1.7.pdf" \
  --answers-pdf   "resources/certifications/CTFL/sample_exams/ISTQB_CTFL_v4.0_Sample-Exam-A-Answers_v1.7.pdf"
python manage.py seed_questions --cert ctfl --exam B
python manage.py seed_questions --cert ctfl --exam C
python manage.py seed_questions --cert ctfl --exam D
```

Key options:

| Flag | Description |
|---|---|
| `--cert <id>` | Certification id from the catalog (e.g. `ctfl`, `ct-ai`, `ctal-tm`). Defaults to `ctfl`. |
| `--exam <letter>` | Exam letter to tag the loaded questions with (`A`–`E`). Defaults to `A`. |
| `--clear` | Delete existing questions for that certification/exam before loading (use when re-parsing after a text-cleanup fix, to avoid duplicate rows). |
| `--questions-pdf` / `--answers-pdf` | Override the auto-resolved PDF paths. Required for CTFL's Appendix A, which lives inside the Exam A PDF. |
| `--start` / `--end` | 1-based inclusive slice of parsed questions to load (used to split CTFL's Exam A PDF into main exam + appendix). |

For any certification other than CTFL, the command resolves default PDF paths from `resources/certifications/<CODE>/sample_exams/<CODE>_Sample-Exam-Questions.pdf` (and `-Answers.pdf`) automatically — no need to pass `--questions-pdf`/`--answers-pdf`.

See [docs/SKILL_load_pdf_questions.md](docs/SKILL_load_pdf_questions.md) for full details on the PDF parsing format and how to adapt it for a new PDF layout.

## Project Structure

```
ISTQBCertificationCatalog/
├── config/                  # Django project settings and root URLs
│   ├── settings.py
│   └── urls.py
├── questions/               # Main application
│   ├── migrations/
│   ├── templates/
│   │   └── questions/
│   │       ├── catalog.html
│   │       ├── question_list.html
│   │       └── syllabus_missing.html
│   ├── static/
│   │   └── questions/
│   │       ├── css/
│   │       │   ├── base.css
│   │       │   ├── catalog.css
│   │       │   └── question_list.css
│   │       └── js/
│   │           └── question_list.js
│   ├── management/
│   │   └── commands/
│   │       └── seed_questions.py
│   ├── admin.py
│   ├── models.py            # Question model (certification, exam, text, answer, correct_option)
│   ├── urls.py
│   └── views.py             # catalog, syllabus, question_list views + CERTIFICATIONS catalog data
├── tests/                   # Automated tests (see Testing below)
│   ├── unit/                # Parsing, titles, chapter registry
│   ├── integration/         # Django test client and API checks
│   ├── e2e/                 # Playwright journeys + page objects
│   └── performance/         # Locust load profile with budgets
├── docs/                    # Developer guides (SKILL_*.md)
├── .github/
│   ├── workflows/ci.yml     # CI: unit/integration, e2e, scheduled perf
│   └── skills/, prompt/     # Git workflow guides
├── requirements.txt         # Production dependencies
├── requirements-dev.txt     # Test dependencies (pytest, Playwright, Locust)
├── pytest.ini
├── venv/                    # Virtual environment (not committed)
├── db.sqlite3               # Tracked seed database; local changes may contain private data
├── resources/
│   └── certifications/
│       ├── CTFL/
│       │   ├── syllabus/       # CTFL syllabus PDF
│       │   └── sample_exams/   # CTFL sample question and answer PDFs (Exams A-D)
│       └── <CODE>/             # One folder per other certification (e.g. CT-AI, CTAL-TM, ...)
│           ├── syllabus/       # Official syllabus PDF
│           └── sample_exams/   # Sample exam Questions/Answers PDFs (where publicly available)
└── manage.py
```

## Testing

```bash
pip install -r requirements-dev.txt
playwright install chromium          # once, for browser tests

pytest tests/unit tests/integration  # fast, no browser
pytest -m smoke                      # minimal post-deploy checks
pytest tests/e2e                     # Playwright (starts a local server)
pytest --headed --slowmo 500         # all tests; show browser actions with a 500 ms delay
pytest tests/e2e --headed --slowmo 500  # visible browser tests only
BASE_URL=https://<your-app>.onrender.com pytest tests/e2e -m smoke   # against Render
```

`--slowmo` is measured in milliseconds; adjust it to make browser actions faster or slower.
Only the end-to-end tests open a browser; unit and integration tests run without one.

### Test planning agents

Select **Test Planner** or **Test Automation Engineer** in the Copilot agent
picker. The planner creates a risk-based test plan and traceability matrix for
one feature under `docs/testing/<feature>/` by default. Review the plan before
asking the automation agent to implement missing coverage and update the matrix.
Select the workspace and start a new chat if the agents do not appear.

### Git skills

Use `branch-and-commit` to create a branch and commit without pushing, or
`commit-to-current-branch` to commit on the current branch. Use
`review-and-push` separately to review the commits and confirm the push.

### Playwright Inspector

```bash
PWDEBUG=1 pytest tests/e2e -s  # debug browser tests step by step
PWDEBUG=1 pytest tests/e2e/test_exam_flow.py::test_all_correct_answers_pass -s  # debug one test
```

The Inspector lets you step through tests while they run; Trace Viewer lets you
review a recorded test afterward.

### Playwright Trace Viewer

```bash
pytest tests/e2e --tracing on                    # record a trace for each browser test
playwright show-trace "test-results/<test-name>/trace.zip"
```

Replace `<test-name>` with the generated directory name. Use `--tracing retain-on-failure`
instead to keep traces only for failed tests. Pytest clears its output directory
(`test-results/` by default) at the start of a run, so save any traces you want to keep first.
Traces can contain page content and network data.

Unit tests do not require a database. Integration tests and the local E2E server
each use a separate temporary snapshot of `db.sqlite3`, leaving the local file
unchanged. These snapshots contain the local database contents; avoid using
production or sensitive data for tests. When `BASE_URL` is set, E2E tests target
that deployment instead. Performance (Locust, budgets: p95 < 500 ms, errors < 1%):

```bash
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 2
locust -f tests/performance/locustfile.py --headless -u 20 -r 5 -t 1m --host http://127.0.0.1:8000
```

Avoid load-testing the Render free tier. CI runs in `.github/workflows/ci.yml`.

## Certification Catalog

The catalog (`CERTIFICATIONS` in `questions/views.py`) lists all current (non-retiring) ISTQB® certifications:

- **Core Foundation**: CTFL
- **Core Advanced**: CTAL-AT, CTAL-TA, CTAL-TAE, CTAL-TM, CTAL-TTA
- **Specialist**: CT-AI, CT-QDO, CT-GenAI, CT-MAT, CT-MBT, CT-TAS, CT-ATLaS, CT-AcT, CT-PT, CT-SEC, CT-STE, CT-UT, CT-FT, CT-AuT, CT-GaMe, CT-GT
- **Expert Level**: CTEL-ITP-ATP, CTEL-ITP-ITPI, CTEL-TM-SM, CTEL-TM-OTM, CTEL-TM-MTT

Every certification has a downloadable syllabus PDF. Most also have an interactive sample exam; a few (CTAL-TA, CT-STE, CTEL-ITP-ATP, CTEL-ITP-ITPI, and the three CTEL-TM parts) currently only offer the syllabus, either because no public answer key is available or because the official sample exam is open-ended rather than multiple-choice.

## Notes

- The development server is for local use only. For production, use a WSGI/ASGI server (e.g. Gunicorn + Nginx).
- The default database is SQLite. Swap `DATABASES` in `config/settings.py` for PostgreSQL or another engine as needed.

## Trademark & Attribution

ISTQB® is a registered trademark of the International Software Testing Qualifications Board. The syllabi, sample exam questions, and related materials used in this project are official ISTQB® publications, used for educational and testing demonstration purposes.
