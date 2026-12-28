import { useEffect, useState } from "react";
import { api } from "./api";
import photo from "./assets/night-wide.jpg";

import Friends from "./Friends";

export default function Home({ go }) {
  const [matches, setMatches] = useState([]);
  useEffect(() => { api("/matches/").then(setMatches).catch(() => {}); }, []);
  const rows = [
    ["anon", "Anonymous chat", "Talk first. Reveal only if you both want to."],
    ["discover", "Discover", "See who shares your vibe."],
    ["matches", "Your matches", matches.length ? matches.slice(0, 3).map((m) => m.profile.display_name).join(", ") : "No matches yet. Play a round."],
  ];
  return (
    <main className="home">
      <section className="feature" style={{ backgroundImage: `linear-gradient(180deg, rgba(16,13,48,.15), rgba(16,13,48,.92) 75%), url(${photo})` }}>
        <span className="feature-kicker">Mystery match</span>
        <h1>Guess Your Vibe</h1>
        <p>Read a few clues about a mystery student, make your guess, then decide.</p>
        <button className="btn" onClick={() => go("play")}>Start a round</button>
      </section>
      <Friends />
      <div className="list">{rows.map(([k, t, d]) => <button key={k} onClick={() => go(k)}><b>{t}</b><span>{d}</span></button>)}</div>
    </main>
  );
}
