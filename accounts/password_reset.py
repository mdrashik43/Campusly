"""Forgot-password flow. Links are single-use (they stop working once the
password changes) and expire after PASSWORD_RESET_TIMEOUT (3 days by default)."""
import logging

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import User

log = logging.getLogger(__name__)
SENT = "If an account exists for that email, we sent a reset link."
BAD_LINK = "This reset link is invalid or has expired. Ask for a new one."


class ResetThrottle(AnonRateThrottle):
    scope = "password_reset"
    rate = "10/hour"


class _Public(APIView):
    authentication_classes = []  # a stale login token must not block a reset
    permission_classes = [AllowAny]
    throttle_classes = [ResetThrottle]


class ForgotPasswordView(_Public):
    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={default_token_generator.make_token(user)}"
            try:
                send_mail(
                    "Reset your Vibe Match password",
                    f"Set a new password:\n{link}\n\nIf you did not ask for this, ignore this message.",
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                )
            except Exception:  # same answer either way, so accounts can't be probed
                log.exception("Could not send password reset email")
        return Response({"detail": SENT})


class ResetPasswordView(_Public):
    def post(self, request):
        try:
            pk = urlsafe_base64_decode(str(request.data.get("uid", ""))).decode()
            user = User.objects.get(pk=pk, is_active=True)
        except (ValueError, ValidationError, User.DoesNotExist):
            return Response({"detail": BAD_LINK}, status=400)
        if not default_token_generator.check_token(user, str(request.data.get("token", ""))):
            return Response({"detail": BAD_LINK}, status=400)
        password = str(request.data.get("password", ""))
        try:
            validate_password(password, user)
        except ValidationError as e:
            return Response({"detail": " ".join(e.messages)}, status=400)
        user.set_password(password)
        user.save(update_fields=["password"])
        Token.objects.filter(user=user).delete()  # sign out every device
        return Response({"detail": "Password changed. You can log in now."})
