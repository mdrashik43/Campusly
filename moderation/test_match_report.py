from accounts.testing import APITestCase
from chat.models import Conversation, Message
from matching.models import Match
from moderation.models import Report


class MatchReportTests(APITestCase):
    def test_report_from_match_chat_keeps_evidence(self):
        a, b = self.player("a@uiu.ac.bd"), self.player("b@uiu.ac.bd")
        match, _ = Match.create_for(a, b)
        Message.objects.create(conversation=Conversation.objects.create(match=match), sender=b, body="rude words")
        r = self.client_for(a).post("/api/moderation/report/", {"match_id": match.pk, "reason": "harassment"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertIn("reported: rude words", Report.objects.get().evidence)
