"""Run once next to manage.py: python apply_match.py
If any expected line is missing, nothing is changed."""
import sys

files = {}


def sub(path, old, new):
    if path not in files:
        with open(path, encoding="utf-8") as f:
            files[path] = f.read()
    if old not in files[path]:
        sys.exit(f"STOPPED, nothing changed. Expected text not found in {path}:\n{old}")
    files[path] = files[path].replace(old, new, 1)


with open("dateproject/settings.py", encoding="utf-8") as f:
    if '"vibes"' in f.read():
        sys.exit("Already applied. Nothing to do.")

sub("dateproject/settings.py", '"anon_chat",', '"anon_chat",\n    "vibes",')
sub("dateproject/urls.py", 'path("api/anon/"', 'path("api/vibes/", include("vibes.urls")),\n    path("api/anon/"')
p = "frontend/src/App.jsx"
sub(p, 'import Home from "./Home";', 'import Home from "./Home";\nimport Discover from "./Discover";')
sub(p, '{view === "discover" && <main className="center"><h2>Discover</h2><p className="muted">Coming soon: people who share your interests.</p></main>}',
    '{view === "discover" && <Discover ProfileCard={ProfileCard} />}')

for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Done. Now run: python manage.py migrate")
