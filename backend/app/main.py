import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from .rag import RAGEngine

load_dotenv()

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")

app = FastAPI(title="StudyBuddy Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rag = RAGEngine(data_dir=DATA_DIR)

class ChatRequest(BaseModel):
    question: str
    mode: str | None = "tutor"   # "tutor" or "exam"

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/documents")
def list_documents():
    return rag.list_documents()

@app.get("/documents/{doc_id}/file")
def get_document_file(doc_id: str):
    path = rag.get_document_file(doc_id)
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Document not found")
    # FastAPI FileResponse import locally to avoid optional dependency issues
    from fastapi.responses import FileResponse
    return FileResponse(path)

@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or "upload"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in [".pdf", ".txt", ".md"]:
        raise HTTPException(status_code=400, detail="Only .pdf, .txt, .md supported")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    doc_id = rag.add_document(filename=filename, raw_bytes=content)
    return {"doc_id": doc_id}

@app.post("/chat")
def chat(req: ChatRequest):
    q = (req.question or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question is required")
    mode = (req.mode or "tutor").strip().lower()
    if mode not in ["tutor", "exam"]:
        mode = "tutor"
    return rag.answer(question=q, mode=mode)
