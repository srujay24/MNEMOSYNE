import { Link } from "react-router-dom";

export default function Guide() {
  return (
    <div style={{ minHeight: "100vh", padding: "2rem", maxWidth: "720px", margin: "0 auto" }}>
      <header style={{ marginBottom: "2rem" }}>
        <Link
          to="/"
          style={{
            display: "inline-block",
            marginBottom: "1rem",
            color: "var(--accent)",
            textDecoration: "none",
            fontSize: "0.9rem",
            fontWeight: 600,
          }}
        >
          ← Back to dashboard
        </Link>
        <h1
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "1.75rem",
            color: "var(--accent)",
            margin: "0 0 0.5rem",
          }}
        >
          Mnemosyne user guide
        </h1>
        <p style={{ color: "var(--text-muted)", margin: 0, fontSize: "0.95rem" }}>
          How to use the Knowledge Decay Clock to remember what you learn.
        </p>
      </header>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem", color: "var(--text)" }}>
          What is Mnemosyne?
        </h2>
        <p style={{ color: "var(--text-muted)", lineHeight: 1.6, margin: 0 }}>
          Mnemosyne helps you remember concepts over time. It tracks how well you recall each topic and predicts when you’re likely to forget—so you know <em>what to study next</em> and <em>when</em>. The more honestly you record your study sessions, the better its recommendations.
        </p>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem", color: "var(--text)" }}>
          Getting started
        </h2>
        <ol style={{ margin: 0, paddingLeft: "1.25rem", color: "var(--text-muted)", lineHeight: 1.8 }}>
          <li><strong style={{ color: "var(--text)" }}>Create an account</strong> — Register and sign in.</li>
          <li><strong style={{ color: "var(--text)" }}>Add concepts</strong> — Click “Add concept” and enter topics you want to remember (e.g. “Linear equations”, “Photosynthesis”). You can add a subject (e.g. math) and a short description.</li>
          <li><strong style={{ color: "var(--text)" }}>Study and record</strong> — When you study a concept (in your notes, flashcards, or practice), click <strong>Study</strong> on that concept. Say how well you remembered it and how many attempts it took. This feeds the system so it can suggest what to review next.</li>
        </ol>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem", color: "var(--text)" }}>
          Your dashboard
        </h2>
        <ul style={{ margin: 0, paddingLeft: "1.25rem", color: "var(--text-muted)", lineHeight: 1.8 }}>
          <li>
            <strong style={{ color: "var(--text)" }}>Ready to study?</strong> — If something is due for review, a green banner appears at the top. Click “Study next” to open the study form for that concept.
          </li>
          <li>
            <strong style={{ color: "var(--text)" }}>Your concepts</strong> — All topics you’ve added. Use “Add concept” to create new ones and “Study” on any row to log a study session.
          </li>
          <li>
            <strong style={{ color: "var(--text)" }}>What will vanish next</strong> — Concepts the system thinks you should review soon, so they don’t “vanish” from memory. Each row has a “Study” button to record a session.
          </li>
          <li>
            <strong style={{ color: "var(--text)" }}>Concept expiry clock</strong> — Current recall strength (as a %) for each concept. Green = strong, yellow = okay, red = weak. “HL” is half-life (how long until recall drops). Study weak or declining concepts to strengthen them.
          </li>
          <li>
            <strong style={{ color: "var(--text)" }}>Priority heatmap</strong> — Urgency scores. Higher numbers = more important to review soon. Use this to decide what to study when you have limited time.
          </li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem", color: "var(--text)" }}>
          Recording a study session
        </h2>
        <p style={{ color: "var(--text-muted)", lineHeight: 1.6, margin: "0 0 0.75rem" }}>
          When you click <strong>Study</strong> on a concept, a small form appears:
        </p>
        <ul style={{ margin: 0, paddingLeft: "1.25rem", color: "var(--text-muted)", lineHeight: 1.8 }}>
          <li><strong style={{ color: "var(--text)" }}>How did it go?</strong> — Choose the option that best fits: “Got it right away”, “Got it after a few tries”, “Struggled but got it”, or “Couldn’t recall it”. Be honest—this improves future recommendations.</li>
          <li><strong style={{ color: "var(--text)" }}>How many attempts?</strong> — How many tries before you got it (or gave up). 1 = first try, 2–3 = a few tries, 4+ = many.</li>
        </ul>
        <p style={{ color: "var(--text-muted)", lineHeight: 1.6, margin: "0.75rem 0 0" }}>
          Click <strong>Save & close</strong>. Your session is recorded and the dashboard updates. You’ll see a short confirmation message at the top.
        </p>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem", color: "var(--text)" }}>
          Tips for best results
        </h2>
        <ul style={{ margin: 0, paddingLeft: "1.25rem", color: "var(--text-muted)", lineHeight: 1.8 }}>
          <li>Record a study session <em>right after</em> you practice a concept, while it’s fresh.</li>
          <li>Answer “How did it go?” honestly. If you guessed or looked it up, say “Couldn’t recall it” or “Struggled but got it”.</li>
          <li>Review “What will vanish next” regularly. Studying those concepts keeps your memory strong.</li>
          <li>Add concepts as you learn new material. The more you track, the more useful the recommendations.</li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem", color: "var(--text)" }}>
          Need help?
        </h2>
        <p style={{ color: "var(--text-muted)", lineHeight: 1.6, margin: 0 }}>
          If something doesn’t work or you see an error, check that you’re signed in and that the app can reach the server. For technical or account issues, contact your teacher or administrator.
        </p>
      </section>

      <p style={{ marginTop: "2rem", paddingTop: "1rem", borderTop: "1px solid var(--border)", color: "var(--text-muted)", fontSize: "0.85rem" }}>
        Mnemosyne — Knowledge Decay Clock. Remember what you learn.
      </p>
    </div>
  );
}
