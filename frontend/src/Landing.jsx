import photo from "./assets/night-wide.jpg";

import Friends from "./Friends";

const STEPS = [
  ["Verify your university email", "Only students aged 18 and over can join."],
  ["Get to know someone first", "Play Guess Your Vibe or chat without names or photos."],
  ["Match only when you both say yes", "Nobody can message you unless you both choose it."],
];

export default function Landing({ children }) {
  return (
    <div className="app landing">
      <header className="top"><span className="brand">Campusly</span><a className="pill" href="#join">Log in or join</a></header>
      <section className="lead">
        <div>
          <h1>Meet people from your campus, at your own pace.</h1>
          <p>Friendship and dating for university students. Start with a conversation, not a photo.</p>
        </div>
        <div className="auth" id="join">{children}</div>
      </section>
      <Friends />
      <img className="campus" src={photo} alt="University campus building lit up at night" />
      <section className="how">
        <h2>How it works</h2>
        <ol>{STEPS.map(([t, d]) => <li key={t}><b>{t}</b><span>{d}</span></li>)}</ol>
      </section>
      <section className="safe">
        <h2>Built to feel safe</h2>
        <p>Block or report anyone. In anonymous chat, phone numbers and social handles are filtered until you both reveal.</p>
      </section>
      <footer>Campusly is for students aged 18 and over.</footer>
    </div>
  );
}
