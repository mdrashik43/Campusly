from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsUniversityVerified

from . import services as svc
from .models import AnonRoom


def _err(e):
    return Response({"detail": e.detail}, status=e.status)


class _Base(APIView):
    permission_classes = [IsUniversityVerified]

    def room(self, request, pk, lock=False):
        qs = AnonRoom.objects.filter(participants__user=request.user)  # not yours: 404
        if lock:
            qs = qs.select_for_update()
        return get_object_or_404(qs, pk=pk)


def _result(request, kind, room):
    return Response({"status": kind, "room": svc.state(room, request.user) if room else None})


class JoinView(_Base):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "anon_join"

    def post(self, request):
        try:
            return _result(request, *svc.join(request.user))
        except svc.AnonError as e:
            return _err(e)


class StatusView(_Base):
    def get(self, request):
        return _result(request, *svc.status(request.user))


class CancelView(_Base):
    def post(self, request):
        svc.AnonQueueEntry.objects.filter(user=request.user).delete()
        return Response({"status": "idle"})


class RoomView(_Base):
    def get(self, request, pk):
        return Response(svc.state(self.room(request, pk), request.user))


class MessageView(_Base):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "anon_chat"

    def post(self, request, pk):
        try:
            with transaction.atomic():
                m = svc.send_message(self.room(request, pk, lock=True), request.user, request.data.get("body"))
        except svc.AnonError as e:
            return _err(e)
        return Response({"id": m.pk, "body": m.body, "mine": True}, status=201)


class RevealView(_Base):
    def post(self, request, pk):
        agree = request.data.get("agree", True)
        if not isinstance(agree, bool):
            return Response({"detail": "agree must be true or false."}, status=400)
        try:
            with transaction.atomic():
                room = self.room(request, pk, lock=True)
                if not svc.reveal(room, request.user, agree):
                    return Response({"detail": "This student is no longer available."}, status=409)
                return Response(svc.state(room, request.user))
        except svc.AnonError as e:
            return _err(e)


class LeaveView(_Base):
    def post(self, request, pk):
        with transaction.atomic():
            room = self.room(request, pk, lock=True)
            svc.leave(room, request.user)
        return Response({"status": room.status})
