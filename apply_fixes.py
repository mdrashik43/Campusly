"""Run once next to manage.py: python apply_fixes.py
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


with open("anon_chat/models.py", encoding="utf-8") as f:
    if "last_seen" in f.read():
        sys.exit("Already applied. Nothing to do.")

sub("anon_chat/models.py", "    joined_at = models.DateTimeField(auto_now_add=True)",
    "    joined_at = models.DateTimeField(auto_now_add=True)\n    last_seen = models.DateTimeField(default=timezone.now)")
sub("anon_chat/models.py", "from django.db.models import Q", "from django.db.models import Q\nfrom django.utils import timezone")

p = "anon_chat/services.py"
# only pair with someone whose screen is still asking (it asks every 3 seconds)
sub(p, "AnonQueueEntry.objects.exclude(user=user)\n",
    "AnonQueueEntry.objects.exclude(user=user)\n        .filter(last_seen__gte=timezone.now() - timedelta(seconds=20))\n")
sub(p, "    AnonQueueEntry.objects.get_or_create(user=user)\n",
    '    AnonQueueEntry.objects.update_or_create(user=user, defaults={"last_seen": timezone.now()})\n')
sub(p, "    if AnonQueueEntry.objects.filter(user=user).exists():\n        room = _try_pair(user)",
    "    if AnonQueueEntry.objects.filter(user=user).update(last_seen=timezone.now()):\n        room = _try_pair(user)")

p = "frontend/src/App.jsx"
sub(p, 'maxHeight: 300, objectFit: "cover"', 'maxHeight: 460, objectFit: "contain"')
sub(p, '[p.department, p.batch].filter(Boolean)', '[p.university, p.department, p.batch].filter(Boolean)')

for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Done. Now run: python manage.py migrate")
