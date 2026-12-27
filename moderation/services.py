from django.utils import timezone
from django.db.models import Q

from matching.models import Match
from mystery_game.models import GameSession

from .models import Block


def resolve_target(user, session_id=None, match_id=None, anon_room_id=None):
    """Identities are hidden in the game, so reports/blocks refer to a session
    or match the caller is part of. Anything else returns None (404)."""
    if anon_room_id is not None:
        from anon_chat.models import AnonParticipant

        if not AnonParticipant.objects.filter(user=user, room_id=anon_room_id).exists():
            return None
        theirs = AnonParticipant.objects.filter(room_id=anon_room_id).exclude(user=user).first()
        return theirs.user if theirs else None
    if session_id is not None:
        s = GameSession.objects.filter(pk=session_id, player=user).select_related("mystery_user").first()
        return s.mystery_user if s else None
    m = Match.objects.filter(Q(user_a=user) | Q(user_b=user), pk=match_id).first()
    if m is None:
        return None
    return m.user_b if m.user_a_id == user.pk else m.user_a


def block_user(blocker, target):
    Block.objects.get_or_create(blocker=blocker, blocked=target)
    pair = Q(user_a=blocker, user_b=target) | Q(user_a=target, user_b=blocker)
    Match.objects.filter(pair).update(is_active=False)
    sess = Q(player=blocker, mystery_user=target) | Q(player=target, mystery_user=blocker)
    GameSession.objects.filter(sess, status__in=["active", "revealed"]).update(status="abandoned")
    from anon_chat.services import end_rooms_between

    end_rooms_between(blocker, target)


def suspend(user):
    """Sign the student out and remove them from chat and the game. Staff are never suspended here."""
    from django.db.models import Q
    from rest_framework.authtoken.models import Token

    from anon_chat.models import AnonParticipant, AnonQueueEntry, AnonRoom
    from mystery_game.models import GameSession

    if user.is_staff or user.is_superuser:
        return False
    user.is_active = False
    user.save(update_fields=["is_active"])
    Token.objects.filter(user=user).delete()
    AnonQueueEntry.objects.filter(user=user).delete()
    rooms = list(AnonParticipant.objects.filter(user=user, is_active=True).values_list("room_id", flat=True))
    AnonRoom.objects.filter(pk__in=rooms).update(status=AnonRoom.Status.ENDED, ended_at=timezone.now())
    AnonParticipant.objects.filter(room_id__in=rooms).update(is_active=False)
    GameSession.objects.filter(Q(mystery_user=user) | Q(player=user), status__in=["active", "revealed"]).update(
        status=GameSession.Status.ABANDONED
    )
    return True
