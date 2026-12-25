"""Run once next to manage.py: python apply_scale.py
Makes the browser ask the server less often. If a line is missing, nothing is changed."""
import sys

files = {}


def sub(path, old, new):
    if path not in files:
        with open(path, encoding="utf-8") as f:
            files[path] = f.read()
    if old not in files[path]:
        sys.exit(f"STOPPED, nothing changed. Expected text not found in {path}:\n{old}")
    files[path] = files[path].replace(old, new, 1)


p = "frontend/src/App.jsx"
with open(p, encoding="utf-8") as f:
    if "document.hidden" in f.read():
        sys.exit("Already applied. Nothing to do.")

# notifications: every 60s, and not at all while the tab is hidden
sub(p, "const t = setInterval(check, 30000);", "const t = setInterval(() => document.hidden || check(), 60000);")
# match chat: pause while hidden
sub(p, "const t = setInterval(poll, 4000);", "const t = setInterval(() => document.hidden || poll(), 4000);")
# anonymous chat: pause an open chat while hidden (waiting keeps going, so pairing still works)
sub("frontend/src/AnonChat.jsx",
    "const t = setInterval(() => (room ? api(`/anon/rooms/${room.id}/`).then(show) : refresh()).catch(() => {}), 3000);",
    "const t = setInterval(() => (room && document.hidden) || (room ? api(`/anon/rooms/${room.id}/`).then(show) : refresh()).catch(() => {}), 3000);")

for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Done.")
