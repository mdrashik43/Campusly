from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

User = settings.AUTH_USER_MODEL


class AnonRoom(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        REVEALED = "revealed", "Revealed (matched)"
        ENDED = "ended", "Ended"

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    ended_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    match = models.ForeignKey("matching.Match", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


class AnonParticipant(models.Model):
    room = models.ForeignKey(AnonRoom, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="anon_seats")
    wants_reveal = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["room", "user"], name="one_seat_per_user_per_room"),
            models.UniqueConstraint(fields=["user"], condition=Q(is_active=True), name="one_active_anon_room_per_user"),
        ]


class AnonMessage(models.Model):
    room = models.ForeignKey(AnonRoom, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    body = models.CharField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)


class AnonQueueEntry(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="anon_queue")
    joined_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(default=timezone.now)
