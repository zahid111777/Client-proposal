# AI Meeting to Proposal Generator

Upload recorded client meetings (audio/video), automatically transcribe them, extract project details, and generate professional project proposals powered by OpenAI.

## Architecture

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 16 (App Router) + Tailwind CSS |
| Backend API | Python FastAPI (async) |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Background Jobs | Celery (eager mode locally, Redis in prod) |
| File Storage | Local filesystem / AWS S3 |
| AI | OpenAI Whisper (transcription) + GPT-4o (proposals) |

## Project Structure

```
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── config.py        # Pydantic settings from .env
│   │   ├── main.py          # FastAPI app, CORS, lifespan
│   │   ├── database.py      # Async SQLAlchemy engine
│   │   ├── dependencies.py  # JWT auth dependency
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── routers/         # API route handlers
│   │   └── services/        # Business logic (AI, storage, PDF, security)
│   ├── worker/              # Celery tasks (transcription + proposal pipeline)
│   ├── .env                 # Environment config (not committed)
│   └── requirements.txt
├── frontend/                # Next.js frontend
│   ├── src/
│   │   ├── app/             # App Router pages (login, signup, dashboard, project detail)
│   │   ├── components/      # UI components (navbar, file-upload, project-list, proposal-view)
│   │   └── lib/             # API client, auth context
│   └── .env.local
└── docker-compose.yml       # Full-stack Docker setup (Postgres + Redis)
```

## Quick Start (Local Development)

### Prerequisites

- Python 3.11+
- Node.js 18+

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt

# Copy and edit .env — set your OPENAI_API_KEY
cp .env.example .env

# Start the API server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

### 3. Open the app

- **Frontend**: http://localhost:3000
- **API docs**: http://localhost:8000/docs

## Production (Docker)

```bash
# Set OPENAI_API_KEY in backend/.env, then:
docker compose up --build
```

Services: API (:8000), Postgres (:5432), Redis (:6379), Celery worker, Flower (:5555)

## API Endpoints

### Auth
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/signup` | Create account |
| POST | `/api/auth/login` | Get JWT tokens |
| POST | `/api/auth/refresh` | Refresh access token |
| GET | `/api/auth/me` | Current user profile |

### Uploads
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/uploads/` | Upload meeting recording (MP3/WAV/MP4) |

### Projects
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/projects/` | List user projects (paginated) |
| GET | `/api/projects/{id}` | Get project details |
| PATCH | `/api/projects/{id}` | Update project title |
| DELETE | `/api/projects/{id}` | Delete project + files |

### Transcriptions
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/transcriptions/{project_id}` | Get transcript |
| POST | `/api/transcriptions/{project_id}/retry` | Retry failed transcription |

### Proposals
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/proposals/{project_id}` | Get proposal (Markdown + JSON) |
| PATCH | `/api/proposals/{project_id}` | Edit proposal content |
| POST | `/api/proposals/{project_id}/regenerate` | Regenerate from transcript |
| GET | `/api/proposals/{project_id}/pdf` | Export as styled PDF |

## Processing Pipeline

1. User uploads audio/video file via the frontend
2. File stored on local disk (or S3 in production)
3. Celery task transcribes audio via OpenAI Whisper
4. Transcript sent to GPT-4o with consultant prompt
5. Structured proposal generated (Markdown + JSON)
6. User can view, edit, and export as PDF

## Frontend Pages

| Route | Description |
|-------|-------------|
| `/login` | Sign in |
| `/signup` | Create account |
| `/dashboard` | Upload files, view project list with status |
| `/projects/[id]` | View transcript, proposal (editable), export PDF |

## Environment Variables

See `backend/.env.example` for all options. Key ones:

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key |
| `DATABASE_URL` | No | Defaults to local SQLite |
| `STORAGE_BACKEND` | No | `local` (default) or `s3` |
| `CELERY_BROKER_URL` | No | `memory://` for local, Redis URL for prod |
