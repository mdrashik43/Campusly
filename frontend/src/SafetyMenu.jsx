import { useState } from "react";
import { api } from "./api";

export default function SafetyMenu({ matchId, onBlocked }) {
  const [msg, setMsg] = useState("");
  const post = (path, body) => api(path, { method: "POST", body });

  const block = () => window.confirm("Block this person? The chat will close.") &&
    post("/moderation/block/", { match_id: matchId }).then(onBlocked).catch((e) => setMsg(e.message));
  const report = (reason) => reason &&
    post("/moderation/report/", { match_id: matchId, reason })
      .then(() => setMsg("Report sent. A copy of this chat was saved for moderators."))
      .catch((e) => setMsg(e.message));

  return (
    <>
      <div className="row">
        <button type="button" className="btn alt small" onClick={block}>Block</button>
        <select className="input" aria-label="Report" value="" onChange={(e) => report(e.target.value)}>
          <option value="">Report...</option>
          {["harassment", "fake", "inappropriate", "underage", "other"].map((r) => <option key={r}>{r}</option>)}
        </select>
      </div>
      {msg && <p className="muted notice" role="status">{msg}</p>}
    </>
  );
}
