import { useEffect, useState } from "react";
import { api, fetchBlob, tokenStore } from "./api.js";
import "./design.css";
import "./panel.css";

const TABS = [["home", "Dashboard"], ["reports", "Reports"], ["students", "Students"], ["verify", "Verification"]];

export default function AdminPanel() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [tab, setTab] = useState("home");

  useEffect(() => {
    if (!tokenStore.get()) return setReady(true);
    api("/auth/me/").then(setUser).catch(() => {}).finally(() => setReady(true));
  }, []);

  const logout = () => api("/auth/logout/", { method: "POST" }).catch(() => {}).finally(() => { tokenStore.clear(); setUser(null); });

  if (!ready) return <div className="app panel"><p className="muted">Loading...</p></div>;
  return (
    <div className="app panel">
      <div className="top"><span className="brand">Campusly Admin</span>
        {user && <button className="pill" onClick={logout}>Log out</button>}</div>
      {!user ? <Login onLogin={setUser} /> : !user.is_staff ? <div className="card">This account is not an admin. Log out and use your admin account.</div> : <>
        <div className="tabs">{TABS.map(([k, l]) => <button key={k} className={tab === k ? "pill on" : "pill"} onClick={() => setTab(k)}>{l}</button>)}</div>
        {tab === "home" && <Dashboard />}
        {tab === "reports" && <Reports />}
        {tab === "students" && <Students />}
        {tab === "verify" && <Verification />}
      </>}
    </div>
  );
}

function Login({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const submit = (e) => {
    e.preventDefault();
    api("/auth/login/", { method: "POST", body: { email, password } })
      .then((d) => { tokenStore.set(d.token); return api("/auth/me/").then(onLogin); })
      .catch((x) => setErr(x.message));
  };
  return (
    <form className="card rows" onSubmit={submit}>
      <input className="input" type="email" required placeholder="Admin email" value={email} onChange={(e) => setEmail(e.target.value)} />
      <input className="input" type="password" required placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
      {err && <p className="err">{err}</p>}
      <button className="btn">Log in</button>
    </form>
  );
}

// loads a list and reloads it after an action
function useData(path) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const load = () => api(path).then((d) => { setData(d); setErr(""); }).catch((e) => setErr(e.message));
  useEffect(() => { setData(null); load(); }, [path]);
  const act = (url, body, question) => window.confirm(question) && api(url, { method: "POST", body }).then(load).catch((e) => setErr(e.message));
  return { data, err, act };
}

const Status = ({ data, err, empty }) => <>
  {err && <p className="err">{err}</p>}
  {!data && !err && <p className="muted">Loading...</p>}
  {data && data.length === 0 && <p className="card">{empty}</p>}
</>;

function Dashboard() {
  const { data, err } = useData("/panel/stats/");
  const labels = { students: "Students", verified: "Verified", new_this_week: "New this week", suspended: "Suspended",
    open_reports: "Open reports", pending_verifications: "Waiting for verification", matches: "Matches" };
  return <>
    <Status data={data} err={err} />
    {data && <div className="stats">{Object.entries(labels).map(([k, l]) => <div className="card stat" key={k}><b>{data[k]}</b><span className="muted">{l}</span></div>)}</div>}
  </>;
}

function Reports() {
  const [status, setStatus] = useState("open");
  const { data, err, act } = useData(`/panel/reports/?status=${status}`);
  return <div className="rows">
    <select className="input" value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Report status">
      <option value="open">Open</option><option value="resolved">Resolved</option><option value="dismissed">Dismissed</option>
    </select>
    <Status data={data} err={err} empty="No reports here." />
    {data?.map((r) => <div className="card rows" key={r.id}>
      <b>{r.reason}{!r.reported_active && " · already suspended"}</b>
      <span>Reported: {r.reported}</span>
      <span className="muted">By {r.reporter} on {new Date(r.created_at).toLocaleString()}</span>
      {r.details && <span>{r.details}</span>}
      {r.evidence && <details><summary>Saved copy</summary><pre>{r.evidence}</pre></details>}
      {status === "open" && <div className="actions">
        <button className="btn small" onClick={() => act(`/panel/reports/${r.id}/`, { action: "suspend" }, `Suspend ${r.reported}?`)}>Suspend</button>
        <button className="btn alt small" onClick={() => act(`/panel/reports/${r.id}/`, { action: "dismiss" }, "Dismiss this report?")}>Dismiss</button>
      </div>}
    </div>)}
  </div>;
}

function Students() {
  const [text, setText] = useState("");
  const [q, setQ] = useState("");
  const { data, err, act } = useData(`/panel/students/?q=${encodeURIComponent(q)}`);
  return <div className="rows">
    <form className="actions" onSubmit={(e) => { e.preventDefault(); setQ(text); }}>
      <input className="input" placeholder="Search email or name" value={text} onChange={(e) => setText(e.target.value)} />
      <button className="btn small">Search</button>
    </form>
    <p className="muted">Shows up to 50, newest first.</p>
    <Status data={data} err={err} empty="No student found." />
    {data?.map((s) => <div className="card rows" key={s.id}>
      <b>{s.name || "No profile yet"}{!s.active && " · suspended"}</b>
      <span>{s.email}</span>
      <span className="muted">{s.university} · {s.verified ? "verified" : "not verified"}</span>
      <div className="actions"><button className={s.active ? "btn small" : "btn alt small"}
        onClick={() => act(`/panel/students/${s.id}/`, { action: s.active ? "suspend" : "unsuspend" }, `${s.active ? "Suspend" : "Unsuspend"} ${s.email}?`)}>
        {s.active ? "Suspend" : "Unsuspend"}</button></div>
    </div>)}
  </div>;
}

function Verification() {
  const { data, err, act } = useData("/auth/verification/pending/");
  const [docs, setDocs] = useState({});
  const [note, setNote] = useState("");
  const open = (v) => fetchBlob(v.document_path).then((url) => setDocs((d) => ({ ...d, [v.id]: url }))).catch(() => setNote("Could not load the document."));
  const reject = (v) => {
    const reason = window.prompt("Why are you rejecting it? The student will see this.");
    if (reason?.trim()) act(`/auth/verification/${v.id}/review/`, { decision: "reject", reason }, "Reject this request?");
  };
  return <div className="rows">
    {note && <p className="err">{note}</p>}
    <Status data={data} err={err} empty="Nothing is waiting for review." />
    {data?.map((v) => <div className="card rows" key={v.id}>
      <b>{v.email}</b>
      <span>{v.university} · Student ID {v.student_id_number}</span>
      {docs[v.id] ? <a href={docs[v.id]} target="_blank" rel="noreferrer">Open document</a> : <button className="btn alt small" onClick={() => open(v)}>Load document</button>}
      <div className="actions">
        <button className="btn small" onClick={() => act(`/auth/verification/${v.id}/review/`, { decision: "approve" }, `Approve ${v.email}?`)}>Approve</button>
        <button className="btn alt small" onClick={() => reject(v)}>Reject</button>
      </div>
    </div>)}
  </div>;
}
