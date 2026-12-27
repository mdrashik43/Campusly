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
    <div className={user?.is_staff ? "app panel shell" : "app panel"}>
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

// counts from 0 to 1 once, to drive every number, ring and bar together
function useGrow() {
  const [t, setT] = useState(matchMedia("(prefers-reduced-motion: reduce)").matches ? 1 : 0);
  useEffect(() => {
    if (t === 1) return;
    let id, start;
    const step = (now) => {
      start ??= now;
      const p = Math.min((now - start) / 1400, 1);
      setT(p === 1 ? 1 : 1 - (1 - p) ** 3);
      if (p < 1) id = requestAnimationFrame(step);
    };
    id = requestAnimationFrame(step);
    return () => cancelAnimationFrame(id);
  }, []);
  return t;
}

const pct = (n, of) => (of ? Math.round((n / of) * 100) : 0);

function Speedometer({ value, t, note }) {
  const v = value * t;
  return (
    <section className="box gauge">
      <h3>Reports handled</h3>
      <svg viewBox="0 0 220 130" role="img" aria-label={`${value}% of reports handled`}>
        <defs><linearGradient id="arc"><stop offset="0" stopColor="#FF5C8A" /><stop offset=".5" stopColor="#FFB547" /><stop offset="1" stopColor="#25C7A0" /></linearGradient></defs>
        <path d="M20 115 A90 90 0 0 1 200 115" className="track" />
        <path d="M20 115 A90 90 0 0 1 200 115" className="fill" stroke="url(#arc)" pathLength="100" strokeDasharray={`${v} 100`} />
        <g style={{ transform: `rotate(${v * 1.8 - 90}deg)`, transformOrigin: "110px 115px" }}><path d="M107 115 L110 40 L113 115 Z" fill="#fff" /></g>
        <circle cx="110" cy="115" r="8" fill="#fff" />
      </svg>
      <b className="big">{Math.round(v)}%</b>
      <p>{note}</p>
    </section>
  );
}

function Ring({ label, value, t, color }) {
  return (
    <div className="ring">
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="42" className="track" />
        <circle cx="50" cy="50" r="42" className="fill" stroke={color} pathLength="100" strokeDasharray={`${value * t} 100`} transform="rotate(-90 50 50)" />
        <text x="50" y="57">{Math.round(value * t)}%</text>
      </svg>
      <span>{label}</span>
    </div>
  );
}

function Dashboard() {
  const { data, err } = useData("/panel/stats/");
  if (!data) return <Status data={data} err={err} />;
  return <Meters d={data} />;
}

function Meters({ d }) {
  const t = useGrow();
  const tiles = [["Students", d.students, "#8055F6"], ["New this week", d.new_this_week, "#55A8F5"], ["Matches", d.matches, "#FF5C8A"],
    ["Open reports", d.open_reports, "#FFB547"], ["Waiting to verify", d.pending_verifications, "#25C7A0"], ["Suspended", d.suspended, "#FF5C8A"]];
  const funnel = [["Registered", d.students, "#8055F6"], ["Verified", d.verified, "#55A8F5"], ["Made a profile", d.with_profile, "#25C7A0"], ["Visible to others", d.discoverable, "#FFB547"]];
  return (
    <div className="dash">
      <div className="tiles">{tiles.map(([l, n, c]) => <div className="box tile-s" key={l} style={{ "--c": c }}><b className="big">{Math.round(n * t).toLocaleString()}</b><span>{l}</span></div>)}</div>
      <Speedometer t={t} value={d.total_reports ? pct(d.total_reports - d.open_reports, d.total_reports) : 100}
        note={d.open_reports ? `${d.open_reports} waiting for you` : "Nothing is waiting"} />
      <section className="box">
        <h3>Community health</h3>
        <div className="rings">
          <Ring label="Verified" t={t} color="#55A8F5" value={pct(d.verified, d.students)} />
          <Ring label="In good standing" t={t} color="#25C7A0" value={pct(d.students - d.suspended, d.students)} />
          <Ring label="New this week" t={t} color="#FF5C8A" value={pct(d.new_this_week, d.students)} />
        </div>
      </section>
      <section className="box wide">
        <h3>From sign-up to being discovered</h3>
        {funnel.map(([l, n, c]) => <div className="bar" key={l}>
          <div><span>{l}</span><span>{n.toLocaleString()} ({pct(n, d.students)}%)</span></div>
          <div className="rail" role="progressbar" aria-label={l} aria-valuenow={pct(n, d.students)} aria-valuemin="0" aria-valuemax="100"><i style={{ width: `${pct(n, d.students) * t}%`, background: c }} /></div>
        </div>)}
      </section>
    </div>
  );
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
        {s.active ? "Suspend" : "Unsuspend"}</button>
        <button className="btn small danger" onClick={() => {
          const confirm = window.prompt(`This permanently deletes the account, photos, matches, chats and reports. Type ${s.email} to confirm.`);
          if (confirm) act(`/panel/students/${s.id}/`, { action: "delete", confirm }, `Delete ${s.email} for good?`);
        }}>Delete</button></div>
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
