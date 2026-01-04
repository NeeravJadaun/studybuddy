# StudyBuddy (Evidence-based RAG Tutor)

Upload your own notes (PDF / txt / md) and ask questions. The app answers **only using your uploaded documents** and returns citations (doc + page + excerpt). If it can’t find enough evidence, it refuses.

## Features
- PDF/text ingestion with chunking + metadata
- Vector search (FAISS) + similarity threshold
- Grounded answers with citations
- Deployable (Docker) + one-command local dev

---

## Quickstart (Local)

### 1) Prereqs
- Docker + Docker Compose
- An OpenAI API key (set as `OPENAI_API_KEY` in backend)

### 2) Run
```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local

# Put your OpenAI key into backend/.env
# Optionally set models there too

docker compose up --build
```

- Frontend: http://localhost:3000
- Backend:  http://localhost:8000 (health: `/health`)

---

## Environment variables

### Backend (`backend/.env`)
- `OPENAI_API_KEY` (required)
- `OPENAI_CHAT_MODEL` (default: `gpt-4o-mini`)
- `OPENAI_EMBED_MODEL` (default: `text-embedding-3-small`)
- `DATA_DIR` (default: `/app/data`)
- `FRONTEND_ORIGIN` (default: `http://localhost:3000`)
- `RAG_TOP_K` (default: `6`)
- `RAG_MIN_SCORE` (default: `0.25`)  # cosine similarity threshold for “I don’t know”
- `MAX_CONTEXT_CHUNKS` (default: `8`)
- `STRUCTURED_OUTPUTS` (default: `true`)  # auto-fallback if model doesn’t support it

### Frontend (`frontend/.env.local`)
- `NEXT_PUBLIC_API_BASE` (default: `http://localhost:8000`)

---

## Deploy (Docker)

### Option A: Any platform that accepts a Docker container (recommended)
Deploy **backend** using `backend/Dockerfile` and **frontend** using `frontend/Dockerfile`, or deploy both with your own infra.

**Important:** uploaded docs + FAISS index live under `DATA_DIR` (default `/app/data`). If your host is stateless, you’ll lose uploads on redeploy. Use a persistent disk/volume for `/app/data` if you want uploads to stick.

### Option B: Split deployment (common)
- Backend: Render/Railway/Fly.io (Docker)
- Frontend: Vercel (Next.js)
Set `NEXT_PUBLIC_API_BASE` on the frontend to your backend URL, and set `FRONTEND_ORIGIN` on the backend to your Vercel domain.

---

## API (Backend)
- `POST /documents/upload` (multipart form-data: `file`)
- `GET  /documents`
- `GET  /documents/{doc_id}/file`
- `POST /chat` JSON: `{ "question": "...", "mode": "tutor" | "exam" }`

---

## Notes
This is an MVP built to be easy to understand + extend:
- Add user auth
- Add per-user document stores
- Add S3 for doc storage
- Add evaluation set + citation correctness scoring
