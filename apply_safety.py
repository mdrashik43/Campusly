"""Run once next to manage.py: python apply_safety.py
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


p = "frontend/src/App.jsx"
with open(p, encoding="utf-8") as f:
    if "SafetyMenu" in f.read():
        sys.exit("Already applied. Nothing to do.")

sub(p, 'import Home from "./Home";', 'import Home from "./Home";\nimport SafetyMenu from "./SafetyMenu";')
sub(p, "<h2>{conv.profile.display_name}</h2>\n      </div>",
    "<h2>{conv.profile.display_name}</h2>\n      </div>\n      <SafetyMenu matchId={conv.match_id} onBlocked={onBack} />")
sub(p, "onClick={() => unmatch(c.match_id)}",
    'onClick={() => window.confirm(`Unmatch ${c.profile.display_name}? The chat will close.`) && unmatch(c.match_id)}')

sub("moderation/views.py", "            evidence = evidence_snapshot(room_id, request.user)\n",
    '''            evidence = evidence_snapshot(room_id, request.user)
        elif s.validated_data.get("match_id") is not None:
            from chat.models import Message

            msgs = Message.objects.filter(conversation__match_id=s.validated_data["match_id"]).order_by("-id")[:200]
            evidence = "\\n".join(
                f"[{m.created_at:%Y-%m-%d %H:%M}] {'reporter' if m.sender_id == request.user.pk else 'reported'}: {m.body}"
                for m in list(msgs)[::-1]
            )
''')
sub("moderation/models.py", "Copy of the anonymous chat at report time.", "Copy of the chat at report time.")

for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Done. Now run: python manage.py migrate")
