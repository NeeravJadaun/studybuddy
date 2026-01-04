import os
import json
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
import faiss
from openai import OpenAI

from .storage import Storage
from .utils import stable_id, clean_text
from .ingest import extract_pages_from_pdf, extract_pages_from_text_file, chunk_pages

class RAGEngine:
    """
    - Stores documents + chunks under DATA_DIR
    - Maintains ONE global FAISS index over all chunks
    - Returns grounded answers with citations
    """
    def __init__(self, data_dir: str):
        self.storage = Storage(data_dir)
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        self.chat_model = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
        self.embed_model = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")

        self.top_k = int(os.getenv("RAG_TOP_K", "6"))
        self.max_context = int(os.getenv("MAX_CONTEXT_CHUNKS", "8"))
        self.min_score = float(os.getenv("RAG_MIN_SCORE", "0.25"))
        self.structured_outputs = os.getenv("STRUCTURED_OUTPUTS", "true").lower() == "true"

        self.index_path = str(self.storage.index_dir / "index.faiss")
        self.index: Optional[faiss.Index] = None
        self.meta: List[Dict[str, Any]] = self.storage.load_meta()  # vector_id -> metadata
        self._load_index()

    def _load_index(self):
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
        else:
            self.index = None

    def _save_index(self):
        if self.index is None:
            return
        faiss.write_index(self.index, self.index_path)
        self.storage.save_meta(self.meta)

    def _embed_texts(self, texts: List[str]) -> np.ndarray:
        # OpenAI embeddings: returns list of vectors
        # Use batches for speed
        vectors: List[List[float]] = []
        batch_size = 96
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            resp = self.client.embeddings.create(model=self.embed_model, input=batch)
            vectors.extend([d.embedding for d in resp.data])
        arr = np.array(vectors, dtype="float32")
        # cosine similarity via inner product: normalize
        faiss.normalize_L2(arr)
        return arr

    def _ensure_index(self, dim: int):
        if self.index is None:
            self.index = faiss.IndexFlatIP(dim)

    def list_documents(self):
        return {"documents": self.storage.list_documents(), "chunks_indexed": len(self.meta)}

    def get_document_file(self, doc_id: str) -> Optional[str]:
        return self.storage.find_doc_file(doc_id)

    def add_document(self, filename: str, raw_bytes: bytes) -> str:
        base = clean_text(filename)
        doc_id = stable_id(base + str(len(raw_bytes)))
        path = self.storage.save_doc_file(doc_id, filename, raw_bytes)

        ext = os.path.splitext(filename)[1].lower()
        if ext == ".pdf":
            pages = extract_pages_from_pdf(str(path))
        else:
            pages = extract_pages_from_text_file(str(path))

        if not pages:
            raise ValueError("No text extracted. (Scanned PDFs need OCR; this MVP doesn’t do OCR.)")

        chunks = chunk_pages(pages)
        # Attach doc_id + filename
        for c in chunks:
            c["doc_id"] = doc_id
            c["filename"] = filename

        self.storage.save_chunks(doc_id, chunks)

        # Embed + add to FAISS
        texts = [c["text"] for c in chunks]
        emb = self._embed_texts(texts)
        self._ensure_index(emb.shape[1])

        start_id = len(self.meta)
        self.index.add(emb)

        for j, c in enumerate(chunks):
            self.meta.append({
                "vector_id": start_id + j,
                "doc_id": c["doc_id"],
                "filename": c["filename"],
                "chunk_id": c["chunk_id"],
                "page": c["page"],
                "text": c["text"],
            })

        self._save_index()
        return doc_id

    def _search(self, question: str) -> List[Dict[str, Any]]:
        if self.index is None or len(self.meta) == 0:
            return []
        q_emb = self._embed_texts([question])
        k = min(self.top_k, len(self.meta))
        scores, ids = self.index.search(q_emb, k)  # shape (1,k)
        out = []
        for score, vid in zip(scores[0].tolist(), ids[0].tolist()):
            if vid < 0:
                continue
            m = self.meta[vid]
            out.append({
                "score": float(score),
                **m
            })
        # sort high->low
        out.sort(key=lambda x: x["score"], reverse=True)
        return out

    def answer(self, question: str, mode: str = "tutor") -> Dict[str, Any]:
        hits = self._search(question)
        if not hits:
            return {
                "answer": "I don’t have any documents indexed yet. Upload notes first.",
                "citations": [],
                "debug": {"top_score": None, "hits": 0}
            }

        top_score = hits[0]["score"]
        if top_score < self.min_score:
            return {
                "answer": "I can’t answer that from your uploaded notes (not enough matching evidence). Try rephrasing or upload the relevant material.",
                "citations": [],
                "debug": {"top_score": top_score, "hits": len(hits)}
            }

        # Limit context
        ctx = hits[: self.max_context]
        allowed_ids = {f'{h["doc_id"]}:{h["chunk_id"]}' for h in ctx}

        # Build context block
        context_lines = []
        for h in ctx:
            sid = f'{h["doc_id"]}:{h["chunk_id"]}'
            context_lines.append(
                f"[SOURCE {sid}] (page {h['page']}, file: {h['filename']})\n{h['text']}\n"
            )
        context = "\n".join(context_lines)

        style = "Explain clearly with an example." if mode == "tutor" else "Be concise and exam-focused."
        system = (
            "You are a study assistant. Use ONLY the provided sources. "
            "If the sources are insufficient, say you cannot answer from the notes. "
            "Every factual claim must be supported by at least one citation."
        )

        schema = {
            "name": "StudyBuddyAnswer",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "answer": {"type": "string"},
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "source_id": {"type": "string", "description": "Must be one of the provided SOURCE ids"},
                                "page": {"type": "integer"},
                                "excerpt": {"type": "string", "description": "Short excerpt (<= 240 chars) from the cited source"}
                            },
                            "required": ["source_id", "page", "excerpt"],
                            "additionalProperties": False
                        }
                    }
                },
                "required": ["answer", "citations"],
                "additionalProperties": False
            }
        }

        user_prompt = f"""
Question: {question}

Instructions:
- {style}
- Answer ONLY from the sources below.
- Return JSON that matches the schema.
- citations[].source_id MUST be one of the provided SOURCE ids.
- citations[].excerpt should be a short snippet copied from the source (no more than ~240 characters).

SOURCES:
{context}
""".strip()

        # Try Structured Outputs via Responses API; fallback to JSON-mode parsing if needed
        result = None
        if self.structured_outputs:
            try:
                resp = self.client.responses.create(
                    model=self.chat_model,
                    instructions=system,
                    input=user_prompt,
                    text={"format": {"type": "json_schema", "json_schema": schema}},
                    temperature=0.2,
                )
                # SDK helper: resp.output_text is the text-only output; but structured output may be in output[...]
                # The OpenAI SDK returns json as plain text for structured outputs.
                raw = getattr(resp, "output_text", None) or ""
                if not raw:
                    # fallback: try to pull from output
                    raw = json.dumps(resp.output[0].content[0].text) if resp.output else ""
                result = json.loads(raw)
            except Exception:
                result = None

        if result is None:
            # Fallback: JSON mode-ish prompt, then parse
            fallback_prompt = user_prompt + "\n\nReturn ONLY valid JSON. No extra text."
            resp = self.client.responses.create(
                model=self.chat_model,
                instructions=system + " Output MUST be valid JSON.",
                input=fallback_prompt,
                temperature=0.2,
            )
            raw = getattr(resp, "output_text", "")
            # attempt to extract first JSON object
            result = self._extract_json_object(raw)

        # Validate citations
        citations = result.get("citations", []) if isinstance(result, dict) else []
        citations = [c for c in citations if isinstance(c, dict)]
        for c in citations:
            sid = c.get("source_id")
            if sid not in allowed_ids:
                c["invalid"] = True

        if any(c.get("invalid") for c in citations) or len(citations) == 0:
            # Regenerate once with a strict reminder
            repair_prompt = user_prompt + f"\n\nERROR: You cited invalid or missing source_ids. Allowed source_ids: {sorted(list(allowed_ids))}\nRegenerate JSON correctly."
            resp = self.client.responses.create(
                model=self.chat_model,
                instructions=system + " Output MUST be valid JSON and MUST only cite allowed sources.",
                input=repair_prompt,
                temperature=0.1,
            )
            raw = getattr(resp, "output_text", "")
            result = self._extract_json_object(raw)
            citations = result.get("citations", []) if isinstance(result, dict) else []
            citations = [c for c in citations if isinstance(c, dict)]
            # final filter
            citations = [c for c in citations if c.get("source_id") in allowed_ids]

        # Attach convenient citation metadata (filename)
        sid_to_meta = {f'{h["doc_id"]}:{h["chunk_id"]}': h for h in ctx}
        enriched = []
        for c in citations:
            sid = c["source_id"]
            h = sid_to_meta.get(sid)
            enriched.append({
                "source_id": sid,
                "page": int(c.get("page", h["page"] if h else 0) or 0),
                "excerpt": (c.get("excerpt") or "")[:300],
                "doc_id": h["doc_id"] if h else sid.split(":")[0],
                "filename": h["filename"] if h else "",
                "chunk_id": h["chunk_id"] if h else sid.split(":")[1],
                "score": float(h["score"]) if h else None
            })

        return {
            "answer": result.get("answer", "").strip() if isinstance(result, dict) else "",
            "citations": enriched,
            "debug": {"top_score": top_score, "hits": len(hits)}
        }

    def _extract_json_object(self, s: str) -> Dict[str, Any]:
        s = (s or "").strip()
        # Find the first {...} block
        start = s.find("{")
        end = s.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return {"answer": s, "citations": []}
        candidate = s[start:end+1]
        try:
            return json.loads(candidate)
        except Exception:
            # last-ditch: remove trailing content after last brace
            try:
                candidate = candidate[:candidate.rfind("}")+1]
                return json.loads(candidate)
            except Exception:
                return {"answer": s, "citations": []}
