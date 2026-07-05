import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { fetchApi, clearToken } from "../App";

interface RevisionItem {
  concept_id: number;
  concept_name: string;
  priority_score: number;
  suggested_revision_date: string;
  urgency: string;
  reason: string;
  recall_probability: number;
}

interface ExpiryItem {
  concept_id: number;
  concept_name: string;
  recall_probability: number;
  half_life: number;
  time_to_threshold: number | null;
  cascade_risk: boolean;
}

interface ConceptItem {
  id: number;
  name: string;
  subject: string | null;
  description: string | null;
  created_at: string;
}

interface PrerequisiteItem {
  concept_id: number;
  concept_name: string;
}

export default function Dashboard({
  user,
  onLogout,
}: {
  user: { id: number; email: string };
  onLogout: () => void;
}) {
  const [revisions, setRevisions] = useState<RevisionItem[]>([]);
  const [expiry, setExpiry] = useState<ExpiryItem[]>([]);
  const [concepts, setConcepts] = useState<ConceptItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showAddConcept, setShowAddConcept] = useState(false);
  const [addName, setAddName] = useState("");
  const [addSubject, setAddSubject] = useState("");
  const [addDesc, setAddDesc] = useState("");
  const [addError, setAddError] = useState("");
  const [addLoading, setAddLoading] = useState(false);
  const [studyConcept, setStudyConcept] = useState<ConceptItem | null>(null);
  const [studyRecall, setStudyRecall] = useState<"perfect" | "good" | "struggled" | "missed" | null>(null);
  const [studyAttempts, setStudyAttempts] = useState<number>(1);
  const [studyLoading, setStudyLoading] = useState(false);
  const [studySuccess, setStudySuccess] = useState(false);
  const [studyError, setStudyError] = useState("");
  const [toast, setToast] = useState<string | null>(null);
  const [linkConcept, setLinkConcept] = useState<ConceptItem | null>(null);
  const [prerequisites, setPrerequisites] = useState<PrerequisiteItem[]>([]);
  const [prerequisitesLoading, setPrerequisitesLoading] = useState(false);
  const [prerequisitesError, setPrerequisitesError] = useState("");
  const [addPrereqSearch, setAddPrereqSearch] = useState("");
  const [addPrereqSelected, setAddPrereqSelected] = useState<number | null>(null);
  const [addPrereqLoading, setAddPrereqLoading] = useState(false);
  const [removePrereqLoading, setRemovePrereqLoading] = useState<number | null>(null);
  const [sessionActive, setSessionActive] = useState(false);
  const [sessionQueue, setSessionQueue] = useState<RevisionItem[]>([]);
  const [sessionIndex, setSessionIndex] = useState(0);
  const [sessionShowAnswer, setSessionShowAnswer] = useState(false);
  const [sessionRecallCount, setSessionRecallCount] = useState(0);
  const [sessionForgotCount, setSessionForgotCount] = useState(0);
  const [sessionLoading, setSessionLoading] = useState(false);
  const [sessionError, setSessionError] = useState("");

  const loadData = () => {
    return Promise.all([
      fetchApi(`/revision/student/${user.id}/recommendations`).then((r) =>
        r.ok ? r.json() : []
      ),
      fetchApi(`/graph/student/${user.id}/expiry-timeline`).then((r) =>
        r.ok ? r.json() : []
      ),
      fetchApi("/concepts").then((r) => (r.ok ? r.json() : [])),
    ]).then(([rev, exp, conc]) => {
      setRevisions(rev);
      setExpiry(exp);
      setConcepts(conc);
    });
  };

  useEffect(() => {
    loadData()
      .catch(() => setError("Failed to load data"))
      .finally(() => setLoading(false));
  }, [user.id]);

  const handleAddConcept = (e: React.FormEvent) => {
    e.preventDefault();
    setAddError("");
    if (!addName.trim()) {
      setAddError("Name is required");
      return;
    }
    setAddLoading(true);
    fetchApi("/concepts", {
      method: "POST",
      body: JSON.stringify({
        name: addName.trim(),
        subject: addSubject.trim() || null,
        description: addDesc.trim() || null,
      }),
    })
      .then((r) => {
        if (!r.ok) return r.json().then((d) => Promise.reject(new Error(d.detail || "Failed")));
        return r.json();
      })
      .then(() => {
        setShowAddConcept(false);
        setAddName("");
        setAddSubject("");
        setAddDesc("");
        loadData();
      })
      .catch((err: Error) => setAddError(err.message))
      .finally(() => setAddLoading(false));
  };

  const openStudy = (concept: ConceptItem) => {
    setStudyConcept(concept);
    setStudyRecall(null);
    setStudyAttempts(1);
    setStudySuccess(false);
    setStudyError("");
  };

  const closeStudy = () => {
    setStudyConcept(null);
    setStudyRecall(null);
    setStudySuccess(false);
    setStudyError("");
  };

  const openLinkModal = (concept: ConceptItem) => {
    setLinkConcept(concept);
    setPrerequisites([]);
    setPrerequisitesError("");
    setAddPrereqSearch("");
    setAddPrereqSelected(null);
    fetchApi(`/concepts/${concept.id}/prerequisites`)
      .then((r) => (r.ok ? r.json() : []))
      .then(setPrerequisites)
      .catch(() => setPrerequisitesError("Failed to load prerequisites"));
  };

  const closeLinkModal = () => {
    setLinkConcept(null);
    setPrerequisites([]);
    setPrerequisitesError("");
    setAddPrereqSearch("");
    setAddPrereqSelected(null);
  };

  const loadPrerequisites = (conceptId: number) => {
    setPrerequisitesLoading(true);
    fetchApi(`/concepts/${conceptId}/prerequisites`)
      .then((r) => (r.ok ? r.json() : []))
      .then(setPrerequisites)
      .catch(() => setPrerequisitesError("Failed to load prerequisites"))
      .finally(() => setPrerequisitesLoading(false));
  };

  const handleAddPrerequisite = () => {
    if (!linkConcept || addPrereqSelected == null) return;
    setPrerequisitesError("");
    setAddPrereqLoading(true);
    fetchApi("/concepts/relations", {
      method: "POST",
      body: JSON.stringify({
        source_concept_id: addPrereqSelected,
        target_concept_id: linkConcept.id,
        weight: 1,
      }),
    })
      .then((r) => {
        if (!r.ok) return r.json().then((d: { detail?: string }) => Promise.reject(new Error(d.detail || "Failed")));
        return r.json();
      })
      .then(() => {
        setAddPrereqSelected(null);
        setAddPrereqSearch("");
        loadPrerequisites(linkConcept.id);
      })
      .catch((err: Error) => setPrerequisitesError(err.message))
      .finally(() => setAddPrereqLoading(false));
  };

  const handleRemovePrerequisite = (sourceConceptId: number) => {
    if (!linkConcept) return;
    setRemovePrereqLoading(sourceConceptId);
    fetchApi(
      `/concepts/relations?source_concept_id=${sourceConceptId}&target_concept_id=${linkConcept.id}`,
      { method: "DELETE" }
    )
      .then((r) => {
        if (!r.ok) return r.json().then((d: { detail?: string }) => Promise.reject(new Error(d.detail || "Failed")));
        return r.json();
      })
      .then(() => loadPrerequisites(linkConcept.id))
      .catch((err: Error) => setPrerequisitesError(err.message))
      .finally(() => setRemovePrereqLoading(null));
  };

  const startReview = () => {
    setSessionError("");
    setSessionLoading(true);
    fetchApi(`/revision/student/${user.id}/recommendations`)
      .then((r) => (r.ok ? r.json() : []))
      .then((list: RevisionItem[]) => {
        if (list.length === 0) {
          setSessionError("No concepts to review right now.");
          setSessionActive(false);
          return;
        }
        setSessionQueue(list);
        setSessionIndex(0);
        setSessionShowAnswer(false);
        setSessionRecallCount(0);
        setSessionForgotCount(0);
        setSessionActive(true);
      })
      .catch(() => {
        setSessionError("Something went wrong loading recommendations.");
        setSessionActive(false);
      })
      .finally(() => setSessionLoading(false));
  };

  const closeSession = () => {
    setSessionActive(false);
    setSessionQueue([]);
    setSessionIndex(0);
    setSessionShowAnswer(false);
    setSessionError("");
    loadData();
  };

  const recordSessionResponse = (accuracy: number) => {
    const item = sessionQueue[sessionIndex];
    if (!item) return;
    setSessionLoading(true);
    fetchApi("/interactions", {
      method: "POST",
      body: JSON.stringify({
        student_id: user.id,
        concept_id: item.concept_id,
        accuracy,
        attempts: 1,
      }),
    })
      .then((r) => {
        if (!r.ok) return r.json().then((d: { detail?: string }) => Promise.reject(new Error(d.detail || "Failed")));
        return r.json();
      })
      .then(() => {
        if (accuracy >= 0.5) setSessionRecallCount((n) => n + 1);
        else setSessionForgotCount((n) => n + 1);
        setSessionShowAnswer(false);
        if (sessionIndex + 1 >= sessionQueue.length) {
          setSessionIndex(sessionQueue.length);
        } else {
          setSessionIndex((i) => i + 1);
        }
      })
      .catch(() => setSessionError("Failed to record response."))
      .finally(() => setSessionLoading(false));
  };

  const handleStudySubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!studyConcept || !studyRecall) return;
    setStudyError("");
    const accuracyMap = { perfect: 1, good: 0.75, struggled: 0.4, missed: 0 };
    const accuracy = accuracyMap[studyRecall];
    setStudyLoading(true);
    fetchApi("/interactions", {
      method: "POST",
      body: JSON.stringify({
        student_id: user.id,
        concept_id: studyConcept.id,
        accuracy,
        attempts: studyAttempts,
      }),
    })
      .then((r) => {
        if (!r.ok) return r.json().then((d) => Promise.reject(new Error(d.detail || "Failed to record")));
        return r.json();
      })
      .then(() => {
        setStudySuccess(true);
        setToast(`Study session for “${studyConcept.name}” recorded.`);
        setTimeout(() => setToast(null), 4000);
        loadData();
        setTimeout(closeStudy, 800);
      })
      .catch((err: Error) => setStudyError(err.message))
      .finally(() => setStudyLoading(false));
  };

  const formatTime = (seconds: number) => {
    if (seconds < 60) return `${Math.round(seconds)}s`;
    if (seconds < 3600) return `${Math.round(seconds / 60)}m`;
    if (seconds < 86400) return `${(seconds / 3600).toFixed(1)}h`;
    return `${(seconds / 86400).toFixed(1)}d`;
  };

  const urgencyColor = (u: string) =>
    u === "high" ? "var(--danger)" : u === "medium" ? "var(--warning)" : "var(--success)";

  return (
    <div style={{ minHeight: "100vh", padding: "2rem", maxWidth: "900px", margin: "0 auto" }}>
      {toast && (
        <div
          style={{
            position: "fixed",
            top: "1rem",
            left: "50%",
            transform: "translateX(-50%)",
            padding: "0.75rem 1.25rem",
            background: "var(--success)",
            color: "var(--bg-dark)",
            borderRadius: "10px",
            fontWeight: 600,
            boxShadow: "0 4px 12px rgba(0,0,0,0.3)",
            zIndex: 1000,
            fontSize: "0.9rem",
          }}
        >
          {toast}
        </div>
      )}

      {studyConcept && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.6)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 100,
            padding: "1rem",
          }}
          onClick={(e) => e.target === e.currentTarget && !studyLoading && closeStudy()}
        >
          <div
            style={{
              background: "var(--bg-card)",
              border: "1px solid var(--border)",
              borderRadius: "16px",
              padding: "1.5rem",
              maxWidth: "400px",
              width: "100%",
              boxShadow: "0 8px 32px rgba(0,0,0,0.4)",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <h3 style={{ margin: "0 0 0.5rem", fontSize: "1.1rem" }}>Record your study</h3>
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", margin: "0 0 1.25rem" }}>
              How well did you remember <strong>{studyConcept.name}</strong>?
            </p>
            {studySuccess ? (
              <p style={{ color: "var(--success)", fontWeight: 600 }}>Recorded. Great job!</p>
            ) : (
              <form onSubmit={handleStudySubmit}>
                <div style={{ marginBottom: "1rem" }}>
                  <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "0.5rem" }}>
                    How did it go?
                  </p>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                    {(["perfect", "good", "struggled", "missed"] as const).map((opt) => (
                      <label
                        key={opt}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "0.75rem",
                          padding: "0.6rem 0.75rem",
                          background: studyRecall === opt ? "var(--bg-elevated)" : "var(--bg-dark)",
                          border: "1px solid var(--border)",
                          borderRadius: "8px",
                          cursor: "pointer",
                        }}
                      >
                        <input
                          type="radio"
                          name="recall"
                          checked={studyRecall === opt}
                          onChange={() => setStudyRecall(opt)}
                        />
                        <span>
                          {opt === "perfect" && "Got it right away"}
                          {opt === "good" && "Got it after a few tries"}
                          {opt === "struggled" && "Struggled but got it"}
                          {opt === "missed" && "Couldn't recall it"}
                        </span>
                      </label>
                    ))}
                  </div>
                </div>
                <div style={{ marginBottom: "1rem" }}>
                  <label style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                    How many attempts?{" "}
                    <select
                      value={studyAttempts}
                      onChange={(e) => setStudyAttempts(Number(e.target.value))}
                      style={{
                        marginLeft: "0.5rem",
                        padding: "0.35rem 0.5rem",
                        background: "var(--bg-dark)",
                        border: "1px solid var(--border)",
                        borderRadius: "6px",
                        color: "var(--text)",
                        fontFamily: "inherit",
                      }}
                    >
                      <option value={1}>1</option>
                      <option value={2}>2</option>
                      <option value={3}>3</option>
                      <option value={4}>4+</option>
                    </select>
                  </label>
                </div>
                {studyError && (
                  <div style={{ marginBottom: "0.75rem", fontSize: "0.875rem", color: "var(--danger)" }}>
                    {studyError}
                  </div>
                )}
                <div style={{ display: "flex", gap: "0.5rem", justifyContent: "flex-end" }}>
                  <button
                    type="button"
                    onClick={closeStudy}
                    disabled={studyLoading}
                    style={{
                      padding: "0.5rem 1rem",
                      background: "transparent",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      color: "var(--text-muted)",
                      cursor: studyLoading ? "not-allowed" : "pointer",
                      fontFamily: "inherit",
                    }}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!studyRecall || studyLoading}
                    style={{
                      padding: "0.5rem 1.25rem",
                      background: studyRecall ? "var(--success)" : "var(--border)",
                      border: "none",
                      borderRadius: "8px",
                      color: studyRecall ? "var(--bg-dark)" : "var(--text-muted)",
                      cursor: studyRecall && !studyLoading ? "pointer" : "not-allowed",
                      fontFamily: "inherit",
                      fontWeight: 600,
                    }}
                  >
                    {studyLoading ? "Saving…" : "Save & close"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {linkConcept && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.6)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 100,
            padding: "1rem",
          }}
          onClick={(e) => e.target === e.currentTarget && !addPrereqLoading && closeLinkModal()}
        >
          <div
            style={{
              background: "var(--bg-card)",
              border: "1px solid var(--border)",
              borderRadius: "16px",
              padding: "1.5rem",
              maxWidth: "420px",
              width: "100%",
              boxShadow: "0 8px 32px rgba(0,0,0,0.4)",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <h3 style={{ margin: "0 0 0.5rem", fontSize: "1.1rem" }}>Manage Prerequisites</h3>
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", margin: "0 0 1rem" }}>
              Prerequisites for <strong>{linkConcept.name}</strong>
            </p>
            {prerequisitesError && (
              <div style={{ marginBottom: "0.75rem", fontSize: "0.875rem", color: "var(--danger)" }}>
                {prerequisitesError}
              </div>
            )}
            <div style={{ marginBottom: "1rem" }}>
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "0.5rem" }}>
                Current prerequisites
              </p>
              {prerequisitesLoading ? (
                <p style={{ fontSize: "0.875rem", color: "var(--text-muted)" }}>Loading…</p>
              ) : prerequisites.length === 0 ? (
                <p style={{ fontSize: "0.875rem", color: "var(--text-muted)" }}>None yet.</p>
              ) : (
                <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
                  {prerequisites.map((p) => (
                    <li
                      key={p.concept_id}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        padding: "0.5rem 0.75rem",
                        background: "var(--bg-dark)",
                        border: "1px solid var(--border)",
                        borderRadius: "8px",
                        marginBottom: "0.5rem",
                      }}
                    >
                      <span style={{ fontSize: "0.9rem" }}>{p.concept_name}</span>
                      <button
                        type="button"
                        onClick={() => handleRemovePrerequisite(p.concept_id)}
                        disabled={removePrereqLoading === p.concept_id}
                        style={{
                          padding: "0.25rem 0.5rem",
                          background: "transparent",
                          border: "1px solid var(--border)",
                          borderRadius: "6px",
                          color: "var(--text-muted)",
                          cursor: removePrereqLoading === p.concept_id ? "not-allowed" : "pointer",
                          fontFamily: "inherit",
                          fontSize: "0.85rem",
                        }}
                        title="Remove"
                      >
                        {removePrereqLoading === p.concept_id ? "…" : "✕"}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div style={{ marginBottom: "1rem" }}>
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "0.5rem" }}>
                Add prerequisite
              </p>
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                <select
                  value={addPrereqSelected ?? ""}
                  onChange={(e) => setAddPrereqSelected(e.target.value ? Number(e.target.value) : null)}
                  style={{
                    flex: "1",
                    minWidth: "140px",
                    padding: "0.5rem 0.75rem",
                    background: "var(--bg-dark)",
                    border: "1px solid var(--border)",
                    borderRadius: "8px",
                    color: "var(--text)",
                    fontFamily: "inherit",
                    fontSize: "0.9rem",
                  }}
                >
                  <option value="">Select concept…</option>
                  {concepts
                    .filter(
                      (c) =>
                        c.id !== linkConcept.id &&
                        !prerequisites.some((p) => p.concept_id === c.id)
                    )
                    .filter(
                      (c) =>
                        !addPrereqSearch.trim() ||
                        c.name.toLowerCase().includes(addPrereqSearch.toLowerCase())
                    )
                    .map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                        {c.subject ? ` (${c.subject})` : ""}
                      </option>
                    ))}
                </select>
                <input
                  type="text"
                  placeholder="Search…"
                  value={addPrereqSearch}
                  onChange={(e) => setAddPrereqSearch(e.target.value)}
                  style={{
                    width: "100px",
                    padding: "0.5rem 0.75rem",
                    background: "var(--bg-dark)",
                    border: "1px solid var(--border)",
                    borderRadius: "8px",
                    color: "var(--text)",
                    fontFamily: "inherit",
                    fontSize: "0.9rem",
                  }}
                />
                <button
                  type="button"
                  onClick={handleAddPrerequisite}
                  disabled={addPrereqSelected == null || addPrereqLoading}
                  style={{
                    padding: "0.5rem 1rem",
                    background: addPrereqSelected != null ? "var(--success)" : "var(--border)",
                    border: "none",
                    borderRadius: "8px",
                    color: addPrereqSelected != null ? "var(--bg-dark)" : "var(--text-muted)",
                    fontWeight: 600,
                    cursor: addPrereqSelected != null && !addPrereqLoading ? "pointer" : "not-allowed",
                    fontFamily: "inherit",
                    fontSize: "0.875rem",
                  }}
                >
                  {addPrereqLoading ? "Adding…" : "Add"}
                </button>
              </div>
            </div>
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                type="button"
                onClick={closeLinkModal}
                style={{
                  padding: "0.5rem 1rem",
                  background: "transparent",
                  border: "1px solid var(--border)",
                  borderRadius: "8px",
                  color: "var(--text-muted)",
                  cursor: "pointer",
                  fontFamily: "inherit",
                }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {sessionActive && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.75)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 110,
            padding: "1.5rem",
          }}
        >
          <div
            style={{
              background: "var(--bg-card)",
              border: "1px solid var(--border)",
              borderRadius: "16px",
              padding: "2rem",
              maxWidth: "480px",
              width: "100%",
              boxShadow: "0 8px 32px rgba(0,0,0,0.4)",
              minHeight: "280px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
            }}
          >
            {sessionError ? (
              <>
                <p style={{ color: "var(--text-muted)", margin: "0 0 1rem" }}>{sessionError}</p>
                <button
                  type="button"
                  onClick={closeSession}
                  style={{
                    padding: "0.6rem 1.25rem",
                    background: "var(--accent)",
                    border: "none",
                    borderRadius: "10px",
                    color: "var(--bg-dark)",
                    fontWeight: 600,
                    cursor: "pointer",
                    fontFamily: "inherit",
                    alignSelf: "flex-start",
                  }}
                >
                  Close
                </button>
              </>
            ) : sessionIndex >= sessionQueue.length ? (
              <>
                <h3 style={{ margin: "0 0 0.5rem", fontSize: "1.25rem" }}>Session Complete</h3>
                <p style={{ color: "var(--text-muted)", margin: "0 0 1rem", fontSize: "0.95rem" }}>
                  Reviewed {sessionQueue.length} concept{sessionQueue.length !== 1 ? "s" : ""}.
                </p>
                <p style={{ margin: "0 0 1rem", fontSize: "0.95rem" }}>
                  <span style={{ color: "var(--success)", fontWeight: 600 }}>Recall: {sessionRecallCount}</span>
                  {" · "}
                  <span style={{ color: "var(--danger)", fontWeight: 600 }}>Forgot: {sessionForgotCount}</span>
                </p>
                <button
                  type="button"
                  onClick={closeSession}
                  style={{
                    padding: "0.6rem 1.25rem",
                    background: "var(--success)",
                    border: "none",
                    borderRadius: "10px",
                    color: "var(--bg-dark)",
                    fontWeight: 600,
                    cursor: "pointer",
                    fontFamily: "inherit",
                    alignSelf: "flex-start",
                  }}
                >
                  Close
                </button>
              </>
            ) : (
              (() => {
                const item = sessionQueue[sessionIndex];
                const conceptInfo = concepts.find((c) => c.id === item.concept_id);
                return (
                  <>
                    <div>
                      <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "0 0 0.5rem" }}>
                        Card {sessionIndex + 1} of {sessionQueue.length}
                      </p>
                      {!sessionShowAnswer ? (
                        <>
                          <h3 style={{ margin: "0 0 0.75rem", fontSize: "1.2rem" }}>{item.concept_name}</h3>
                          {conceptInfo?.description && (
                            <p style={{ color: "var(--text-muted)", fontSize: "0.95rem", margin: "0 0 1rem" }}>
                              {conceptInfo.description}
                            </p>
                          )}
                          <button
                            type="button"
                            onClick={() => setSessionShowAnswer(true)}
                            style={{
                              padding: "0.6rem 1.25rem",
                              background: "var(--accent)",
                              border: "none",
                              borderRadius: "10px",
                              color: "var(--bg-dark)",
                              fontWeight: 600,
                              cursor: "pointer",
                              fontFamily: "inherit",
                              marginTop: "0.5rem",
                            }}
                          >
                            Show Answer
                          </button>
                        </>
                      ) : (
                        <>
                          <p style={{ margin: "0 0 1rem", fontSize: "0.95rem" }}>
                            Did you recall <strong>{item.concept_name}</strong>?
                          </p>
                          {sessionError && (
                            <p style={{ margin: "0 0 0.75rem", fontSize: "0.875rem", color: "var(--danger)" }}>
                              {sessionError}
                            </p>
                          )}
                          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                            <button
                              type="button"
                              onClick={() => recordSessionResponse(1)}
                              disabled={sessionLoading}
                              style={{
                                padding: "0.6rem 1.25rem",
                                background: "var(--success)",
                                border: "none",
                                borderRadius: "10px",
                                color: "var(--bg-dark)",
                                fontWeight: 600,
                                cursor: sessionLoading ? "not-allowed" : "pointer",
                                fontFamily: "inherit",
                              }}
                            >
                              Recall
                            </button>
                            <button
                              type="button"
                              onClick={() => recordSessionResponse(0)}
                              disabled={sessionLoading}
                              style={{
                                padding: "0.6rem 1.25rem",
                                background: "var(--danger)",
                                border: "none",
                                borderRadius: "10px",
                                color: "white",
                                fontWeight: 600,
                                cursor: sessionLoading ? "not-allowed" : "pointer",
                                fontFamily: "inherit",
                              }}
                            >
                              Forgot
                            </button>
                          </div>
                        </>
                      )}
                    </div>
                  </>
                );
              })()
            )}
          </div>
        </div>
      )}

      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "2rem",
          flexWrap: "wrap",
          gap: "1rem",
        }}
      >
        <div>
          <h1
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: "1.5rem",
              color: "var(--accent)",
              margin: 0,
            }}
          >
            Mnemosyne
          </h1>
          <p style={{ color: "var(--text-muted)", margin: "0.25rem 0 0", fontSize: "0.875rem" }}>
            {user.email}
          </p>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <Link
            to="/guide"
            style={{
              padding: "0.5rem 1rem",
              background: "transparent",
              border: "1px solid var(--border)",
              borderRadius: "8px",
              color: "var(--text-muted)",
              textDecoration: "none",
              fontFamily: "inherit",
              fontSize: "0.9rem",
            }}
          >
            Guide
          </Link>
          <button
            onClick={() => {
              clearToken();
              onLogout();
            }}
            style={{
              padding: "0.5rem 1rem",
              background: "transparent",
              border: "1px solid var(--border)",
              borderRadius: "8px",
              color: "var(--text-muted)",
              cursor: "pointer",
              fontFamily: "inherit",
            }}
          >
            Sign out
          </button>
        </div>
      </header>

      {loading ? (
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>Loading your dashboard…</p>
      ) : error ? (
        <div
          style={{
            padding: "1rem",
            background: "rgba(248,81,73,0.15)",
            borderRadius: "8px",
            color: "var(--danger)",
          }}
        >
          {error}
        </div>
      ) : (
        <>
          <div
            style={{
              marginBottom: "1.5rem",
              padding: "1rem 1.25rem",
              background: "var(--bg-card)",
              border: "1px solid var(--border)",
              borderRadius: "12px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: "0.75rem",
            }}
          >
            <div>
              <p style={{ margin: 0, fontWeight: 600, fontSize: "0.95rem", color: "var(--text)" }}>
                Review session
              </p>
              {sessionError && !sessionActive && (
                <p style={{ margin: "0.25rem 0 0", fontSize: "0.85rem", color: "var(--danger)" }}>
                  {sessionError}
                </p>
              )}
            </div>
            <button
              type="button"
              onClick={startReview}
              disabled={sessionLoading}
              style={{
                padding: "0.6rem 1.5rem",
                background: "var(--accent)",
                border: "none",
                borderRadius: "10px",
                color: "var(--bg-dark)",
                fontWeight: 700,
                cursor: sessionLoading ? "not-allowed" : "pointer",
                fontFamily: "inherit",
                fontSize: "0.95rem",
              }}
            >
              {sessionLoading ? "Loading…" : "Start Review"}
            </button>
          </div>

          {revisions.length > 0 && concepts.find((x) => x.id === revisions[0].concept_id) && (
            <div
              style={{
                marginBottom: "1.5rem",
                padding: "1rem 1.25rem",
                background: "linear-gradient(135deg, var(--bg-card) 0%, var(--bg-elevated) 100%)",
                border: "1px solid var(--border)",
                borderRadius: "12px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: "0.75rem",
              }}
            >
              <div>
                <p style={{ margin: 0, fontWeight: 600, fontSize: "0.95rem" }}>
                  Ready to study?
                </p>
                <p style={{ margin: "0.25rem 0 0", fontSize: "0.85rem", color: "var(--text-muted)" }}>
                  <strong>{revisions[0].concept_name}</strong> is due for review.
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  const c = concepts.find((x) => x.id === revisions[0].concept_id);
                  if (c) openStudy(c);
                }}
                style={{
                  padding: "0.6rem 1.25rem",
                  background: "var(--success)",
                  border: "none",
                  borderRadius: "10px",
                  color: "var(--bg-dark)",
                  fontWeight: 700,
                  cursor: "pointer",
                  fontFamily: "inherit",
                  fontSize: "0.95rem",
                }}
              >
                Study next
              </button>
            </div>
          )}

          <section style={{ marginBottom: "2rem" }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "0.5rem",
                flexWrap: "wrap",
                gap: "0.5rem",
              }}
            >
              <h2
                style={{
                  fontSize: "1rem",
                  fontWeight: 600,
                  margin: 0,
                  color: "var(--text)",
                }}
              >
                Your concepts
              </h2>
              <button
                type="button"
                onClick={() => setShowAddConcept(true)}
                style={{
                  padding: "0.5rem 1rem",
                  background: "var(--accent)",
                  border: "none",
                  borderRadius: "8px",
                  color: "var(--bg-dark)",
                  fontWeight: 600,
                  cursor: "pointer",
                  fontFamily: "inherit",
                  fontSize: "0.875rem",
                }}
              >
                Add concept
              </button>
            </div>
            <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "0 0 1rem" }}>
              Add topics you want to remember, then study them to track recall.
            </p>
            {showAddConcept && (
              <form
                onSubmit={handleAddConcept}
                style={{
                  background: "var(--bg-card)",
                  border: "1px solid var(--border)",
                  borderRadius: "12px",
                  padding: "1.25rem",
                  marginBottom: "1rem",
                }}
              >
                <div style={{ marginBottom: "0.75rem" }}>
                  <label style={{ display: "block", marginBottom: "0.25rem", fontSize: "0.875rem", color: "var(--text-muted)" }}>
                    Name *
                  </label>
                  <input
                    type="text"
                    value={addName}
                    onChange={(e) => setAddName(e.target.value)}
                    placeholder="e.g. Linear Equations"
                    required
                    style={{
                      width: "100%",
                      padding: "0.5rem 0.75rem",
                      background: "var(--bg-dark)",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      color: "var(--text)",
                      fontFamily: "inherit",
                    }}
                  />
                </div>
                <div style={{ marginBottom: "0.75rem" }}>
                  <label style={{ display: "block", marginBottom: "0.25rem", fontSize: "0.875rem", color: "var(--text-muted)" }}>
                    Subject (optional)
                  </label>
                  <input
                    type="text"
                    value={addSubject}
                    onChange={(e) => setAddSubject(e.target.value)}
                    placeholder="e.g. math"
                    style={{
                      width: "100%",
                      padding: "0.5rem 0.75rem",
                      background: "var(--bg-dark)",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      color: "var(--text)",
                      fontFamily: "inherit",
                    }}
                  />
                </div>
                <div style={{ marginBottom: "1rem" }}>
                  <label style={{ display: "block", marginBottom: "0.25rem", fontSize: "0.875rem", color: "var(--text-muted)" }}>
                    Description (optional)
                  </label>
                  <input
                    type="text"
                    value={addDesc}
                    onChange={(e) => setAddDesc(e.target.value)}
                    placeholder="Short description"
                    style={{
                      width: "100%",
                      padding: "0.5rem 0.75rem",
                      background: "var(--bg-dark)",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      color: "var(--text)",
                      fontFamily: "inherit",
                    }}
                  />
                </div>
                {addError && (
                  <div style={{ marginBottom: "0.75rem", fontSize: "0.875rem", color: "var(--danger)" }}>
                    {addError}
                  </div>
                )}
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button
                    type="submit"
                    disabled={addLoading}
                    style={{
                      padding: "0.5rem 1rem",
                      background: "var(--success)",
                      border: "none",
                      borderRadius: "8px",
                      color: "var(--bg-dark)",
                      cursor: addLoading ? "not-allowed" : "pointer",
                      fontFamily: "inherit",
                      fontWeight: 600,
                    }}
                  >
                    {addLoading ? "Adding…" : "Save"}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowAddConcept(false);
                      setAddError("");
                      setAddName("");
                      setAddSubject("");
                      setAddDesc("");
                    }}
                    style={{
                      padding: "0.5rem 1rem",
                      background: "transparent",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      color: "var(--text-muted)",
                      cursor: "pointer",
                      fontFamily: "inherit",
                    }}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
            <div
              style={{
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: "12px",
                overflow: "hidden",
              }}
            >
              {concepts.length === 0 ? (
                <div style={{ padding: "1.5rem", textAlign: "center", color: "var(--text-muted)", fontSize: "0.875rem" }}>
                  No concepts yet. Click “Add concept” to create one.
                </div>
              ) : (
                <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
                  {concepts.map((c) => (
                    <li
                      key={c.id}
                      style={{
                        padding: "0.75rem 1rem",
                        borderBottom: "1px solid var(--border)",
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        flexWrap: "wrap",
                        gap: "0.5rem",
                      }}
                    >
                      <div>
                        <span style={{ fontWeight: 600 }}>{c.name}</span>
                        {c.subject && (
                          <span style={{ marginLeft: "0.5rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                            ({c.subject})
                          </span>
                        )}
                        {c.description && (
                          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>
                            {c.description}
                          </div>
                        )}
                      </div>
                      <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                        <button
                          type="button"
                          onClick={() => openLinkModal(c)}
                          style={{
                            padding: "0.4rem 0.85rem",
                            background: "transparent",
                            border: "1px solid var(--border)",
                            borderRadius: "8px",
                            color: "var(--text-muted)",
                            fontWeight: 600,
                            cursor: "pointer",
                            fontFamily: "inherit",
                            fontSize: "0.8rem",
                          }}
                        >
                          Link
                        </button>
                        <button
                          type="button"
                          onClick={() => openStudy(c)}
                          style={{
                            padding: "0.4rem 0.85rem",
                            background: "var(--accent)",
                            border: "none",
                            borderRadius: "8px",
                            color: "var(--bg-dark)",
                            fontWeight: 600,
                            cursor: "pointer",
                            fontFamily: "inherit",
                            fontSize: "0.8rem",
                          }}
                        >
                          Study
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>

          <section style={{ marginBottom: "2rem" }}>
            <h2
              style={{
                fontSize: "1rem",
                fontWeight: 600,
                marginBottom: "0.5rem",
                color: "var(--text)",
              }}
            >
              What will vanish next
            </h2>
            <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "0 0 1rem" }}>
              Concepts to review soon so they stay fresh.
            </p>
            <div
              style={{
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: "12px",
                overflow: "hidden",
              }}
            >
              {revisions.length === 0 ? (
                <div
                  style={{
                    padding: "2rem",
                    textAlign: "center",
                    color: "var(--text-muted)",
                    fontSize: "0.9rem",
                  }}
                >
                  No concepts due yet. Add concepts and use “Study” to record practice—recommendations will appear here.
                </div>
              ) : (
                <table style={{ width: "100%", borderCollapse: "collapse" }}>
                  <thead>
                    <tr style={{ borderBottom: "1px solid var(--border)" }}>
                      <th
                        style={{
                          padding: "0.75rem 1rem",
                          textAlign: "left",
                          fontSize: "0.75rem",
                          color: "var(--text-muted)",
                          fontWeight: 600,
                        }}
                      >
                        Concept
                      </th>
                      <th
                        style={{
                          padding: "0.75rem 1rem",
                          textAlign: "left",
                          fontSize: "0.75rem",
                          color: "var(--text-muted)",
                          fontWeight: 600,
                        }}
                      >
                        Recall
                      </th>
                      <th
                        style={{
                          padding: "0.75rem 1rem",
                          textAlign: "left",
                          fontSize: "0.75rem",
                          color: "var(--text-muted)",
                          fontWeight: 600,
                        }}
                      >
                        Urgency
                      </th>
                      <th
                        style={{
                          padding: "0.75rem 1rem",
                          textAlign: "left",
                          fontSize: "0.75rem",
                          color: "var(--text-muted)",
                          fontWeight: 600,
                        }}
                      >
                        Revise by
                      </th>
                      <th
                        style={{
                          padding: "0.75rem 1rem",
                          textAlign: "right",
                          fontSize: "0.75rem",
                          color: "var(--text-muted)",
                          fontWeight: 600,
                        }}
                      >
                        Action
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {revisions.map((r) => {
                      const c = concepts.find((x) => x.id === r.concept_id);
                      return (
                        <tr
                          key={r.concept_id}
                          style={{ borderBottom: "1px solid var(--border)" }}
                        >
                          <td style={{ padding: "0.75rem 1rem" }}>{r.concept_name}</td>
                          <td style={{ padding: "0.75rem 1rem" }}>
                            {(r.recall_probability * 100).toFixed(0)}%
                          </td>
                          <td style={{ padding: "0.75rem 1rem" }}>
                            <span
                              style={{
                                color: urgencyColor(r.urgency),
                                fontSize: "0.875rem",
                              }}
                            >
                              {r.urgency}
                            </span>
                          </td>
                          <td style={{ padding: "0.75rem 1rem", color: "var(--text-muted)" }}>
                            {new Date(r.suggested_revision_date).toLocaleDateString()}
                          </td>
                          <td style={{ padding: "0.75rem 1rem", textAlign: "right" }}>
                            {c && (
                              <button
                                type="button"
                                onClick={() => openStudy(c)}
                                style={{
                                  padding: "0.35rem 0.75rem",
                                  background: "var(--accent)",
                                  border: "none",
                                  borderRadius: "6px",
                                  color: "var(--bg-dark)",
                                  fontWeight: 600,
                                  cursor: "pointer",
                                  fontFamily: "inherit",
                                  fontSize: "0.8rem",
                                }}
                              >
                                Study
                              </button>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>
          </section>

          <section>
            <h2
              style={{
                fontSize: "1rem",
                fontWeight: 600,
                marginBottom: "0.5rem",
                color: "var(--text)",
              }}
            >
              Concept expiry clock
            </h2>
            <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "0 0 1rem" }}>
              Current recall strength for each concept. Study to strengthen weak ones.
            </p>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))",
                gap: "1rem",
              }}
            >
              {expiry.length === 0 ? (
                <div
                  style={{
                    gridColumn: "1 / -1",
                    padding: "2rem",
                    background: "var(--bg-card)",
                    border: "1px solid var(--border)",
                    borderRadius: "12px",
                    textAlign: "center",
                    color: "var(--text-muted)",
                    fontSize: "0.9rem",
                  }}
                >
                  Study a concept to see recall strength here.
                </div>
              ) : (
                expiry.map((e) => {
                  const c = concepts.find((x) => x.id === e.concept_id);
                  return (
                    <div
                      key={e.concept_id}
                      style={{
                        background: "var(--bg-card)",
                        border: "1px solid var(--border)",
                        borderRadius: "12px",
                        padding: "1rem",
                        display: "flex",
                        flexDirection: "column",
                        gap: "0.5rem",
                      }}
                    >
                      <div
                        style={{
                          fontWeight: 600,
                          marginBottom: "0.25rem",
                          fontSize: "0.9rem",
                        }}
                      >
                        {e.concept_name}
                        {e.cascade_risk && (
                          <span
                            style={{
                              marginLeft: "0.5rem",
                              fontSize: "0.7rem",
                              color: "var(--danger)",
                            }}
                          >
                            ⚠ cascade
                          </span>
                        )}
                      </div>
                      <div
                        style={{
                          fontSize: "1.5rem",
                          fontFamily: "var(--font-mono)",
                          color:
                            e.recall_probability >= 0.7
                              ? "var(--success)"
                              : e.recall_probability >= 0.5
                              ? "var(--warning)"
                              : "var(--danger)",
                        }}
                      >
                        {(e.recall_probability * 100).toFixed(0)}%
                      </div>
                      <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        HL: {formatTime(e.half_life)}
                        {e.time_to_threshold != null && (
                          <> · {formatTime(e.time_to_threshold)} to 50%</>
                        )}
                      </div>
                      {c && (
                        <button
                          type="button"
                          onClick={() => openStudy(c)}
                          style={{
                            marginTop: "0.25rem",
                            padding: "0.4rem 0.75rem",
                            background: "var(--accent)",
                            border: "none",
                            borderRadius: "8px",
                            color: "var(--bg-dark)",
                            fontWeight: 600,
                            cursor: "pointer",
                            fontFamily: "inherit",
                            fontSize: "0.8rem",
                            alignSelf: "flex-start",
                          }}
                        >
                          Study
                        </button>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </section>

          <section style={{ marginTop: "2rem" }}>
            <h2
              style={{
                fontSize: "1rem",
                fontWeight: 600,
                marginBottom: "0.5rem",
                color: "var(--text)",
              }}
            >
              Priority heatmap
            </h2>
            <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "0 0 1rem" }}>
              Urgency by concept. Higher = more important to review soon.
            </p>
            <div
              style={{
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: "12px",
                padding: "1rem",
                overflowX: "auto",
              }}
            >
              <table style={{ width: "100%", minWidth: "400px", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ borderBottom: "1px solid var(--border)" }}>
                    <th
                      style={{
                        padding: "0.5rem",
                        textAlign: "left",
                        fontSize: "0.75rem",
                        color: "var(--text-muted)",
                      }}
                    >
                      Concept
                    </th>
                    <th
                      style={{
                        padding: "0.5rem",
                        textAlign: "right",
                        fontSize: "0.75rem",
                        color: "var(--text-muted)",
                      }}
                    >
                      Priority
                    </th>
                    <th
                      style={{
                        padding: "0.5rem",
                        textAlign: "left",
                        fontSize: "0.75rem",
                        color: "var(--text-muted)",
                      }}
                    >
                      Reason
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {revisions.slice(0, 10).map((r) => (
                    <tr key={r.concept_id} style={{ borderBottom: "1px solid var(--border)" }}>
                      <td style={{ padding: "0.5rem" }}>{r.concept_name}</td>
                      <td style={{ padding: "0.5rem", textAlign: "right" }}>
                        <span
                          style={{
                            display: "inline-block",
                            width: "2rem",
                            height: "0.5rem",
                            background: `linear-gradient(90deg, var(--success), var(--danger))`,
                            opacity: Math.min(1, r.priority_score / 15),
                            borderRadius: "4px",
                          }}
                        />
                        {" "}{r.priority_score.toFixed(1)}
                      </td>
                      <td style={{ padding: "0.5rem", color: "var(--text-muted)", fontSize: "0.875rem" }}>
                        {r.reason}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
