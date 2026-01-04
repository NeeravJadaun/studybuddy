"use client";

import { useEffect, useState } from "react";

type Doc = { doc_id: string; original_file: string | null };

const API = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export default function Upload() {
  const [file, setFile] = useState<File | null>(null);
  const [docs, setDocs] = useState<Doc[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string>("");

  async function refresh() {
    const r = await fetch(`${API}/documents`);
    const j = await r.json();
    setDocs(j.documents || []);
  }

  useEffect(() => {
    refresh();
  }, []);

  async function onUpload() {
    if (!file) return;
    setBusy(true);
    setMsg("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      const r = await fetch(`${API}/documents/upload`, { method: "POST", body: fd });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || "Upload failed");
      setMsg(`Uploaded. doc_id=${j.doc_id}`);
      setFile(null);
      await refresh();
    } catch (e: any) {
      setMsg(e.message || "Upload error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <label>Choose a PDF / txt / md</label>
      <input
        type="file"
        accept=".pdf,.txt,.md"
        onChange={(e) => setFile(e.target.files?.[0] || null)}
      />
      <div style={{ marginTop: 10, display: "flex", gap: 10, alignItems: "center" }}>
        <button onClick={onUpload} disabled={!file || busy}>
          {busy ? "Uploading..." : "Upload"}
        </button>
        <span className="small">{msg}</span>
      </div>

      <hr />

      <div className="small" style={{marginBottom:8}}>Uploaded documents</div>
      {docs.length === 0 ? (
        <div className="small">No documents yet.</div>
      ) : (
        <ul>
          {docs.map((d) => (
            <li key={d.doc_id} className="small" style={{marginBottom:6}}>
              <strong>{d.original_file || "file"}</strong>
              <span className="pill">{d.doc_id}</span>
              {" "}
              <a href={`${API}/documents/${d.doc_id}/file`} target="_blank" rel="noreferrer">
                open
              </a>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
