import { useState } from "react";
import { fetchApi, setToken } from "../App";

export default function Login({
  onLogin,
}: {
  onLogin: (user: { id: number; email: string }) => void;
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [isRegister, setIsRegister] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isRegister) {
        const r = await fetchApi("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            email,
            password,
            full_name: email.split("@")[0],
            role: "student",
          }),
        });
        if (!r.ok) {
          const d = await r.json();
          throw new Error(d.detail || "Registration failed");
        }
      }
      const params = new URLSearchParams();
      params.append("username", email);
      params.append("password", password);
      const r = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: params.toString(),
      });
      if (!r.ok) {
        const d = await r.json();
        throw new Error(d.detail || "Login failed");
      }
      const { access_token } = await r.json();
      setToken(access_token);
      const me = await fetchApi("/auth/me");
      const user = await me.json();
      onLogin(user);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "2rem",
        background: "linear-gradient(180deg, var(--bg-dark) 0%, var(--bg-card) 100%)",
      }}
    >
      <h1
        style={{
          fontFamily: "var(--font-mono)",
          fontSize: "1.75rem",
          marginBottom: "0.5rem",
          color: "var(--accent)",
        }}
      >
        Mnemosyne
      </h1>
      <p style={{ color: "var(--text-muted)", marginBottom: "2rem" }}>
        Knowledge Decay Clock
      </p>
      <form
        onSubmit={handleSubmit}
        style={{
          width: "100%",
          maxWidth: "320px",
          background: "var(--bg-card)",
          border: "1px solid var(--border)",
          borderRadius: "12px",
          padding: "2rem",
        }}
      >
        <div style={{ marginBottom: "1rem" }}>
          <label
            style={{
              display: "block",
              marginBottom: "0.5rem",
              fontSize: "0.875rem",
              color: "var(--text-muted)",
            }}
          >
            Email
          </label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            style={{
              width: "100%",
              padding: "0.75rem",
              background: "var(--bg-dark)",
              border: "1px solid var(--border)",
              borderRadius: "8px",
              color: "var(--text)",
              fontFamily: "inherit",
            }}
          />
        </div>
        <div style={{ marginBottom: "1.5rem" }}>
          <label
            style={{
              display: "block",
              marginBottom: "0.5rem",
              fontSize: "0.875rem",
              color: "var(--text-muted)",
            }}
          >
            Password
          </label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            style={{
              width: "100%",
              padding: "0.75rem",
              background: "var(--bg-dark)",
              border: "1px solid var(--border)",
              borderRadius: "8px",
              color: "var(--text)",
              fontFamily: "inherit",
            }}
          />
        </div>
        {error && (
          <div
            style={{
              marginBottom: "1rem",
              padding: "0.5rem",
              background: "rgba(248,81,73,0.15)",
              borderRadius: "8px",
              color: "var(--danger)",
              fontSize: "0.875rem",
            }}
          >
            {error}
          </div>
        )}
        <button
          type="submit"
          disabled={loading}
          style={{
            width: "100%",
            padding: "0.75rem",
            background: "var(--accent)",
            border: "none",
            borderRadius: "8px",
            color: "var(--bg-dark)",
            fontWeight: 600,
            cursor: loading ? "not-allowed" : "pointer",
            fontFamily: "inherit",
          }}
        >
          {loading ? "..." : isRegister ? "Register" : "Sign in"}
        </button>
        <button
          type="button"
          onClick={() => setIsRegister(!isRegister)}
          style={{
            marginTop: "1rem",
            width: "100%",
            padding: "0.5rem",
            background: "transparent",
            border: "none",
            color: "var(--text-muted)",
            cursor: "pointer",
            fontSize: "0.875rem",
            fontFamily: "inherit",
          }}
        >
          {isRegister ? "Already have an account? Sign in" : "Need an account? Register"}
        </button>
      </form>
    </div>
  );
}
