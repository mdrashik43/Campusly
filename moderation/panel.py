"""API for the Campusly admin page. Staff only: every view checks it on the server."""
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, VerificationRequest
from matching.models import Match
from profiles.models import ProfilePhoto

from .models import Report
from .services import suspend


class _Staff(APIView):
    permission_classes = [IsAdminUser]


def _students():
    return User.objects.filter(is_staff=False, is_superuser=False)


class StatsView(_Staff):
    def get(self, request):
        return Response({
            "students": _students().count(),
            "verified": _students().filter(is_university_verified=True).count(),
            "new_this_week": _students().filter(created_at__gte=timezone.now() - timedelta(days=7)).count(),
            "suspended": _students().filter(is_active=False).count(),
            "open_reports": Report.objects.filter(status=Report.Status.OPEN).count(),
            "pending_verifications": VerificationRequest.objects.filter(status="pending").count(),
            "matches": Match.objects.filter(is_active=True).count(),
            "total_reports": Report.objects.count(),
            "with_profile": _students().filter(profile__isnull=False).count(),
            "discoverable": _students().filter(profile__is_discoverable=True).count(),
        })


class ReportsView(_Staff):
    def get(self, request):
        wanted = request.query_params.get("status", Report.Status.OPEN)
        reports = Report.objects.filter(status=wanted).select_related("reporter", "reported_user")[:100]
        return Response([
            {
                "id": r.pk,
                "reason": r.get_reason_display(),
                "details": r.details,
                "evidence": r.evidence,
                "reporter": r.reporter.email,
                "reported": r.reported_user.email,
                "reported_active": r.reported_user.is_active,
                "created_at": r.created_at,
            }
            for r in reports
        ])


class ReportActionView(_Staff):
    def post(self, request, pk):
        report = get_object_or_404(Report.objects.select_related("reported_user"), pk=pk)
        action = request.data.get("action")
        if action == "suspend":
            if not suspend(report.reported_user):
                return Response({"detail": "Staff accounts can't be suspended here."}, status=400)
            report.status = Report.Status.RESOLVED
        elif action == "dismiss":
            report.status = Report.Status.DISMISSED
        else:
            return Response({"detail": "Choose suspend or dismiss."}, status=400)
        report.save(update_fields=["status"])
        return Response({"status": report.status})


class StudentsView(_Staff):
    def get(self, request):
        q = request.query_params.get("q", "").strip()
        qs = _students().select_related("university", "profile")
        if q:
            qs = qs.filter(Q(email__icontains=q) | Q(profile__display_name__icontains=q))
        return Response([
            {
                "id": str(u.pk),
                "email": u.email,
                "name": getattr(getattr(u, "profile", None), "display_name", ""),
                "university": str(u.university or ""),
                "verified": u.is_university_verified,
                "active": u.is_active,
            }
            for u in qs.order_by("-created_at")[:50]
        ])


def _delete(user):
    """Remove the account, everything linked to it, and the uploaded files."""
    files = [p.image for p in ProfilePhoto.objects.filter(profile__user=user)]
    files += [v.document for v in VerificationRequest.objects.filter(user=user)]
    with transaction.atomic():
        suspend(user)  # ends any live chat or game first
        user.delete()
    for f in files:
        f.storage.delete(f.name)


class StudentActionView(_Staff):
    def post(self, request, pk):
        user = get_object_or_404(_students(), pk=pk)
        action = request.data.get("action")
        if action == "suspend":
            suspend(user)
        elif action == "unsuspend":
            user.is_active = True
            user.save(update_fields=["is_active"])
        elif action == "delete":
            if str(request.data.get("confirm", "")).strip().lower() != user.email.lower():
                return Response({"detail": "The email you typed doesn't match. Nothing was deleted."}, status=400)
            _delete(user)
            return Response({"deleted": True})
        else:
            return Response({"detail": "Choose suspend, unsuspend or delete."}, status=400)
        return Response({"active": user.is_active})
