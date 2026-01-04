import "./globals.css";

export const metadata = {
  title: "StudyBuddy",
  description: "Evidence-based study tutor with citations"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="container">
          <header className="header">
            <h1>StudyBuddy</h1>
            <p className="sub">Ask questions against your own notes, with citations.</p>
          </header>
          {children}
          <footer className="footer">
            <span>Uploads + index live on the backend.</span>
          </footer>
        </div>
      </body>
    </html>
  );
}
