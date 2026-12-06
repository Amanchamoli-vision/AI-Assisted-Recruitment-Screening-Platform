# SRHU AI Recruitment and Screening Platform

The SRHU AI Recruitment and Screening Platform automates candidate resume ingestion, role detection, resume screening, recruiter decisions, analytics, and reporting.

## Features

- Email-based resume ingestion through IMAP
- PDF resume parsing
- Role detection for configured recruitment roles
- AI-assisted and deterministic candidate screening
- Candidate selection, rejection, and recruiter override
- FastAPI REST API with Swagger documentation
- Streamlit recruitment dashboard
- SQLite persistence and legacy data migration
- CSV export and recruitment analytics
- Docker and Docker Compose support

## Technology Stack

- Python 3.11–3.13
- FastAPI and Uvicorn
- Streamlit
- SQLAlchemy
- Pydantic
- SQLite
- Ollama
- pdfplumber
- pytest

## Project Structure

```text
AI-Assisted-Recruitment-Screening-Platform/
├── app/
│   ├── api/v1/endpoints/       # Authentication, candidates, analytics, roles, exports
│   ├── background/             # Email ingestion worker
│   ├── core/                   # Database, security, and logging
│   ├── models/                 # SQLAlchemy models
│   ├── repositories/           # Database access
│   ├── schemas/                # API request and response models
│   └── services/               # Screening, migration, email, and analytics logic
├── recruitment_data/           # Resume and candidate data storage
├── tests/                      # API, database, screening, and security tests
├── dashboard.py                # Streamlit dashboard
├── main.py                     # Email ingestion entry point
├── server.py                   # FastAPI application entry point
├── run_all.py                  # Starts API, dashboard, and ingestion together
├── run.bat                     # Windows launcher
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Prerequisites

- Python 3.11 or newer
- A virtual environment
- Optional: Gmail account credentials for automatic email ingestion
- Optional: Ollama running locally with the configured model

The default Ollama model is `phi3`, and the default host is `http://localhost:11434`. Candidate screening still has a deterministic fallback when Ollama is unavailable.

## Windows Setup

Open PowerShell in the project directory:

```powershell
cd C:\Users\caird\Desktop\HR-SRHU\AI-Assisted-Recruitment-Screening-Platform

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create an Ollama model if it is not already installed:

```powershell
ollama pull phi3
```

## Environment Configuration

Configuration is read from environment variables. Create a `.env` file or set variables in PowerShell before starting the application.

```dotenv
ENVIRONMENT=development
DEBUG=false
API_HOST=0.0.0.0
API_PORT=8000
DATABASE_URL=sqlite:///recruitment.db
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=phi3
SELECTION_SCORE_THRESHOLD=60

EMAIL=your-email@example.com
PASSWORD=your-email-app-password
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
POLL_INTERVAL_SECONDS=3

ADMIN_USERNAME=admin
ADMIN_PASSWORD=change-this-password
SECRET_KEY=change-this-secret-key
```

Use a Gmail App Password rather than the account password for email ingestion. Change `ADMIN_PASSWORD` and `SECRET_KEY` before deployment.

## Running the Platform

### Windows one-click launcher

Double-click `run.bat`, or run:

```powershell
.\run.bat
```

The launcher starts:

- FastAPI on `http://localhost:8000`
- Streamlit on `http://localhost:8501`
- The background email ingestion worker

### Run the unified launcher from Python

```powershell
.\.venv\Scripts\python.exe run_all.py
```

### Run individual services

FastAPI:

```powershell
.\.venv\Scripts\python.exe -m uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

Streamlit dashboard:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

Email ingestion worker:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Application URLs

- Dashboard: `http://localhost:8501`
- Swagger documentation: `http://localhost:8000/docs`
- ReDoc documentation: `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/api/v1/system/health`
- API root: `http://localhost:8000/`

## REST API Overview

All versioned endpoints use the `/api/v1` prefix.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/v1/auth/login` | Authenticate and receive an access token |
| `GET` | `/api/v1/candidates` | List and filter candidates |
| `GET` | `/api/v1/candidates/{candidate_id}` | Get a candidate |
| `POST` | `/api/v1/candidates/upload` | Upload and screen a resume |
| `PATCH` | `/api/v1/candidates/{candidate_id}/status` | Update recruiter decision |
| `GET` | `/api/v1/candidates/{candidate_id}/resume` | Download a resume |
| `GET` | `/api/v1/analytics/kpis` | Retrieve recruitment KPIs |
| `GET` | `/api/v1/roles` | List roles and screening criteria |
| `GET` | `/api/v1/export/csv` | Export candidates as CSV |
| `GET` | `/api/v1/system/health` | Check API, database, AI, and storage status |

## Docker

Build and start the platform:

```powershell
docker-compose up --build -d
```

Stop it:

```powershell
docker-compose down
```

Docker Compose exposes the API and dashboard and mounts `recruitment_data/` and `recruitment.db` as persistent volumes. The Ollama host is configured as `http://host.docker.internal:11434`.

## Testing

Run the test suite from the project directory:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The tests cover API endpoints, database behavior, screening logic, and security helpers.

## Data and Storage

- `recruitment.db` stores candidate records and application data in SQLite.
- `recruitment_data/` contains preserved candidate folders and resume files.
- Startup migration synchronizes legacy file-based records into SQLite.
- Candidate resume downloads are resolved within the configured storage directory.

## Security Notes

- Replace the default secret key and administrator credentials.
- Restrict CORS origins in production.
- Store email and SMTP credentials in environment variables or a secrets manager.
- Add TLS and an external reverse proxy before exposing the platform publicly.
- Back up `recruitment.db` and `recruitment_data/` together.
