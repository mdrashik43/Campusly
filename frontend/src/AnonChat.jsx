import { useEffect, useRef, useState } from "react";
import { api } from "./api";

export default function AnonChat({ ProfileCard }) {
  const [state, setState] = useState({ status: "idle", room: null });
  const [text, setText] = useState("");
  const [err, setErr] = useState("");
  const [note, setNote] = useState("");
  const list = useRef(null);
  const { status, room } = state;

  const run = (fn) => { setNote(""); return fn().then(() => setErr("")).catch((e) => setErr(e.message)); };
  const post = (path, body) => api(path, { method: "POST", body });
  const show = (r) => setState({ status: "matched", room: r });
  const refresh = () => api("/anon/status/").then(setState);
  const reset = () => setState({ status: "idle", room: null });

  useEffect(() => { run(refresh); }, []);
  useEffect(() => {
    if (status === "idle" || (room && room.status !== "active")) return;
    const t = setInterval(() => (room && document.hidden) || (room ? api(`/anon/rooms/${room.id}/`).then(show) : refresh()).catch(() => {}), 3000);
    return () => clearInterval(t);
  }, [status, room?.id, room?.status]);
  useEffect(() => { if (list.current) list.current.scrollTop = list.current.scrollHeight; }, [room?.messages.length]);

  const send = (e) => {
    e.preventDefault();
    if (text.trim()) run(async () => {
      await post(`/anon/rooms/${room.id}/messages/`, { body: text });
      setText("");
      show(await api(`/anon/rooms/${room.id}/`));
    });
  };
  const act = (path, question) => window.confirm(question) && run(async () => {
    await post(path, path.startsWith("/moderation") ? { anon_room_id: room.id } : undefined);
    reset();
  });
  const report = (reason) => reason && run(async () => {
    await post("/moderation/report/", { anon_room_id: room.id, reason });
    setNote("Report sent. A copy of this chat was saved for moderators.");
  });

  if (!room)
    return (
      <main className="center">
        <h2>Anonymous Chat</h2>
        {err && <p className="err" role="alert">{err}</p>}
        {status === "waiting" ? <>
          <p>Looking for someone...</p>
          <button className="btn alt" onClick={() => run(async () => { await post("/anon/cancel/"); reset(); })}>Cancel</button>
        </> : <>
          <p className="muted">You only see each other's gender until you both reveal.</p>
          <button className="btn" onClick={() => run(async () => setState(await post("/anon/join/")))}>Find someone</button>
        </>}
      </main>
    );

  return (
    <main>
      <div className="chat-head">
        <h2>Stranger · {room.other_gender.replace("_", "-")}</h2>
        <details key={room.id}>
          <summary className="pill">Options</summary>
          <div className="card menu">
            {room.status === "active" && <button className="btn alt small" onClick={() => act(`/anon/rooms/${room.id}/leave/`, "Leave this chat? You won't be paired with this person again.")}>Leave</button>}
            <button className="btn alt small" onClick={() => act("/moderation/block/", "Block this person?")}>Block</button>
            <select className="input" value="" onChange={(e) => report(e.target.value)}>
              <option value="">Report...</option>
              {["harassment", "fake", "inappropriate", "underage", "other"].map((r) => <option key={r}>{r}</option>)}
            </select>
          </div>
        </details>
      </div>
      <p className="muted notice">Contact details are blocked until you both reveal.</p>
      {note && <p className="ok">{note}</p>}
      <div className="msgs" ref={list}>
        {room.messages.map((m) => <div key={m.id} className={m.mine ? "bubble mine" : "bubble"}>{m.body}</div>)}
      </div>
      {err && <p className="err" role="alert">{err}</p>}
      {room.status === "active" && <>
        {room.they_want_reveal && !room.i_want_reveal && <p className="ok">They want to reveal profiles.</p>}
        <button className="btn alt small" onClick={() => run(async () => show(await post(`/anon/rooms/${room.id}/reveal/`, { agree: !room.i_want_reveal })))}>
          {room.i_want_reveal ? "Cancel reveal request" : "Reveal profile"}
        </button>
        <form className="composer" onSubmit={send}>
          <input className="input" aria-label="Message" placeholder="Write a message" value={text} maxLength={1000} onChange={(e) => setText(e.target.value)} />
          <button className="btn" disabled={!text.trim()}>Send</button>
        </form>
      </>}
      {room.status === "ended" && <><p>This chat has ended.</p><button className="btn" onClick={() => run(async () => setState(await post("/anon/join/")))}>Find someone</button></>}
      {room.status === "revealed" && <>
        <p><b>It's a match!</b> Continue in Matches.</p>
        {room.profile && <ProfileCard p={room.profile} />}
        <button className="btn" onClick={reset}>Back</button>
      </>}
    </main>
  );
}
