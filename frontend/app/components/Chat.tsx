"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

type Citation = {
  source_id: string;
  page: number;
  excerpt: string;
  doc_id: string;
  filename: string;
  chunk_id: string;
  score: number | null;
};

export default function Chat() {
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<"tutor" | "exam">("tutor");
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState<string>("");
  const [cites, setCites] = useState<Citation[]>([]);
  const [debug, setDebug] = useState<any>(null);
  const [err, setErr] = useState<string>("");

  async function ask() {
    setBusy(true);
    setErr("");
    setAnswer("");
    setCites([]);
    setDebug(null);

    try {
      const r = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, mode })
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || "Request failed");
      setAnswer(j.answer || "");
      setCites(j.citations || []);
      setDebug(j.debug || null);
    } catch (e: any) {
      setErr(e.message || "Error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <label>Your question</label>
      <textarea value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="e.g., Explain margin calls with a worked example" />

      <div style={{ display: "flex", gap: 10, alignItems: "center", marginTop: 10 }}>
        <div style={{ flex: 1 }}>
          <label>Mode</label>
          <select value={mode} onChange={(e) => setMode(e.target.value as any)}>
            <option value="tutor">Tutor (explain + example)</option>
            <option value="exam">Exam (concise)</option>
          </select>
        </div>
        <div style={{ marginTop: 18 }}>
          <button onClick={ask} disabled={busy || question.trim().length === 0}>
            {busy ? "Thinking..." : "Ask"}
          </button>
        </div>
      </div>

      {err && <p className="small" style={{ color: "#ff9aa2" }}>{err}</p>}

      {answer && (
        <>
          <hr />
          <div className="small" style={{marginBottom:6}}>Answer</div>
          <div className="answer">{answer}</div>

          <hr />
          <div className="small" style={{marginBottom:6}}>Citations</div>
          {cites.length === 0 ? (
            <div className="small">No citations returned.</div>
          ) : (
            <ul>
              {cites.map((c, idx) => (
                <li key={idx} className="small" style={{marginBottom:10}}>
                  <div>
                    <strong>{c.filename || "document"}</strong>{" "}
                    <span className="pill">p.{c.page}</span>{" "}
                    <span className="pill">{c.source_id}</span>{" "}
                    <a href={`${API}/documents/${c.doc_id}/file`} target="_blank" rel="noreferrer">
                      open
                    </a>
                  </div>
                  <div style={{opacity:0.9, marginTop:4}}>
                    “{c.excerpt}”
                  </div>
                </li>
              ))}
            </ul>
          )}

          {debug && (
            <>
              <hr />
              <div className="small">Debug: top_score={debug.top_score} hits={debug.hits}</div>
            </>
          )}
        </>
      )}
    </>
  );
}
