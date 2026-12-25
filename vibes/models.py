from django.conf import settings
from django.db import models


class VibeAnswers(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vibe")
    answers = models.JSONField()
    interests = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)
