"""Run once from the project folder (next to manage.py): python apply_anon_chat.py
Edits only the needed lines. If any expected line is missing, nothing is changed."""
import shutil
import sys

files = {}


def read(path):
    if path not in files:
        with open(path, encoding="utf-8") as f:
            files[path] = f.read()
    return files[path]


def sub(path, old, new):
    text = read(path)
    if old not in text:
        sys.exit(f"STOPPED, nothing changed. Expected text not found in {path}:\n{old}")
    files[path] = text.replace(old, new, 1)


if "anon_chat" in read("dateproject/settings.py"):
    sys.exit("Already applied. Nothing to do.")

p = "dateproject/settings.py"
sub(p, '"mystery_game",', '"mystery_game",\n    "anon_chat",')
sub(p, '"chat": "120/min"', '"chat": "120/min", "anon_join": "30/hour", "anon_chat": "60/min"')
files[p] += "\n\nANON_DAILY_ROOM_LIMIT = 30\nANON_QUEUE_MAX_AGE_MINUTES = 10\n"
sub("dateproject/urls.py", 'path("api/chat/"', 'path("api/anon/", include("anon_chat.urls")),\n    path("api/chat/"')

p = "profiles/models.py"
sub(p, "    visibility = models.CharField(", '''    consent_anon_chat = models.BooleanField(
        default=False, help_text="Explicit opt-in to be paired in Anonymous Chat."
    )
    anon_chat_with = models.CharField(
        max_length=12,
        choices=[("any", "Anyone"), *Gender.choices],
        default="any",
        help_text="Which gender this student is willing to chat with anonymously.",
    )
    visibility = models.CharField(''')
p = "profiles/serializers.py"
sub(p, '"visibility",', '"visibility", "consent_anon_chat", "anon_chat_with",')
sub(p, 'attrs.get("consent_mystery_game")', 'attrs.get("consent_mystery_game")\n            or attrs.get("consent_anon_chat")')

p = "moderation/models.py"
sub(p, '''default=Status.OPEN)
    created_at''', '''default=Status.OPEN)
    anon_room = models.ForeignKey(
        "anon_chat.AnonRoom", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    evidence = models.TextField(blank=True, help_text="Copy of the anonymous chat at report time.")
    created_at''')
p = "moderation/services.py"
sub(p, "def resolve_target(user, session_id=None, match_id=None):", "def resolve_target(user, session_id=None, match_id=None, anon_room_id=None):")
sub(p, "    if session_id is not None:", '''    if anon_room_id is not None:
        from anon_chat.models import AnonParticipant

        if not AnonParticipant.objects.filter(user=user, room_id=anon_room_id).exists():
            return None
        theirs = AnonParticipant.objects.filter(room_id=anon_room_id).exclude(user=user).first()
        return theirs.user if theirs else None
    if session_id is not None:''')
sub(p, 'update(status="abandoned")', '''update(status="abandoned")
    from anon_chat.services import end_rooms_between

    end_rooms_between(blocker, target)''')
p = "moderation/views.py"
sub(p, "    match_id = serializers.IntegerField(required=False)\n", "    match_id = serializers.IntegerField(required=False)\n    anon_room_id = serializers.IntegerField(required=False)\n")
sub(p, 'if ("session_id" in attrs) == ("match_id" in attrs):', 'if sum(k in attrs for k in ("session_id", "match_id", "anon_room_id")) != 1:')
sub(p, "Provide exactly one of session_id or match_id.", "Provide exactly one of session_id, match_id or anon_room_id.")
sub(p, 's.validated_data.get("match_id")\n', 's.validated_data.get("match_id"), s.validated_data.get("anon_room_id")\n')
sub(p, "        Report.objects.create(\n", '''        room_id = s.validated_data.get("anon_room_id")
        evidence = ""
        if room_id is not None:
            from anon_chat.services import evidence_snapshot

            evidence = evidence_snapshot(room_id, request.user)
        Report.objects.create(
            anon_room_id=room_id,
            evidence=evidence,
''')
sub("moderation/admin.py", 'list_filter = ["status", "reason"]', 'list_filter = ["status", "reason"]\n    readonly_fields = ["anon_room", "evidence"]')

p = "frontend/src/App.jsx"
sub(p, 'from "./api";', 'from "./api";\nimport AnonChat from "./AnonChat";')
sub(p, 'consent_mystery_game: false', 'consent_mystery_game: false, consent_anon_chat: false, anon_chat_with: "any"')
sub(p, "I agree to appear in Guess Your Vibe</label>\n", '''I agree to appear in Guess Your Vibe</label>
        <label className="check"><input type="checkbox" checked={f.consent_anon_chat} onChange={set("consent_anon_chat")} /> Join Anonymous Chat</label>
        <label>Chat with<select className="input" value={f.anon_chat_with} onChange={set("anon_chat_with")}>{["any", "female", "male", "non_binary", "other"].map((g) => <option key={g}>{g}</option>)}</select></label>
''')
sub(p, '{view === "matches" &&', '{view === "anon" && <AnonChat ProfileCard={ProfileCard} />}\n      {view === "matches" &&')
sub(p, '["play", "Play"], ', '["play", "Play"], ["anon", "Chat"], ')

shutil.copy("anon_chat/AnonChat.jsx", "frontend/src/AnonChat.jsx")
for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Done. Now run: python manage.py migrate")
