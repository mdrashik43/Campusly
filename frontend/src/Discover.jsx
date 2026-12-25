import { useEffect, useState } from "react";
import { api } from "./api";

export default function Discover({ ProfileCard }) {
  const [quiz, setQuiz] = useState(null);
  const [form, setForm] = useState({ answers: {}, interests: [] });
  const [list, setList] = useState(null);
  const [err, setErr] = useState("");
  const [note, setNote] = useState("");
  const fail = (e) => setErr(e.message);
  const load = () => api("/vibes/discover/").then((d) => { setList(d); setErr(""); }).catch(fail);

  useEffect(() => {
    api("/vibes/quiz/").then((q) => { setQuiz(q); if (q.mine) { setForm(q.mine); load(); } }).catch(fail);
  }, []);

  const save = () => api("/vibes/quiz/", { method: "POST", body: form })
    .then(() => { setQuiz({ ...quiz, mine: form }); setErr(""); return load(); }).catch(fail);
  const decide = (id, action) => api("/vibes/discover/", { method: "POST", body: { id, action } })
    .then((r) => { setNote(r.matched ? "It's a match! Find them in Matches." : ""); setList((l) => l.filter((x) => x.id !== id)); }).catch(fail);
  const report = (id, reason) => reason && window.confirm("Report this profile?") &&
    api("/vibes/report/", { method: "POST", body: { id, reason } })
      .then(() => { setNote("Report sent. You won't see this profile again."); setList((l) => l.filter((x) => x.id !== id)); }).catch(fail);
  const toggle = (i) => setForm((f) => ({ ...f, interests: f.interests.includes(i) ? f.interests.filter((x) => x !== i) : [...f.interests, i].slice(0, 5) }));

  if (!quiz) return <main>{err ? <p className="err">{err}</p> : "Loading..."}</main>;

  if (!quiz.mine)
    return (
      <main>
        <h2>Find your vibe</h2>
        {quiz.questions.map((q) => (
          <label key={q.key}>{q.text}
            <select className="input" value={form.answers[q.key] || ""} onChange={(e) => setForm({ ...form, answers: { ...form.answers, [q.key]: e.target.value } })}>
              <option value="" disabled>Choose one</option>
              {q.options.map((o) => <option key={o}>{o}</option>)}
            </select>
          </label>
        ))}
        <p className="muted">Pick up to 5 interests.</p>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          {quiz.interests.map((i) => (
            <button key={i} className="pill" aria-pressed={form.interests.includes(i)} style={form.interests.includes(i) ? { background: "var(--mint)" } : undefined} onClick={() => toggle(i)}>{i}</button>
          ))}
        </div>
        {err && <p className="err" role="alert">{err}</p>}
        <button className="btn" onClick={save}>Save my vibe</button>
      </main>
    );

  return (
    <main>
      <div className="chat-head"><h2>Discover</h2><button className="pill" onClick={() => setQuiz({ ...quiz, mine: null })}>Edit my vibe</button></div>
      {note && <p className="ok">{note}</p>}
      {err && <p className="err" role="alert">{err}</p>}
      {list?.length === 0 && <p className="muted">No one new right now. Check back soon.</p>}
      {list?.map((x) => (
        <section key={x.id} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <p style={{ margin: 0 }}><b>{x.score}% vibe match</b>{x.shared.length > 0 && ` · You both like ${x.shared.join(", ")}`}</p>
          <ProfileCard p={x.profile} />
          <div className="row">
            <button className="btn alt" onClick={() => decide(x.id, "pass")}>Pass</button>
            <button className="btn" onClick={() => decide(x.id, "like")}>Like</button>
          </div>
          <select className="input" aria-label="Report" value="" onChange={(e) => report(x.id, e.target.value)}>
            <option value="">Report...</option>
            {["harassment", "fake", "inappropriate", "underage", "other"].map((r) => <option key={r}>{r}</option>)}
          </select>
        </section>
      ))}
    </main>
  );
}
