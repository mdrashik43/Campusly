import { useEffect, useState } from "react";
import { api } from "./api";

export default function AnonChat({ ProfileCard }) {
  const [state, setState] = useState({ status: "idle", room: null });
  const [text, setText] = useState("");
  const [err, setErr] = useState("");
  const { status, room } = state;

  const run = (fn) => fn().then(() => setErr("")).catch((e) => setErr(e.message));
  const show = (r) => setState({ status: "matched", room: r });
  const refresh = () => api("/anon/status/").then(setState);

  useEffect(() => { run(refresh); }, []);
  useEffect(() => {
    if (status === "idle" || (room && room.status !== "active")) return;
    const t = setInterval(() => (room ? api(`/anon/rooms/${room.id}/`).then(show) : refresh()).catch(() => {}), 3000);
    return () => clearInterval(t);
  }, [status, room?.id, room?.status]);

  const post = (path, body) => api(path, { method: "POST", body });
  const send = () => run(async () => {
    await post(`/anon/rooms/${room.id}/messages/`, { body: text });
    setText("");
    show(await api(`/anon/rooms/${room.id}/`));
  });
  const reset = () => setState({ status: "idle", room: null });
  const leave = () => run(async () => { await post(`/anon/rooms/${room.id}/leave/`); reset(); });
  const block = () => run(async () => { await post("/moderation/block/", { anon_room_id: room.id }); reset(); });
  const report = (reason) => reason && run(async () => {
    await post("/moderation/report/", { anon_room_id: room.id, reason });
    window.alert("Report sent. A copy of this chat was saved for moderators.");
  });

  return (
    <main>
      <h2>Anonymous Chat</h2>
      {err && <p className="err" role="alert">{err}</p>}
      {!room && status === "idle" && <>
        <p className="muted">Talk to a verified student. You only see each other's gender.</p>
        <button className="btn" onClick={() => run(async () => setState(await post("/anon/join/")))}>Find someone</button>
      </>}
      {!room && status === "waiting" && <>
        <p>Looking for someone...</p>
        <button className="btn" onClick={() => run(async () => { await post("/anon/cancel/"); reset(); })}>Cancel</button>
      </>}
      {room && <>
        <p><b>Stranger · {room.other_gender.replace("_", "-")}</b></p>
        <p className="muted">Contact details are blocked until you both reveal. Moderators can review reported chats.</p>
        {room.messages.map((m) => <p key={m.id} style={{ textAlign: m.mine ? "right" : "left" }}>{m.body}</p>)}
        {room.status === "active" && <>
          <input className="input" value={text} maxLength={1000} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && text.trim() && send()} />
          <button className="btn" disabled={!text.trim()} onClick={send}>Send</button>
          {room.they_want_reveal && !room.i_want_reveal && <p>They want to reveal profiles.</p>}
          <button className="btn" onClick={() => run(async () => show(await post(`/anon/rooms/${room.id}/reveal/`, { agree: !room.i_want_reveal })))}>
            {room.i_want_reveal ? "Cancel reveal request" : "Reveal profile"}
          </button>
          <button className="btn" onClick={leave}>Leave</button>
        </>}
        {room.status === "ended" && <><p>This chat has ended.</p><button className="btn" onClick={reset}>Back</button></>}
        {room.status === "revealed" && <>
          <p>It's a match! Continue in Matches.</p>
          {room.profile && <ProfileCard p={room.profile} />}
          <button className="btn" onClick={reset}>Back</button>
        </>}
        <button className="btn" onClick={block}>Block</button>
        <select className="input" value="" onChange={(e) => report(e.target.value)}>
          <option value="">Report...</option>
          {["harassment", "fake", "inappropriate", "underage", "other"].map((r) => <option key={r}>{r}</option>)}
        </select>
      </>}
    </main>
  );
}
