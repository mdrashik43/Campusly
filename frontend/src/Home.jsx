import { useEffect, useRef, useState } from "react";
import { api } from "./api";

export default function Home({ go }) {
  const [matches, setMatches] = useState([]);
  const [flipped, setFlipped] = useState(false);
  const deck = useRef(null);
  useEffect(() => { api("/matches/").then(setMatches).catch(() => {}); }, []);

  // Tilt follows mouse or finger. CSS variables avoid a React re-render per move.
  const tilt = (e) => {
    const el = deck.current, r = el.getBoundingClientRect();
    el.style.setProperty("--ry", `${((e.clientX - r.left) / r.width - 0.5) * 24}deg`);
    el.style.setProperty("--rx", `${(0.5 - (e.clientY - r.top) / r.height) * 18}deg`);
  };
  const rest = () => ["--rx", "--ry"].forEach((v) => deck.current.style.removeProperty(v));

  return (
    <main className="home3d">
      <section className="stage">
        <div className="deck" ref={deck} onPointerMove={tilt} onPointerLeave={rest} onPointerUp={rest} onPointerCancel={rest}>
          <div className="ghost g2" /><div className="ghost g1" />
          <button className={flipped ? "flip on" : "flip"} onClick={() => setFlipped(!flipped)} aria-pressed={flipped}>
            <span className="face front" aria-hidden={flipped}>
              <span className="who">?</span><b>Mystery student</b><small>Tap to flip</small>
            </span>
            <span className="face back" aria-hidden={!flipped}>
              <b>How it works</b>
              <span>1. Read the clues</span><span>2. Guess the vibe</span><span>3. Reveal, then like or pass</span>
            </span>
          </button>
        </div>
        <button className="btn push" onClick={() => go("play")}>Play Guess Your Vibe</button>
      </section>
      <section className="side">
        <button className="tile mint" onClick={() => go("anon")}><b>Anonymous Chat</b>Talk first. Reveal only if you both want to.</button>
        <button className="tile blue" onClick={() => go("discover")}><b>Discover</b>See who shares your vibe.</button>
        <button className="tile orange" onClick={() => go("matches")}>
          <b>Your matches</b>
          {matches.length ? matches.slice(0, 3).map((m) => m.profile.display_name).join(", ") : "No matches yet. Play a round."}
        </button>
      </section>
    </main>
  );
}
