"""Rename the app. Put this next to manage.py.
    python rename_app.py Camusly
To switch again:  python rename_app.py MeetMate Camusly
Only the visible name changes. Database, folders and email links stay as they are."""
import os
import sys

SKIP = {"env", "venv", ".venv", ".git", "node_modules", "dist", "migrations", "__pycache__", "private_media", "media"}
TYPES = (".py", ".jsx", ".js", ".html", ".css", ".md", ".env", ".example", ".json")

if len(sys.argv) not in (2, 3):
    sys.exit("Usage: python rename_app.py NewName [OldName]")
new = sys.argv[1]
old = sys.argv[2] if len(sys.argv) == 3 else "Vibe Match"
if not new.replace(" ", "").isalnum():
    sys.exit("Use only letters, numbers and spaces in the name.")
if not os.path.exists("manage.py"):
    sys.exit("Run this in the folder that has manage.py.")

changed = 0
for root, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for name in files:
        if name == os.path.basename(__file__) or name.startswith("apply_") or not name.endswith(TYPES):
            continue
        path = os.path.join(root, name)
        try:
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
        except UnicodeDecodeError:
            print("skipped (not UTF-8):", path)
            continue
        if old in text:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text.replace(old, new))
            print("changed:", path)
            changed += 1

print(f"Done. {changed} file(s) changed from '{old}' to '{new}'.")
