import Upload from "./components/Upload";
import Chat from "./components/Chat";

export default function Page() {
  return (
    <main>
      <div className="row">
        <div className="col">
          <div className="card">
            <h2 style={{marginTop:0}}>1) Upload notes</h2>
            <Upload />
          </div>
        </div>
        <div className="col">
          <div className="card">
            <h2 style={{marginTop:0}}>2) Ask a question</h2>
            <Chat />
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{marginTop:0}}>Tips</h3>
        <ul>
          <li>Ask specific questions (include the topic name).</li>
          <li>If you get a refusal, rephrase or upload the missing document.</li>
          <li>Scanned PDFs might extract no text (this MVP doesn’t OCR).</li>
        </ul>
      </div>
    </main>
  );
}
