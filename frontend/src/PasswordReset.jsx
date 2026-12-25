import { useState } from "react";
import { api, tokenStore } from "./api";

export default function PasswordReset() {
  const params = new URLSearchParams(location.search);
  const resetting = location.pathname === "/reset-password";
  const [value, setValue] = useState("");
  const [again, setAgain] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (resetting && value !== again) return setErr("The two passwords do not match.");
    setBusy(true);
    setErr("");
    try {
      const d = resetting
        ? await api("/auth/password/reset/", { method: "POST", body: { uid: params.get("uid"), token: params.get("token"), password: value } })
        : await api("/auth/password/forgot/", { method: "POST", body: { email: value } });
      if (resetting) tokenStore.clear();
      setMsg(d.detail);
    } catch (x) {
      setErr(x.message);
    }
    setBusy(false);
  };

  return (
    <div className="app">
      <main>
        <h1>{resetting ? "Set a new password" : "Forgot password?"}</h1>
        {msg ? <p className="ok" role="status">{msg}</p> : (
          <form onSubmit={submit} style={{ display: "contents" }}>
            {resetting ? <>
              <label>New password<input className="input" type="password" required value={value} onChange={(e) => setValue(e.target.value)} /></label>
              <label>Type it again<input className="input" type="password" required value={again} onChange={(e) => setAgain(e.target.value)} /></label>
            </> : (
              <label>University email<input className="input" type="email" required value={value} onChange={(e) => setValue(e.target.value)} /></label>
            )}
            {err && <p className="err" role="alert">{err}</p>}
            <button className="btn" disabled={busy}>{resetting ? "Change password" : "Send reset link"}</button>
          </form>
        )}
        {resetting && err && <a className="btn link" href="/forgot-password">Ask for a new link</a>}
        <a className="btn link" href="/">Back to log in</a>
      </main>
    </div>
  );
}
