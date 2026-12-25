from datetime import timedelta

from django.utils import timezone

from accounts.models import University
from accounts.testing import APITestCase
from chat.models import Conversation
from matching.models import Match
from moderation.models import Report
from profiles.models import Profile

from .filters import find_contact_info
from .models import AnonMessage, AnonQueueEntry, AnonRoom

A = "/api/anon/"


class FilterTests(APITestCase):
    def test_blocks_contact_details(self):
        for m in [
            "call me 01712345678", "+880 1712 345678", "০১৭১২৩৪৫৬৭৮", "0 1 7 1 2 3 4 5 6 7 8", "017-1234-5678",
            "zero one seven one two three four five six seven eight", "shunno ek shat ek dui tin char panch choy shat aat",
            "john.doe@gmail.com", "john dot doe at gmail dot com", "john(at)gmail(dot)com", "www.example.com",
            "https://x.y/z", "wa.me/8801712", "@john_doe_99 add me", "my insta is john", "my fb id: john",
            "add me on instagram", "dm me on telegram", "whatsapp number please", "i n s t a: john123",
            "w h a t s a p p id", "what's your number?", "message me on w.h.a.t.s.a.p.p", "01\u200b712345678",
        ]:
            self.assertIsNotNone(find_contact_info(m), m)

    def test_allows_normal_talk(self):
        for m in [
            "Hey, how is your day going?", "I'm 21 and in my 3rd year", "I have 2 cats and 1 dog", "okay. me too",
            "I study CSE, batch 221", "My favourite number is seven", "I want to go to Sylhet in 2027",
            "i love instagram reels lol", "wanna play a game of 20 questions?", "Rain makes me happy :)",
        ]:
            self.assertIsNone(find_contact_info(m), m)


class AnonChatTests(APITestCase):
    def student(self, email, **profile):
        u = self.player(email)
        Profile.objects.filter(user=u).update(consent_anon_chat=True, **profile)
        return u

    def pair(self):
        self.a, self.b = self.student("a@uiu.ac.bd", display_name="Zorblax"), self.student("b@uiu.ac.bd", display_name="Quimby")
        self.ca, self.cb = self.client_for(self.a), self.client_for(self.b)
        self.assertEqual(self.ca.post(A + "join/").json()["status"], "waiting")
        r = self.cb.post(A + "join/")
        self.assertEqual(r.json()["status"], "matched")
        self.url = f"{A}rooms/{r.json()['room']['id']}/"
        return r

    def say(self, client, body):
        return client.post(self.url + "messages/", {"body": body}, format="json")

    def agree(self, client):
        return client.post(self.url + "reveal/", {"agree": True}, format="json")

    def test_only_gender_is_shown(self):
        r = self.pair()
        self.assertEqual(r.json()["room"]["other_gender"], "female")
        body = self.ca.get(self.url).content.decode()
        for secret in ("Quimby", "b@uiu", str(self.b.pk), "CSE", "Hello there", "UIU"):
            self.assertNotIn(secret, body)

    def test_messages_flow_and_contact_info_is_never_stored(self):
        self.pair()
        self.assertEqual(self.say(self.ca, "hello").status_code, 201)
        self.assertEqual(self.say(self.ca, "01712345678").status_code, 400)
        self.assertEqual(AnonMessage.objects.count(), 1)
        self.assertEqual(self.cb.get(self.url).json()["messages"][0]["mine"], False)

    def test_reveal_needs_both(self):
        self.pair()
        self.assertNotIn("profile", self.agree(self.ca).json())
        self.assertEqual(Match.objects.count(), 0)
        r = self.agree(self.cb)
        self.assertEqual(r.json()["profile"]["display_name"], "Zorblax")
        self.assertEqual((Match.objects.count(), Conversation.objects.count()), (1, 1))

    def test_outsider_gets_404(self):
        self.pair()
        c = self.client_for(self.student("c@uiu.ac.bd"))
        self.assertEqual(c.get(self.url).status_code, 404)
        self.assertEqual(self.say(c, "hi").status_code, 404)

    def test_leave_ends_chat_and_never_pairs_again(self):
        self.pair()
        self.ca.post(self.url + "leave/")
        self.assertEqual(self.say(self.cb, "hi").status_code, 409)
        self.ca.post(A + "join/")
        self.assertEqual(self.cb.post(A + "join/").json()["status"], "waiting")

    def test_block_ends_chat(self):
        self.pair()
        rid = AnonRoom.objects.get().pk
        self.assertEqual(self.ca.post("/api/moderation/block/", {"anon_room_id": rid}, format="json").status_code, 201)
        self.assertEqual(AnonRoom.objects.get().status, "ended")

    def test_report_keeps_evidence(self):
        self.pair()
        self.say(self.cb, "rude words")
        rid = AnonRoom.objects.get().pk
        r = self.ca.post("/api/moderation/report/", {"anon_room_id": rid, "reason": "harassment"}, format="json")
        self.assertEqual(r.status_code, 201)
        AnonMessage.objects.all().delete()
        report = Report.objects.get()
        self.assertEqual(report.reported_user, self.b)
        self.assertIn("reported: rude words", report.evidence)

    def test_consent_and_gender_preference(self):
        no = self.player("n@uiu.ac.bd")
        self.assertEqual(self.client_for(no).post(A + "join/").status_code, 403)
        a = self.student("a@uiu.ac.bd", anon_chat_with="male")
        b = self.student("b@uiu.ac.bd")
        self.client_for(a).post(A + "join/")
        self.assertEqual(self.client_for(b).post(A + "join/").json()["status"], "waiting")

    def test_cross_university_needs_both_opted_in(self):
        other = University.objects.create(name="Other", short_name="OU", email_domain="ou.edu.bd")
        a = self.student("a@uiu.ac.bd", visibility="all_universities")
        b = self.student("b@ou.edu.bd")
        b.university = other
        b.save()
        self.client_for(a).post(A + "join/")
        self.assertEqual(self.client_for(b).post(A + "join/").json()["status"], "waiting")
        Profile.objects.filter(user=b).update(visibility="all_universities")
        self.assertEqual(self.client_for(b).get(A + "status/").json()["status"], "matched")


class StaleQueueTests(APITestCase):
    def student(self, email):
        u = self.player(email)
        Profile.objects.filter(user=u).update(consent_anon_chat=True)
        return u

    def test_student_who_left_the_app_is_not_paired_until_back(self):
        a, b = self.student("a@uiu.ac.bd"), self.student("b@uiu.ac.bd")
        self.client_for(a).post(A + "join/")
        AnonQueueEntry.objects.update(last_seen=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.client_for(b).post(A + "join/").json()["status"], "waiting")
        self.assertEqual(self.client_for(a).get(A + "status/").json()["status"], "matched")
