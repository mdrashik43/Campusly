from django.db import connection
from django.test.utils import CaptureQueriesContext

from accounts.testing import APITestCase
from matching.models import Match
from moderation.models import Block, Report

from .quiz import QUESTIONS

Q, D = "/api/vibes/quiz/", "/api/vibes/discover/"


class DiscoverTests(APITestCase):
    def student(self, email, pick=0, **kw):
        u = self.player(email, **kw)
        body = {"answers": {k: o[pick] for k, _, o in QUESTIONS}, "interests": ["Music"]}
        self.assertEqual(self.client_for(u).post(Q, body, format="json").status_code, 200)
        return u

    def test_ranked_by_score_without_private_data(self):
        me = self.student("me@uiu.ac.bd")
        self.student("far@uiu.ac.bd", pick=1)
        close = self.student("close@uiu.ac.bd")
        self.student("hidden@uiu.ac.bd", discoverable=False)
        r = self.client_for(me).get(D)
        self.assertEqual([x["score"] for x in r.json()], [100, 30])
        self.assertNotIn(close.email, r.content.decode())

    def test_mutual_like_matches_and_blocked_disappear(self):
        a, b = self.student("a@uiu.ac.bd"), self.student("b@uiu.ac.bd")
        for who, expected in ((a, False), (b, True)):
            c = self.client_for(who)
            r = c.post(D, {"id": c.get(D).json()[0]["id"], "action": "like"}, format="json")
            self.assertEqual(r.json()["matched"], expected)
        self.assertEqual(Match.objects.count(), 1)
        other = self.student("c@uiu.ac.bd")
        Block.objects.create(blocker=other, blocked=a)
        self.assertNotIn("A", [x["profile"]["display_name"] for x in self.client_for(other).get(D).json()])

    def test_needs_answers_first(self):
        self.assertEqual(self.client_for(self.player("n@uiu.ac.bd")).get(D).status_code, 403)


class ReportCardTests(DiscoverTests):
    def test_report_saves_evidence_and_hides_the_card(self):
        me = self.student("r@uiu.ac.bd")
        self.student("bad@uiu.ac.bd")
        c = self.client_for(me)
        card = c.get(D).json()[0]["id"]
        r = c.post("/api/vibes/report/", {"id": card, "reason": "fake"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertIn("Bio: Hello there", Report.objects.get().evidence)
        self.assertEqual(c.get(D).json(), [])


class ScaleTests(DiscoverTests):
    def test_query_count_does_not_grow_with_students(self):
        me = self.student("me@uiu.ac.bd")
        client = self.client_for(me)

        def queries(n, start):
            for i in range(start, start + n):
                self.student(f"s{i}@uiu.ac.bd")
            with CaptureQueriesContext(connection) as ctx:
                client.get(D)
            return len(ctx)

        self.assertEqual(queries(2, 0), queries(8, 2))
