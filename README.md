# TaskMaster 🎯
A full-stack Task Management System built with Flask, PostgreSQL, WebSockets, and Pandas/NumPy analytics.

## Tech Stack
| Layer | Technology |
|---|---|
| Backend | Python 3.12 + Flask 3 |
| Database | PostgreSQL 16 + SQLAlchemy |
| Real-time | Flask-SocketIO (WebSockets) |
| Analytics | Pandas + NumPy |
| Auth | Flask-Bcrypt (bcrypt hashing) |
| Frontend | HTML5 + CSS3 + Vanilla JS |

---

## Project Structure
```
taskmaster/
├── app.py                  # Main Flask app — routes, auth, REST API, WebSocket events
├── init_db.py              # One-time DB initialisation script
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── models/
│   ├── __init__.py
│   └── database.py         # SQLAlchemy models: User, Task
└── templates/
    ├── auth.html           # Login / Register page
    └── dashboard.html      # Main dashboard (tasks + analytics)
```

---

## Quick Start

### Option A — Docker Compose (recommended)
```bash
docker compose up --build
```
Open http://localhost:5000

### Option B — Local setup
**1. Start PostgreSQL** (must be running on localhost:5432)
```bash
# macOS
brew services start postgresql
# Ubuntu
sudo service postgresql start
```

**2. Create the database**
```bash
psql -U postgres -c "CREATE DATABASE taskmaster;"
```

**3. Install Python dependencies**
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**4. Configure Environment Variables**
### Windows PowerShell
```powershell
$env:DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/taskmaster"
$env:SECRET_KEY="your-secret-key"
```
### Linux/macOS
```bash
export DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/taskmaster"
export SECRET_KEY="your-secret-key"
```

**5. Initialise tables & run**
```bash
python init_db.py
python app.py
```
Open http://localhost:5000

---

## REST API Reference

All task endpoints require an active session (login first).

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/login` | Authenticate user |
| POST | `/register` | Create account |
| GET | `/logout` | End session |
| GET | `/api/tasks` | List all tasks |
| POST | `/api/tasks` | Create a task |
| PUT | `/api/tasks/<id>` | Update a task |
| DELETE | `/api/tasks/<id>` | Delete a task |
| GET | `/api/analytics` | Get Pandas/NumPy analytics |

### Task object
```json
{
  "id": 1,
  "title": "Set up CI pipeline",
  "description": "Configure GitHub Actions",
  "priority": "high",
  "status": "in_progress",
  "created_at": "2024-11-15T10:30:00"
}
```

### Analytics response
```json
{
  "total": 12,
  "completed": 5,
  "pending": 4,
  "in_progress": 3,
  "completion_pct": 41.7,
  "by_priority": {"high": 3, "medium": 6, "low": 3},
  "by_status": {"pending": 4, "in_progress": 3, "completed": 5}
}
```

---

## Database Schema
The project database structure is provided in `schema.sql`.

### users
| Column | Type | Notes |
|--------|------|-------|
| id | SERIAL PK | |
| username | VARCHAR(80) | UNIQUE |
| email | VARCHAR(120) | UNIQUE |
| password_hash | VARCHAR(255) | bcrypt |
| created_at | TIMESTAMP | UTC |

### tasks
| Column | Type | Notes |
|--------|------|-------|
| id | SERIAL PK | |
| title | VARCHAR(200) | |
| description | TEXT | |
| priority | VARCHAR(20) | low/medium/high |
| status | VARCHAR(20) | pending/in_progress/completed |
| created_at | TIMESTAMP | UTC |
| user_id | INT FK | → users.id |

---

## WebSocket Events

| Event | Direction | Payload |
|-------|-----------|---------|
| `join` | Client → Server | (none) — subscribes to user room |
| `connected` | Server → Client | `{message}` |
| `task_added` | Server → Client | Full task object |
| `task_updated` | Server → Client | Full task object |
| `task_deleted` | Server → Client | `{id}` |

Every CRUD operation broadcasts the change to all connected sessions belonging to the same user — open two browser tabs to see live sync in action.

---

## Features
- ✅ Secure auth with bcrypt password hashing
- ✅ Full CRUD REST API for tasks
- ✅ PostgreSQL with SQLAlchemy ORM
- ✅ Pandas + NumPy analytics (completion %, counts by status/priority)
- ✅ WebSocket live sync (Flask-SocketIO)
- ✅ Responsive dark-theme UI — sidebar, analytics cards, task list
- ✅ Priority filtering and status view navigation
- ✅ Toast notifications for real-time feedback
- ✅ Docker-ready for easy deployment

---

---

## UI Preview

### Login Page

![Login Page](screenshots/login.png)

### Dashboard

![Dashboard](screenshots/dashboard.png)