# Way of Kings RAG Companion

Full-stack Retrieval-Augmented Generation (RAG) app over *The Way of Kings*. The backend indexes the novel, runs Groq-hosted LLM responses, and stores chat history for authenticated users. The frontend is a Next.js app with a chat UI and optional auth.

## Features
- RAG answers grounded in indexed chapters
- FastAPI backend with session storage and summaries
- Optional auth with JWT access/refresh tokens
- Next.js 15 frontend with suggested prompts

## Project layout
- `project/backend/` FastAPI API, ingestion, database models
- `project/frontend/` Next.js UI
- `project/backend/data/` text source + FAISS index

## Prerequisites
- Python 3.10+
- Node.js 18+
- A PostgreSQL database
- Groq API key

## Backend setup
```bash
cd project/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `project/backend/.env`:
```
DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/wayofkings
JWT_SECRET=change-me
GROQ_API_KEY=your-groq-key
FRONTEND_ORIGIN=http://localhost:3000
```

Optional tuning:
```
FRONTEND_ORIGINS=http://localhost:3000
ACCESS_TOKEN_MINUTES=15
REFRESH_TOKEN_DAYS=30
PASSWORD_MIN_LENGTH=8
HISTORY_MESSAGE_LIMIT=6
SESSION_TITLE_MAX=80
LOGIN_RATE_LIMIT_PER_MINUTE=10
LOGIN_RATE_LIMIT_WINDOW_SECONDS=60
```

Index the book (expects `project/backend/data/way_of_kings.txt`):
```bash
python -m src.ingest
```

Run the API:
```bash
uvicorn main:app --reload
```

Health check: `http://localhost:8000/health`

## Frontend setup
```bash
cd project/frontend
npm install
```

Create `project/frontend/.env.local`:
```
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```

Run the web app:
```bash
npm run dev
```

Open `http://localhost:3000`.

## Auth flow (optional)
- `POST /auth/signup` create account
- `POST /auth/login` get tokens
- `POST /auth/refresh` rotate refresh token
- `GET /auth/me` verify session

Unauthenticated users can still query but history is not saved.

## Notes
- The FAISS index is stored in `project/backend/data/way_of_kings_indexed/`.
- If you move the text file or index directory, update paths in `project/backend/src/config.py`.

## License
This repo does not include a license. The book text and EPUB are not redistributed here; supply your own local copy for indexing.
