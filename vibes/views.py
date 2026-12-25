from django.db import transaction
from django.db.models import Q
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsUniversityVerified
from anon_chat.models import AnonParticipant
from chat.models import Conversation
from matching.models import Match, Swipe
from moderation.models import Block, Report
from mystery_game.models import GameSession
from notifications.models import Notification
from profiles.models import Profile
from profiles.public import public_profile

from .models import VibeAnswers
from .quiz import INTERESTS, QUESTIONS, score


class QuizView(APIView):
    permission_classes = [IsUniversityVerified]

    def get(self, request):
        mine = VibeAnswers.objects.filter(user=request.user).first()
        return Response({
            "questions": [{"key": k, "text": t, "options": o} for k, t, o in QUESTIONS],
            "interests": INTERESTS,
            "mine": {"answers": mine.answers, "interests": mine.interests} if mine else None,
        })

    def post(self, request):
        answers, interests = request.data.get("answers"), request.data.get("interests")
        valid_answers = isinstance(answers, dict) and set(answers) == {k for k, _, _ in QUESTIONS} and all(
            answers[k] in options for k, _, options in QUESTIONS
        )
        valid_interests = isinstance(interests, list) and 1 <= len(interests) <= 5 and all(i in INTERESTS for i in interests)
        if not (valid_answers and valid_interests):
            return Response({"detail": "Answer every question and pick 1 to 5 interests."}, status=400)
        VibeAnswers.objects.update_or_create(
            user=request.user, defaults={"answers": answers, "interests": sorted(set(interests))}
        )
        return Response({"saved": True})


def candidates(me):
    """Discoverable, verified students this user may see and has not decided on.
    All filtering happens in the database, so the cost does not grow per student."""
    mine = Profile.objects.get(user=me)
    if not me.university_id:
        return VibeAnswers.objects.none()
    scope = Q(user__university_id=me.university_id)
    if mine.visibility == "all_universities":
        scope |= Q(user__profile__visibility="all_universities", user__university__isnull=False)
    rooms = AnonParticipant.objects.filter(user=me, is_active=True).values("room_id")
    qs = (
        VibeAnswers.objects.filter(
            scope, user__is_active=True, user__is_university_verified=True, user__profile__is_discoverable=True
        )
        .exclude(user=me)
        .exclude(user_id__in=Swipe.objects.filter(actor=me).values("target_id"))
        .exclude(user_id__in=Block.objects.filter(blocker=me).values("blocked_id"))
        .exclude(user_id__in=Block.objects.filter(blocked=me).values("blocker_id"))
        # never name someone who is currently anonymous to this user
        .exclude(user_id__in=GameSession.objects.filter(player=me, status="active").values("mystery_user_id"))
        .exclude(user_id__in=AnonParticipant.objects.filter(room_id__in=rooms).values("user_id"))
        .exclude(user_id__in=Match.objects.filter(user_a=me).values("user_b_id"))
        .exclude(user_id__in=Match.objects.filter(user_b=me).values("user_a_id"))
    )
    opposite = {"dating": "friendship", "friendship": "dating"}.get(mine.looking_for)
    return qs.exclude(user__profile__looking_for=opposite) if opposite else qs


def _ready(user):
    profile = Profile.objects.filter(user=user, is_discoverable=True).first()
    mine = VibeAnswers.objects.filter(user=user).first()
    return mine if profile else None


class DiscoverView(APIView):
    permission_classes = [IsUniversityVerified]

    def get(self, request):
        mine = _ready(request.user)
        if mine is None:
            return Response({"detail": "Answer the vibe questions and turn on 'Let other students find me'."}, status=403)
        # score on three small columns, then load full profiles for the best 20 only
        light = candidates(request.user).only("id", "answers", "interests")
        scores = {v.pk: score(mine, v) for v in light.iterator(chunk_size=2000)}
        best = sorted(scores, key=scores.get, reverse=True)[:20]
        rows = VibeAnswers.objects.select_related("user__profile", "user__university").prefetch_related(
            "user__profile__photos"
        ).in_bulk(best)
        return Response([
            {
                "id": rows[i].user.profile.pk,
                "score": scores[i],
                "shared": sorted(set(mine.interests) & set(rows[i].interests)),
                "profile": {**public_profile(rows[i].user.profile), "photos": []},
            }
            for i in best
        ])

    @transaction.atomic
    def post(self, request):
        me, action = request.user, request.data.get("action")
        if _ready(me) is None or action not in ("like", "pass"):
            return Response({"detail": "Not allowed."}, status=400)
        wanted = request.data.get("id")
        found = None
        if isinstance(wanted, int):
            found = candidates(me).filter(user__profile__pk=wanted).select_related("user__profile").first()
        target = found.user if found else None
        if target is None:
            return Response({"detail": "This student is no longer available."}, status=404)
        list(User.objects.select_for_update().filter(pk__in=[me.pk, target.pk]).order_by("pk"))
        Swipe.objects.get_or_create(actor=me, target=target, defaults={"action": action})
        if action != "like" or not Swipe.objects.filter(actor=target, target=me, action="like").exists():
            return Response({"matched": False})
        match, created = Match.create_for(me, target)
        Conversation.objects.get_or_create(match=match)
        if created:
            for who, other in ((me, target), (target, me)):
                Notification.objects.create(
                    user=who, kind=Notification.Kind.MATCH, title="It's a match!",
                    body=f"You and {other.profile.display_name} liked each other.",
                )
        return Response({"matched": True})


class ReportCardView(APIView):
    """Report a Discover card. The card also disappears for the reporter."""

    permission_classes = [IsUniversityVerified]

    @transaction.atomic
    def post(self, request):
        me, wanted, reason = request.user, request.data.get("id"), request.data.get("reason")
        if reason not in Report.Reason.values:
            return Response({"detail": "Choose a reason."}, status=400)
        found = None
        if _ready(me) and isinstance(wanted, int):
            found = candidates(me).filter(user__profile__pk=wanted).select_related("user__profile").first()
        if found is None:
            return Response({"detail": "This student is no longer available."}, status=404)
        profile = found.user.profile
        Report.objects.create(
            reporter=me,
            reported_user=found.user,
            reason=reason,
            evidence=f"Discover card\nName: {profile.display_name}\nBio: {profile.bio}",
        )
        Swipe.objects.get_or_create(actor=me, target=found.user, defaults={"action": "pass"})
        return Response({"reported": True}, status=201)
