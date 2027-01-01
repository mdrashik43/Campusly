from django.db.models import Q
from rest_framework.response import Response
from rest_framework.views import APIView

from chat.views import my_conversations

from .models import Notification


class NotificationListView(APIView):
    def get(self, request):
        # hide alerts of chats that were closed by an unmatch or block
        qs = Notification.objects.filter(user=request.user).filter(
            Q(conversation__isnull=True) | Q(conversation__in=my_conversations(request.user))
        )
        items = [
            {"id": n.pk, "kind": n.kind, "title": n.title, "body": n.body, "is_read": n.is_read, "created_at": n.created_at,
             "conversation": n.conversation_id}
            for n in qs[:50]
        ]
        unread = qs.filter(is_read=False)
        return Response({
            "unread": unread.count(),
            "unread_chats": unread.filter(conversation__isnull=False).values("conversation").distinct().count(),
            "items": items,
        })


class MarkReadView(APIView):
    def post(self, request):
        qs = Notification.objects.filter(user=request.user, is_read=False)
        ids = request.data.get("ids")
        if isinstance(ids, list):
            qs = qs.filter(pk__in=[i for i in ids if isinstance(i, int)])
        return Response({"marked": qs.update(is_read=True)})
