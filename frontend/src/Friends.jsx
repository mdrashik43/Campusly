import "./friends.css";

const INTERESTS = ["☕ Coffee", "🎵 Music", "📚 Study", "⚽ Sports", "🎮 Games", "✈️ Travel"];

export default function Friends() {
  return (
    <div className="friends" role="img" aria-label="Two friends surrounded by shared interests">
      <div className="ring3d" aria-hidden="true">
        {INTERESTS.map((t, i) => <span key={t} style={{ "--i": i }}>{t}</span>)}
      </div>
      <div className="pal a" aria-hidden="true"><i /><b /></div>
      <div className="pal b" aria-hidden="true"><i /><b /></div>
      <em aria-hidden="true">💜</em>
    </div>
  );
}
