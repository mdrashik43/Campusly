import { useEffect, useState } from "react";
import dayPhoto from "./assets/day.jpg";
import nightPhoto from "./assets/night.jpg";
import nightWide from "./assets/night-wide.jpg";
import "./sky.css";

const load = () => {
  try {
    const saved = localStorage.getItem("vm_theme");
    if (saved) return saved === "night";
  } catch {}
  return matchMedia("(prefers-color-scheme: dark)").matches;
};

export default function Sky() {
  const [night, setNight] = useState(load);
  useEffect(() => {
    document.documentElement.dataset.theme = night ? "night" : "day";
    try { localStorage.setItem("vm_theme", night ? "night" : "day"); } catch {}
  }, [night]);

  return (
    <>
      <div className="sky" aria-hidden="true">
        <div className="sky-night" />
        <div className="stars">{Array.from({ length: 40 }, (_, i) => <i key={i} style={{ left: `${(i * 37) % 100}%`, top: `${(i * 23) % 55}%`, animationDelay: `${(i % 7) * 0.4}s` }} />)}</div>
        <div className="sun" />
        <div className="moon" />
        <div className="cloud c1" /><div className="cloud c2" />
        <img className="photo day" src={dayPhoto} alt="" />
        <picture>
          <source media="(min-width: 700px)" srcSet={nightWide} />
          <img className="photo night" src={nightPhoto} alt="" />
        </picture>
        <div className="veil" />
      </div>
      <button className="mode" onClick={() => setNight(!night)} aria-label={night ? "Switch to day" : "Switch to night"}>
        {night ? "☀️" : "🌙"}
      </button>
    </>
  );
}
