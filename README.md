# RoomSetu

A full-stack room rental platform that connects tenants, owners, and agents. Find rooms, find roommates, and chat — all in one place.

## Tech Stack

**Frontend** — React 19, Vite, Tailwind CSS, React Router, Firebase Auth  
**Backend** — Django 4.2, Django REST Framework, JWT Auth, Firebase Admin SDK  
**Database** — SQLite (dev)

## Project Structure

```
room rent/
├── backend/        # Django REST API
├── roomsetu/       # React + Vite frontend
└── docs/           # Documentation
```

## Prerequisites

- Python 3.8+
- Node.js 18+
- Firebase project with a service account key

## Setup

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
cp .env.example .env         # fill in your values
python manage.py migrate
python manage.py runserver
```

Add your Firebase service account JSON as `backend/firebase-service-account.json`  
(see `backend/firebase-service-account.json.template` for the expected shape).

### Frontend

```bash
cd roomsetu
npm install
cp .env.example .env         # fill in your Firebase config
npm run dev
```

The frontend runs on `http://localhost:5173` and the backend on `http://localhost:8000`.

### Run Both Together

```bash
cd roomsetu
npm run dev   # starts Vite + Django concurrently
```

## Environment Variables

**`backend/.env`**

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` for development |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts |
| `FIREBASE_SERVICE_ACCOUNT_FILE` | Path to Firebase service account JSON |

**`roomsetu/.env`** — Firebase client config (`VITE_FIREBASE_*` keys).

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login/` | Login |
| POST | `/api/auth/logout/` | Logout |
| GET/POST | `/api/properties/` | List / create properties |
| GET/PUT/DELETE | `/api/properties/<id>/` | Property detail |
| GET/POST | `/api/roommates/` | List / create roommate profiles |
| GET/POST | `/api/chats/` | List / create chats |
| POST | `/api/chats/<id>/messages/` | Send a message |

## User Roles

- **Tenant** — browse rooms and roommates, chat with owners
- **Owner** — list and manage properties
- **Agent** — manage leads and deals

## License

MIT
