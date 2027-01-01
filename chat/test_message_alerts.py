from datetime import date

from rest_framework.test import APITestCase

from accounts.models import University, User
from matching.models import Match
from notifications.models import Notification
from profiles.models import Profile

from .models import Conversation


class MessageAlertTests(APITestCase):
    def setUp(self):
        uni, _ = University.objects.get_or_create(email_domain="uiu.ac.bd", defaults={"name": "UIU"})
        self.a, self.b = (self._user(uni, n) for n in ("alice", "bob"))
        self.match, _ = Match.create_for(self.a, self.b)
        self.conv = Conversation.objects.create(match=self.match)
        self.url = f"/api/chat/conversations/{self.conv.pk}/messages/"

    def _user(self, uni, name):
        u = User.objects.create_user(email=f"{name}@uiu.ac.bd", password="Pass-12345!x")
        u.university, u.is_university_verified = uni, True
        u.save()
        Profile.objects.create(user=u, display_name=name, date_of_birth=date(2000, 1, 1), gender="other")
        return u

    def send(self, text="secret text"):
        self.client.force_authenticate(self.a)
        self.assertEqual(self.client.post(self.url, {"body": text}, format="json").status_code, 201)

    def alerts(self, user):
        self.client.force_authenticate(user)
        return self.client.get("/api/notifications/").data

    def test_one_alert_per_chat_without_message_text(self):
        self.send()
        self.send()
        data = self.alerts(self.b)
        self.assertEqual((data["unread"], data["unread_chats"], len(data["items"])), (1, 1, 1))
        self.assertEqual(data["items"][0]["conversation"], self.conv.pk)
        self.assertNotIn("secret", data["items"][0]["body"])
        self.assertEqual(self.alerts(self.a)["unread"], 0)

    def test_opening_chat_reads_alert_and_next_message_alerts_again(self):
        self.send()
        self.client.force_authenticate(self.b)
        self.client.get(self.url)
        self.assertEqual(self.alerts(self.b)["unread"], 0)
        self.send()
        self.assertEqual(self.alerts(self.b)["unread"], 1)
        self.assertEqual(Notification.objects.filter(user=self.b).count(), 2)

    def test_closed_chat_alerts_are_hidden(self):
        self.send()
        Match.objects.filter(pk=self.match.pk).update(is_active=False)
        data = self.alerts(self.b)
        self.assertEqual((data["unread"], data["items"]), (0, []))
