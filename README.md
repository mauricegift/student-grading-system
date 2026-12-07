# University Student Grading System

A complete Python/FastAPI backend for registering university students, storing courses/units and academic-year/semester marks, calculating grades, searching students, and generating downloadable PDF transcripts/report cards.

## Features

- Student registration with full name, registration number, and national/physical school ID number.
- Course/unit catalog and student enrolments.
- Academic-year and semester-aware marks: the four-year programme has Year 1–Year 4, with Semester 1 and Semester 2 in each year.
- Mark validation from 0 to 100.
- Automatic course/unit grade and overall average calculation.
- Search by student name, registration number, or identification number.
- PDF academic-year/semester transcript/report-card generation.
- Transactional CSV bulk upload of results for one student or an entire class for a selected academic year and semester.
- PostgreSQL database with SQLAlchemy models and Alembic migrations.
- OpenAPI documentation at `/docs` and `/redoc`.
- Unit/API tests using an isolated SQLite test database.
- Docker Compose for PostgreSQL and API deployment.

## Grading scale

| Mark | Grade |
|---|---|
| 80–100 | A |
| 70–79.99 | B |
| 60–69.99 | C |
| 50–59.99 | D |
| 0–49.99 | F |

## Installation and environment setup

This section gives complete setup paths. Choose either **Docker Compose with PostgreSQL in a container** or **Python with PostgreSQL installed directly on the machine**. Do not use both database paths at the same time unless you intentionally point them at different databases.

### Option A: Install Python directly on Ubuntu/Debian

The API requires Python 3.12 or newer. On Ubuntu 22.04/24.04, install the common build tools and Python packages:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip python3-dev build-essential git curl jq
python3 --version
pip3 --version
```

Clone or enter the project and create an isolated virtual environment:

```bash
git clone YOUR_REPOSITORY_URL student_grading_system
cd student_grading_system
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel
pip install -r requirements.txt
```

If you downloaded the ZIP instead of using Git:

```bash
unzip student_grading_system.zip -d student_grading_system
cd student_grading_system
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip wheel
pip install -r requirements.txt
```

Every new terminal session must activate the environment before running Python commands:

```bash
cd student_grading_system
source .venv/bin/activate
```

### Option B: Install PostgreSQL directly on the server

Use this option when PostgreSQL is not already installed and you do not want PostgreSQL managed by Docker. On Ubuntu/Debian:

```bash
sudo apt update
sudo apt install -y postgresql postgresql-contrib libpq-dev
sudo systemctl enable --now postgresql
sudo systemctl status postgresql
psql --version
```

Create the application database user and database. Replace the example password with a strong password and keep it private:

```bash
sudo -u postgres psql
```

Run the following inside the PostgreSQL prompt:

```sql
CREATE USER grading_user WITH PASSWORD 'CHANGE_THIS_STRONG_PASSWORD';
CREATE DATABASE student_grading OWNER grading_user;
GRANT ALL PRIVILEGES ON DATABASE student_grading TO grading_user;
\q
```

Test the credentials:

```bash
psql "postgresql://grading_user:CHANGE_THIS_STRONG_PASSWORD@localhost:5432/student_grading" -c "SELECT version();"
```

If PostgreSQL is on another server, replace `localhost` with its private hostname or IP. Avoid opening port 5432 to the whole internet; allow only the API server’s private IP in the PostgreSQL firewall and `pg_hba.conf`.

### Environment variables

Copy the example file and edit it. The application reads variables case-insensitively from `.env`:

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Use this configuration when PostgreSQL is installed directly on the same machine:

```env
APP_NAME=University Student Grading System
ENVIRONMENT=development
DEBUG=true
DATABASE_URL=postgresql+psycopg://grading_user:CHANGE_THIS_STRONG_PASSWORD@localhost:5432/student_grading
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

Variable meanings:

| Variable | Purpose | Example |
|---|---|---|
| `APP_NAME` | Application title shown in OpenAPI docs. | `University Student Grading System` |
| `ENVIRONMENT` | Runtime mode. Use `development`, `test`, `docker`, or `production`. | `production` |
| `DEBUG` | Enables FastAPI debug behavior. Keep `false` in production. | `false` |
| `DATABASE_URL` | SQLAlchemy/psycopg PostgreSQL connection string. | `postgresql+psycopg://user:password@host:5432/db` |
| `CORS_ORIGINS` | Comma-separated frontend origins allowed to call the API. | `https://grading.example.com` |

Never commit `.env`, database passwords, or production secrets to Git. The repository’s `.gitignore` excludes `.env`.

### Run database migrations and start locally

After PostgreSQL is running and `.env` is configured:

```bash
source .venv/bin/activate
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Check the API from a second terminal:

```bash
curl http://127.0.0.1:8000/health
```

Open the interactive API documentation at http://127.0.0.1:8000/docs or the alternative documentation at http://127.0.0.1:8000/redoc.

### Option C: Install Docker Engine and Docker Compose

Use this option for the recommended reproducible setup. On Ubuntu, install Docker from the official repository:

```bash
sudo apt update
sudo apt install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
newgrp docker
docker --version
docker compose version
```

If your distribution already packages Docker, verify that the Compose v2 command works:

```bash
docker compose version
```

Do not install the old standalone `docker-compose` command unless your server specifically requires it; this project uses the current `docker compose` plugin command.

### Run the complete Docker Compose stack

The included `docker-compose.yml` starts PostgreSQL as the `db` service and the FastAPI application as the `api` service. The API container uses the internal hostname `db`, not `localhost`.

```bash
cp .env.example .env
# For the Compose stack, DATABASE_URL inside the api service is configured in docker-compose.yml.
# Change the PostgreSQL password in docker-compose.yml before production use.
docker compose config
docker compose build
docker compose up -d db
docker compose ps
# Wait until db is healthy, then apply the schema migrations.
docker compose run --rm api alembic upgrade head
docker compose up -d api
docker compose ps
docker compose logs --tail=100 api
```

Verify the containerized API:

```bash
curl http://127.0.0.1:8000/health
BASE_URL=http://127.0.0.1:8000 ./scripts/test_api.sh
```

Add seed courses inside the running API image if required:

```bash
docker compose run --rm api python -m scripts.seed
```

Useful Compose commands:

```bash
docker compose logs -f api
docker compose logs -f db
docker compose restart api
docker compose stop
docker compose down
# Deletes the PostgreSQL volume and all local database data:
docker compose down -v
```

### Docker Compose environment variables

For a Compose deployment, the API connects to PostgreSQL using the service name `db`:

```env
DATABASE_URL=postgresql+psycopg://grading_user:CHANGE_THIS_STRONG_PASSWORD@db:5432/student_grading
ENVIRONMENT=docker
DEBUG=false
CORS_ORIGINS=https://grading.example.com
```

The `db` service’s `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` must match the username, password, and database in `DATABASE_URL`. If you change the password after the volume has already been initialized, recreate the database volume or change the PostgreSQL password from inside PostgreSQL; changing only the Compose environment variable does not change an existing database user.

## Deployment / hosting

For the full VPS procedure—including SSH hardening, UFW, Docker installation, HTTPS with Caddy, DNS, backups, updates, migrations, monitoring, and troubleshooting—read [`DEPLOYMENT.md`](DEPLOYMENT.md). The project is container-ready for any host that supports Docker and Docker Compose.

For production, use a managed or privately networked PostgreSQL database, HTTPS at the reverse proxy/platform edge, restricted CORS origins, database backups, and a secrets manager. The current project is an academic backend starter and does not yet include authentication or role-based access control; add those before exposing student records publicly.

## API routes

### Health

- `GET /health` — health check.

### Students

- `POST /api/v1/students` — register a student.
- `GET /api/v1/students?search=...` — list/search by name, registration number, or identification number.
- `GET /api/v1/students/{student_id}` — retrieve student details.
- `PATCH /api/v1/students/{student_id}` — update student details.
- `DELETE /api/v1/students/{student_id}` — delete a student and their enrolments.

### Courses/units

- `POST /api/v1/courses` — create a course/unit.
- `GET /api/v1/courses` — list active course/units.
- `GET /api/v1/courses?active_only=false` — list active and inactive course/units.

### Semester grades and results

- `POST /api/v1/students/{student_id}/enrolments` — add a course/unit mark. The JSON body accepts `course_unit_id`, `academic_year` (1–4, default `1`), `semester` (normally `Semester 1` or `Semester 2`, default `Semester 1`), and `mark`.
- `GET /api/v1/students/{student_id}/results` — return all results and the overall summary.
- `GET /api/v1/students/{student_id}/results?academic_year=1&semester=Semester%201` — return only that academic year and semester’s results and summary.
- `PATCH /api/v1/enrolments/{enrolment_id}` — update a mark.
- `DELETE /api/v1/enrolments/{enrolment_id}` — remove a result.
- `POST /api/v1/students/{student_id}/results/bulk-upload?academic_year=1&semester=Semester%202` — upload multiple results for one selected student from a CSV file. The student is identified by the URL, so this legacy format requires `course_code,mark` and does not require a registration number.
- `POST /api/v1/results/bulk-upload?academic_year=1&semester=Semester%202` — upload results for multiple students from one CSV file. Every row must include `registration_number,course_code,mark`; the registration number maps the mark to the correct student.

### Class-wide CSV format

For class-wide uploads, use this format:

```csv
registration_number,course_code,course_name,mark
REG/2026/001,CSC101,Introduction to Programming,85
REG/2026/002,CSC101,Introduction to Programming,74
```

`registration_number`, `course_code`, and `mark` are required. `course_name` is optional and is informational; the active course/unit is looked up using `course_code`. The upload is transactional: if any registration number, course code, mark, duplicate row, or existing result is invalid, no rows are inserted. Student registration numbers must already exist in the system.

### PDF transcript/report card

- `GET /api/v1/students/{student_id}/transcript.pdf?academic_year=1&semester=Semester%201` — download a black-and-white PDF transcript for Year 1, Semester 1.
- `GET /api/v1/students/{student_id}/report-card.pdf?academic_year=1&semester=Semester%201` — equivalent report-card alias.

The PDF includes the student name, registration number, identification number, requested academic year and semester, course/unit code and name, mark, letter grade, total marks, average mark, and overall grade. If the student has no results for the requested academic year and semester, the endpoint returns `404` instead of generating an empty report.

Example:

```bash
curl -L "http://localhost:8000/api/v1/students/1/transcript.pdf?academic_year=1&semester=Semester%201" -o transcript.pdf
```

## Tests

```bash
pytest -q
pytest --cov=app --cov-report=term-missing
```

The tests verify grade boundaries, student registration, search, course/unit enrolment, academic-year and semester filtering, mark validation, duplicate protection, PDF file generation, PDF content headers, report-card alias behavior, missing academic-year/semester handling, single-student CSV upload, class-wide registration-number CSV upload, CSV validation, student mapping, and atomic rollback behavior. Tests use an isolated in-memory SQLite database and do not modify PostgreSQL data.


## API testing tools

The repository includes ready-to-run API testing files:

- `scripts/test_api.sh` — Bash/curl smoke test covering health, student CRUD, course CRUD, enrolment CRUD, result filtering, single-student CSV upload, class-wide registration-number CSV upload, transcript PDF, and report-card PDF. Requires `curl` and `jq`.
- `postman/Student_Grading_System.postman_collection.json` — Postman v2.1 collection covering the same endpoints. Import it into Postman, set `base_url`, `student_id`, `course_id`, `enrolment_id`, and `csv_file_path`, then run the requests in order. It includes both the legacy single-student upload and the class-wide registration-number upload.
- `sample_results.csv` — sample class-wide CSV file. Each row includes `registration_number` so marks are assigned to the correct student.
- `DEPLOYMENT.md` — detailed Ubuntu VPS deployment guide using Docker, Docker Compose, Caddy HTTPS, backups, updates, and troubleshooting.

Run the curl test against a local or remote server:

```bash
BASE_URL=http://localhost:8000 ./scripts/test_api.sh
# Or: BASE_URL=https://grading.example.com ./scripts/test_api.sh
```

## Project structure

```text
app/
  api/routes/        FastAPI route modules
  core/              Settings and environment configuration
  db/                SQLAlchemy engine/session/base
  helpers/           Grade calculation and application exceptions
  models/            Student, course/unit, and academic-year and semester enrolment models
  schemas/           Pydantic request/response validation
  services/          Business logic and PDF transcript generation
  utils/             Normalization helpers
alembic/             Database migrations
scripts/             Seed data command
 tests/              Automated API and grading tests
Dockerfile           API container image
 docker-compose.yml  PostgreSQL + API local deployment
requirements.txt     Pinned Python dependencies, including ReportLab and python-multipart
```
