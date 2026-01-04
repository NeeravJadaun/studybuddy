import os
import json
from typing import Dict, List, Optional
from pathlib import Path

class Storage:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.docs_dir = self.data_dir / "docs"
        self.index_dir = self.data_dir / "index"
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.index_dir.mkdir(parents=True, exist_ok=True)

    def doc_path(self, doc_id: str) -> Path:
        return self.docs_dir / doc_id

    def save_doc_file(self, doc_id: str, filename: str, raw_bytes: bytes) -> Path:
        d = self.doc_path(doc_id)
        d.mkdir(parents=True, exist_ok=True)
        safe_name = filename.replace("/", "_")
        p = d / safe_name
        with open(p, "wb") as f:
            f.write(raw_bytes)
        return p

    def save_chunks(self, doc_id: str, chunks: List[Dict]) -> Path:
        p = self.doc_path(doc_id) / "chunks.json"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False, indent=2)
        return p

    def load_chunks(self, doc_id: str) -> Optional[List[Dict]]:
        p = self.doc_path(doc_id) / "chunks.json"
        if not p.exists():
            return None
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_documents(self) -> List[Dict]:
        out = []
        if not self.docs_dir.exists():
            return out
        for d in sorted(self.docs_dir.iterdir()):
            if not d.is_dir():
                continue
            # pick the first non-json file as "original"
            original = None
            for f in d.iterdir():
                if f.is_file() and f.name != "chunks.json":
                    original = f.name
                    break
            out.append({"doc_id": d.name, "original_file": original})
        return out

    def find_doc_file(self, doc_id: str) -> Optional[str]:
        d = self.doc_path(doc_id)
        if not d.exists():
            return None
        for f in d.iterdir():
            if f.is_file() and f.name != "chunks.json":
                return str(f)
        return None

    # Global index metadata
    def meta_path(self) -> Path:
        return self.index_dir / "meta.json"

    def save_meta(self, meta: List[Dict]) -> None:
        with open(self.meta_path(), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    def load_meta(self) -> List[Dict]:
        p = self.meta_path()
        if not p.exists():
            return []
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
