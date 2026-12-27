import { useEffect, useRef, useState } from "react";
import photo from "./assets/night-wide.jpg";
import "./landing.css";

const HEART = "M50 88C20 66 6 50 6 31 6 17 17 8 29 8c9 0 17 5 21 13 4-8 12-13 21-13 12 0 23 9 23 23 0 19-14 35-44 57Z";
const WORDS = ["Coffee after class", "Late night study", "Football", "Photography", "Road trips", "Gaming", "Live music", "Book swaps"];
const CLUES = ["I always carry a chess set.", "My playlist is 80% rain sounds.", "I know every tea stall near campus."];
const STEPS = [
  ["Verify", "Sign up with your university email. 18 and over only."],
  ["Play or chat", "Get to know someone before names and photos."],
  ["Match", "It only happens when you both say yes."],
];

export default function Landing({ children }) {
  const root = useRef(null);
  const [open, setOpen] = useState(1);
  useEffect(() => {
    const seen = new IntersectionObserver((list) => list.forEach((e) => e.isIntersecting && e.target.classList.add("in")), { threshold: 0.2 });
    root.current.querySelectorAll(".rv").forEach((el) => seen.observe(el));
    return () => seen.disconnect();
  }, []);
  const move = (e) => {
    const s = root.current.style;
    s.setProperty("--mx", (e.clientX / innerWidth - 0.5).toFixed(3));
    s.setProperty("--my", (e.clientY / innerHeight - 0.5).toFixed(3));
  };
  return (
    <div className="app landing" ref={root} onPointerMove={move}>
      <header className="top"><span className="brand">Campusly</span><a className="pill" href="#join">Log in or join</a></header>
      <section className="x-hero">
        <svg className="x-heart" viewBox="0 0 100 96" aria-hidden="true">
          <defs><linearGradient id="hg" x2="1" y2="1"><stop stopColor="#3B7BFF" /><stop offset=".5" stopColor="#8B4DFF" /><stop offset="1" stopColor="#FF3D9A" /></linearGradient></defs>
          <path d={HEART} fill="url(#hg)" />
        </svg>
        <h1>{"Find your people on campus".split(" ").map((w, i) => <span key={i}><span style={{ animationDelay: `${i * 0.12}s` }}>{w}</span> </span>)}</h1>
        <p>Friendship and dating for university students. Start with a conversation, not a photo.</p>
        <a className="btn" href="#try">Try a clue</a>
      </section>
      <div className="x-tape" aria-hidden="true"><div>{[...WORDS, ...WORDS].map((w, i) => <span key={i}>{w} ♥</span>)}</div></div>
      <section className="x-try rv" id="try">
        <h2>Who would you like to meet?</h2>
        <p>Tap the clues. These are examples, not real students.</p>
        <div className="x-cards">{CLUES.map((c, i) => (
          <button key={c} className={open & (1 << i) ? "on" : ""} style={{ "--i": i }} onClick={() => setOpen(open ^ (1 << i))} aria-pressed={!!(open & (1 << i))}>
            <span>{open & (1 << i) ? c : `Clue ${i + 1}`}</span>
          </button>
        ))}</div>
      </section>
      <section className="x-steps">{STEPS.map(([t, d], i) => (
        <article className="rv" key={t} style={{ "--i": i }}><h2>{t}</h2><p>{d}</p></article>
      ))}</section>
      <img className="campus rv" src={photo} alt="University campus building lit up at night" />
      <section className="x-join rv">
        <div><h2>Your campus is waiting.</h2><p>Block or report anyone. Phone numbers and social handles stay filtered in anonymous chat until you both reveal.</p></div>
        <div className="auth" id="join">{children}</div>
      </section>
      <footer>Campusly is for students aged 18 and over.</footer>
    </div>
  );
}
