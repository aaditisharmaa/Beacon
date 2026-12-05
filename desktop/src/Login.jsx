/**
 * BEACON Authentication Page
 * - Login view with show/hide password
 * - Register view with full validation + password strength
 * - Matching BEACON design language (ivory, coral, charcoal)
 */

import { useState } from "react";
import { login, register } from "./api";

// ── Password strength ─────────────────────────────────────────────────────
function passwordStrength(pwd) {
  if (!pwd) return { score: 0, label: "", color: "transparent" };
  let score = 0;
  if (pwd.length >= 8)  score++;
  if (pwd.length >= 12) score++;
  if (/[A-Z]/.test(pwd)) score++;
  if (/[0-9]/.test(pwd)) score++;
  if (/[^A-Za-z0-9]/.test(pwd)) score++;
  if (score <= 1) return { score, label: "Weak",   color: "#e0566b" };
  if (score <= 3) return { score, label: "Fair",   color: "#f59e0b" };
  return              { score, label: "Strong", color: "#22c55e" };
}

// ── Shared field component ────────────────────────────────────────────────
function Field({ label, type = "text", value, onChange, placeholder, hint, error, autoComplete }) {
  const [show, setShow] = useState(false);
  const isPassword = type === "password";
  return (
    <div style={S.field}>
      <label style={S.label}>{label}</label>
      <div style={S.inputWrap}>
        <input
          style={{ ...S.input, ...(error ? S.inputError : {}) }}
          type={isPassword && show ? "text" : type}
          value={value}
          onChange={onChange}
          placeholder={placeholder || label}
          autoComplete={autoComplete}
        />
        {isPassword && (
          <button type="button" style={S.eye} onClick={() => setShow(!show)}
            aria-label={show ? "Hide password" : "Show password"}>
            {show ? "🙈" : "👁️"}
          </button>
        )}
      </div>
      {error && <p style={S.fieldError}>{error}</p>}
      {hint && !error && <p style={S.hint}>{hint}</p>}
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────
export default function Login({ onLogin }) {
  const [mode, setMode] = useState("login"); // "login" | "register" | "done"

  // Login state
  const [loginEmail,    setLoginEmail]    = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [loginError,    setLoginError]    = useState("");
  const [loginBusy,     setLoginBusy]     = useState(false);

  // Register state
  const [reg, setReg] = useState({
    fullName: "", username: "", email: "", password: "", confirm: "",
  });
  const [regErrors, setRegErrors] = useState({});
  const [regError,  setRegError]  = useState("");
  const [regBusy,   setRegBusy]   = useState(false);

  const strength = passwordStrength(reg.password);

  // ── Login submit ────────────────────────────────────────────────────────
  async function handleLogin(e) {
    e.preventDefault();
    if (!loginEmail.trim() || !loginPassword) return;
    setLoginError(""); setLoginBusy(true);
    try {
      const tokens = await login(loginEmail.trim().toLowerCase(), loginPassword);
      onLogin(tokens); // tokens includes _email for per-user storage
    } catch (err) {
      setLoginError(
        err instanceof TypeError
          ? "Cannot reach the server. Is Django running?"
          : err.message
      );
    } finally {
      setLoginBusy(false);
    }
  }

  // ── Register validation ─────────────────────────────────────────────────
  function validateReg() {
    const e = {};
    if (!reg.fullName.trim())      e.fullName  = "Full name is required.";
    if (!reg.email.trim())         e.email     = "Email is required.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(reg.email))
                                   e.email     = "Enter a valid email address.";
    if (!reg.password)             e.password  = "Password is required.";
    else if (reg.password.length < 8)
                                   e.password  = "At least 8 characters.";
    else if (strength.score < 2)   e.password  = "Password is too weak.";
    if (reg.password !== reg.confirm)
                                   e.confirm   = "Passwords do not match.";
    if (reg.username && !/^[\w.@+-]+$/.test(reg.username))
                                   e.username  = "Only letters, numbers and . @ + - _ allowed.";
    return e;
  }

  // ── Register submit ─────────────────────────────────────────────────────
  async function handleRegister(e) {
    e.preventDefault();
    setRegError("");
    const errs = validateReg();
    setRegErrors(errs);
    if (Object.keys(errs).length) return;

    setRegBusy(true);
    try {
      await register(reg.email.trim().toLowerCase(), reg.password, reg.fullName.trim(), reg.username.trim());
      setMode("done");
    } catch (err) {
      setRegError(
        err instanceof TypeError
          ? "Cannot reach the server. Is Django running?"
          : err.message
      );
    } finally {
      setRegBusy(false);
    }
  }

  function setF(key) { return (e) => setReg({ ...reg, [key]: e.target.value }); }

  // ── "Done" view after successful registration ───────────────────────────
  if (mode === "done") {
    return (
      <div style={S.page}>
        <div style={S.card}>
          <div style={{ fontSize: 48, textAlign: "center" }}>🎉</div>
          <h2 style={{ ...S.heading, textAlign: "center" }}>Account created!</h2>
          <p style={{ color: "#6b6453", textAlign: "center", fontSize: 14, marginBottom: 24 }}>
            Your BEACON account is ready. Log in to get started.
          </p>
          <button
            style={S.btn}
            onClick={() => {
              setLoginEmail(reg.email.trim().toLowerCase());
              setMode("login");
            }}
          >
            Go to Login
          </button>
        </div>
      </div>
    );
  }

  // ── Login view ──────────────────────────────────────────────────────────
  if (mode === "login") {
    return (
      <div style={S.page}>
        <form style={S.card} onSubmit={handleLogin} noValidate>
          <div style={S.logo}>BEACON</div>
          <p style={S.tagline}>Your AI-powered study companion</p>

          <Field
            label="Email"
            type="email"
            value={loginEmail}
            onChange={(e) => setLoginEmail(e.target.value)}
            placeholder="you@example.com"
            autoComplete="email"
          />
          <Field
            label="Password"
            type="password"
            value={loginPassword}
            onChange={(e) => setLoginPassword(e.target.value)}
            placeholder="••••••••"
            autoComplete="current-password"
          />

          {loginError && <p style={S.globalError}>{loginError}</p>}

          <button type="submit" style={S.btn} disabled={loginBusy || !loginEmail || !loginPassword}>
            {loginBusy ? "Logging in…" : "Log in"}
          </button>

          <p style={S.switch}>
            New to BEACON?{" "}
            <button type="button" style={S.link} onClick={() => { setMode("register"); setLoginError(""); }}>
              Create an account
            </button>
          </p>
        </form>
      </div>
    );
  }

  // ── Register view ───────────────────────────────────────────────────────
  return (
    <div style={S.page}>
      <form style={{ ...S.card, maxWidth: 420 }} onSubmit={handleRegister} noValidate>
        <div style={S.logo}>BEACON</div>
        <p style={S.tagline}>Create your account</p>

        <Field
          label="Full name"
          value={reg.fullName}
          onChange={setF("fullName")}
          placeholder="Aditi Sharma"
          autoComplete="name"
          error={regErrors.fullName}
        />
        <Field
          label="Username (optional)"
          value={reg.username}
          onChange={setF("username")}
          placeholder="aditi_s  (or leave blank)"
          autoComplete="username"
          error={regErrors.username}
          hint="If left blank, your email will be used as username."
        />
        <Field
          label="Email"
          type="email"
          value={reg.email}
          onChange={setF("email")}
          placeholder="you@example.com"
          autoComplete="email"
          error={regErrors.email}
        />

        {/* Password with strength bar */}
        <div style={S.field}>
          <label style={S.label}>Password</label>
          <div style={S.inputWrap}>
            <PasswordWithStrength
              value={reg.password}
              onChange={setF("password")}
              strength={strength}
              error={regErrors.password}
            />
          </div>
          {regErrors.password && <p style={S.fieldError}>{regErrors.password}</p>}
          {reg.password && !regErrors.password && (
            <div style={S.strengthBar}>
              {[1,2,3,4,5].map(i => (
                <div key={i} style={{
                  ...S.strengthSegment,
                  background: i <= strength.score ? strength.color : "var(--line, #e6dbc3)",
                }} />
              ))}
              <span style={{ fontSize: 11, color: strength.color, marginLeft: 6 }}>{strength.label}</span>
            </div>
          )}
        </div>

        <Field
          label="Confirm password"
          type="password"
          value={reg.confirm}
          onChange={setF("confirm")}
          placeholder="••••••••"
          autoComplete="new-password"
          error={regErrors.confirm}
        />

        {regError && <p style={S.globalError}>{regError}</p>}

        <button type="submit" style={S.btn} disabled={regBusy}>
          {regBusy ? "Creating account…" : "Create account"}
        </button>

        <p style={S.switch}>
          Already have an account?{" "}
          <button type="button" style={S.link} onClick={() => { setMode("login"); setRegErrors({}); setRegError(""); }}>
            Log in
          </button>
        </p>
      </form>
    </div>
  );
}

// Inline password input with eye toggle (used in register form)
function PasswordWithStrength({ value, onChange, strength, error }) {
  const [show, setShow] = useState(false);
  return (
    <div style={{ ...S.inputWrap, width: "100%" }}>
      <input
        style={{ ...S.input, ...(error ? S.inputError : {}), flex: 1 }}
        type={show ? "text" : "password"}
        value={value}
        onChange={onChange}
        placeholder="At least 8 characters"
        autoComplete="new-password"
      />
      <button type="button" style={S.eye} onClick={() => setShow(!show)}
        aria-label={show ? "Hide password" : "Show password"}>
        {show ? "🙈" : "👁️"}
      </button>
    </div>
  );
}

// ── Styles ────────────────────────────────────────────────────────────────
const S = {
  page: {
    minHeight: "100vh",
    background: "#f8f1e3",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: "24px 16px",
    fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
  },
  card: {
    background: "#fffdf8",
    borderRadius: 24,
    padding: "40px 36px",
    width: "100%",
    maxWidth: 380,
    boxShadow: "0 8px 40px rgba(18,18,18,0.10)",
    display: "flex",
    flexDirection: "column",
    gap: 0,
  },
  logo: {
    fontSize: 28,
    fontWeight: 800,
    letterSpacing: "0.04em",
    color: "#121212",
    marginBottom: 4,
  },
  tagline: {
    fontSize: 14,
    color: "#7a7160",
    marginBottom: 28,
  },
  heading: {
    fontSize: 22,
    fontWeight: 700,
    color: "#121212",
    margin: "0 0 8px",
  },
  field: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    marginBottom: 16,
  },
  label: {
    fontSize: 13,
    fontWeight: 600,
    color: "#3a3530",
  },
  inputWrap: {
    position: "relative",
    display: "flex",
    alignItems: "center",
  },
  input: {
    width: "100%",
    padding: "11px 14px",
    borderRadius: 12,
    border: "1.5px solid #e6dbc3",
    background: "#fff",
    color: "#121212",
    fontSize: 14,
    fontFamily: "inherit",
    outline: "none",
    boxSizing: "border-box",
    transition: "border-color 0.15s",
  },
  inputError: {
    borderColor: "#e0566b",
  },
  eye: {
    position: "absolute",
    right: 10,
    background: "transparent",
    border: "none",
    cursor: "pointer",
    padding: "4px",
    fontSize: 16,
    color: "#7a7160",
  },
  fieldError: {
    fontSize: 12,
    color: "#e0566b",
    margin: 0,
  },
  hint: {
    fontSize: 11,
    color: "#7a7160",
    margin: 0,
  },
  globalError: {
    fontSize: 13,
    color: "#e0566b",
    background: "#fdf2f2",
    padding: "10px 14px",
    borderRadius: 10,
    margin: "0 0 12px",
  },
  btn: {
    width: "100%",
    padding: "13px",
    borderRadius: 999,
    border: "none",
    background: "#121212",
    color: "#fff",
    fontSize: 15,
    fontWeight: 700,
    cursor: "pointer",
    marginTop: 4,
    marginBottom: 16,
    fontFamily: "inherit",
    transition: "opacity 0.15s",
  },
  switch: {
    fontSize: 13,
    color: "#7a7160",
    textAlign: "center",
    margin: 0,
  },
  link: {
    background: "none",
    border: "none",
    color: "#e0566b",
    fontWeight: 600,
    cursor: "pointer",
    padding: 0,
    fontSize: 13,
    fontFamily: "inherit",
    textDecoration: "underline",
  },
  strengthBar: {
    display: "flex",
    alignItems: "center",
    gap: 3,
    marginTop: 6,
  },
  strengthSegment: {
    height: 4,
    flex: 1,
    borderRadius: 999,
    transition: "background 0.2s",
  },
};
