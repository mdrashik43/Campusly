from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from chat.models import Conversation
from matching.models import Match
from moderation.models import Block
from notifications.models import Notification
from profiles.models import Profile
from profiles.public import public_profile
from profiles.visibility import university_allows

from .filters import find_contact_info
from .models import AnonMessage, AnonParticipant, AnonQueueEntry, AnonRoom

CONTACT_REFUSED = "Contact details (phone, email, links, social IDs) can't be shared until you both reveal your profiles."


class AnonError(Exception):
    def __init__(self, detail, status=400):
        super().__init__(detail)
        self.detail, self.status = detail, status


def _profile(user):
    return Profile.objects.filter(user=user).first()


def _blocked(a, b):
    return Block.objects.filter(Q(blocker=a, blocked=b) | Q(blocker=b, blocked=a)).exists()


def _already_met(a, b):
    return (
        AnonParticipant.objects.filter(user=b, room__participants__user=a).exists()
        or Match.objects.filter(Q(user_a=a, user_b=b) | Q(user_a=b, user_b=a)).exists()
    )


def compatible(a, b):
    pa, pb = _profile(a), _profile(b)
    if not (pa and pb and pa.consent_anon_chat and pb.consent_anon_chat):
        return False
    if not (b.is_active and b.is_university_verified):
        return False
    if pa.anon_chat_with not in ("any", pb.gender) or pb.anon_chat_with not in ("any", pa.gender):
        return False
    return university_allows(a, b) and not _blocked(a, b) and not _already_met(a, b)


def active_room(user):
    seat = AnonParticipant.objects.filter(user=user, is_active=True).select_related("room").first()
    return seat.room if seat else None


def _try_pair(user):
    cutoff = timezone.now() - timedelta(minutes=settings.ANON_QUEUE_MAX_AGE_MINUTES)
    AnonQueueEntry.objects.filter(joined_at__lt=cutoff).delete()
    waiting = (
        AnonQueueEntry.objects.exclude(user=user)
        .filter(last_seen__gte=timezone.now() - timedelta(seconds=20))
        .select_for_update(skip_locked=True, of=("self",))
        .select_related("user")
        .order_by("joined_at")[:200]
    )
    for entry in waiting:
        other = entry.user
        if not compatible(user, other):
            continue
        list(User.objects.select_for_update().filter(pk__in=[user.pk, other.pk]).order_by("pk"))
        if active_room(user) or active_room(other):
            continue
        try:
            with transaction.atomic():
                room = AnonRoom.objects.create()
                AnonParticipant.objects.create(room=room, user=user)
                AnonParticipant.objects.create(room=room, user=other)
        except IntegrityError:
            continue
        AnonQueueEntry.objects.filter(user__in=[user, other]).delete()
        return room
    return None


@transaction.atomic
def join(user):
    profile = _profile(user)
    if profile is None or not profile.consent_anon_chat:
        raise AnonError("Turn on Anonymous Chat in your profile first.", 403)
    room = active_room(user)
    if room:
        return "matched", room
    since = timezone.now() - timedelta(hours=24)
    if AnonParticipant.objects.filter(user=user, room__created_at__gte=since).count() >= settings.ANON_DAILY_ROOM_LIMIT:
        raise AnonError("You have reached today's limit. Come back tomorrow.", 429)
    AnonQueueEntry.objects.update_or_create(user=user, defaults={"last_seen": timezone.now()})
    room = _try_pair(user)
    return ("matched", room) if room else ("waiting", None)


@transaction.atomic
def status(user):
    room = active_room(user)
    if room:
        return "matched", room
    if AnonQueueEntry.objects.filter(user=user).update(last_seen=timezone.now()):
        room = _try_pair(user)
        if room:
            return "matched", room
        if AnonQueueEntry.objects.filter(user=user).exists():
            return "waiting", None
    return "idle", None


def _other_seat(room, user):
    return room.participants.exclude(user=user).select_related("user__profile", "user__university").first()


def state(room, user):
    """The other student is only a gender until both reveal."""
    me, other = room.participants.get(user=user), _other_seat(room, user)
    if other is None:  # their account was deleted
        if room.status == AnonRoom.Status.ACTIVE:
            _close(room)
        profile = None
    else:
        profile = _profile(other.user)
    data = {
        "id": room.pk,
        "status": room.status if other else AnonRoom.Status.ENDED,
        "other_gender": profile.gender if profile else "",
        "i_want_reveal": me.wants_reveal,
        "they_want_reveal": bool(other and other.wants_reveal),
        "messages": [
            {"id": m.pk, "body": m.body, "mine": m.sender_id == user.pk}
            for m in list(room.messages.order_by("-id")[:200])[::-1]
        ],
    }
    if profile and other.user.is_active and room.status == AnonRoom.Status.REVEALED and room.match and room.match.is_active and not _blocked(user, other.user):
        data["profile"] = public_profile(profile)
    return data


def send_message(room, user, body):
    if room.status != AnonRoom.Status.ACTIVE:
        raise AnonError("This chat is over.", 409)
    body = body.strip() if isinstance(body, str) else ""
    if not body or len(body) > 1000:
        raise AnonError("Write a message (up to 1000 characters).")
    if find_contact_info(body):
        raise AnonError(CONTACT_REFUSED)  # never stored or delivered
    return AnonMessage.objects.create(room=room, sender=user, body=body)


def _close(room, by=None, status=AnonRoom.Status.ENDED):
    room.status, room.ended_at, room.ended_by = status, timezone.now(), by
    room.save(update_fields=["status", "ended_at", "ended_by"])
    room.participants.update(is_active=False)


def leave(room, user):
    if room.status == AnonRoom.Status.ACTIVE:
        _close(room, by=user)


def end_rooms_between(a, b):
    for seat in AnonParticipant.objects.filter(user=a, is_active=True, room__participants__user=b).select_related("room"):
        _close(seat.room, by=a)
    AnonQueueEntry.objects.filter(user=a).delete()


def reveal(room, user, agree):
    """Returns False if the other student is no longer available."""
    if room.status != AnonRoom.Status.ACTIVE:
        raise AnonError("This chat is over.", 409)
    room.participants.filter(user=user).update(wants_reveal=agree)
    other = _other_seat(room, user)
    if other is None:
        _close(room)
        return False
    if not (agree and other.wants_reveal):
        return True
    b = other.user
    list(User.objects.select_for_update().filter(pk__in=[user.pk, b.pk]).order_by("pk"))
    if not (b.is_active and b.is_university_verified) or _blocked(user, b):
        _close(room, by=user)
        return False
    match, created = Match.create_for(user, b)
    if not match.is_active:  # never silently revive an unmatched pair
        _close(room, by=user)
        return False
    Conversation.objects.get_or_create(match=match)
    room.match = match
    room.save(update_fields=["match"])
    _close(room, status=AnonRoom.Status.REVEALED)
    if created:
        for who, them in ((user, b), (b, user)):
            Notification.objects.create(
                user=who, kind=Notification.Kind.MATCH, title="It's a match!",
                body=f"You and {them.profile.display_name} revealed your profiles.",
            )
    return True


def evidence_snapshot(room_id, reporter):
    msgs = AnonMessage.objects.filter(room_id=room_id).order_by("-id")[:200]
    return "\n".join(
        f"[{m.created_at:%Y-%m-%d %H:%M}] {'reporter' if m.sender_id == reporter.pk else 'reported'}: {m.body}"
        for m in list(msgs)[::-1]
    )
