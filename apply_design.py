"""Run once next to manage.py: python apply_design.py
If any expected line is missing, App.jsx is not changed."""
import sys

PATH = "frontend/src/App.jsx"
with open(PATH, encoding="utf-8") as f:
    text = f.read()
if 'from "./Home"' in text:
    sys.exit("Already applied. Nothing to do.")


def sub(old, new):
    global text
    if old not in text:
        sys.exit(f"STOPPED, App.jsx not changed. Expected text not found:\n{old}")
    text = text.replace(old, new)


sub('import AnonChat from "./AnonChat";', 'import AnonChat from "./AnonChat";\nimport Home from "./Home";\nimport "./design.css";')
sub('useState("play")', 'useState("home")')
sub('isNew ? "profile" : "play"', 'isNew ? "profile" : "home"')
sub("UIU students · 18+", "University students · 18+")
sub('<span className="chip">{user.email}</span>', '''<div className="actions">
        <button className="pill" onClick={() => setView("alerts")}>{unread ? `Alerts (${unread})` : "Alerts"}</button>
        <button className="pill" onClick={logout}>Log out</button>
      </div>''')
sub('{view === "play" &&', '''{view === "home" && <Home go={setView} />}
      {view === "discover" && <main className="center"><h2>Discover</h2><p className="muted">Coming soon: people who share your interests.</p></main>}
      {view === "play" &&''')
sub('[["play", "Play"], ["anon", "Chat"], ["matches", "Matches"], ["alerts", unread ? `Alerts (${unread})` : "Alerts"], ["profile", "Profile"]]',
    '[["home", "Home"], ["discover", "Discover"], ["play", "Play"], ["matches", "Matches"], ["profile", "Profile"]]')
sub('        <button onClick={logout}>Log out</button>\n      </nav>', '      </nav>')

with open(PATH, "w", encoding="utf-8") as f:
    f.write(text)
print("Done. Refresh the browser.")
