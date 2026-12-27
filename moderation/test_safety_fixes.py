from anon_chat.filters import find_contact_info
from anon_chat.tests import AnonChatTests as Base, A

from .models import Report
from .services import suspend


class SafetyFixTests(Base):
    def test_deleted_partner_ends_chat(self):
        self.pair()
        self.b.delete()
        r = self.ca.get(A + "status/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["room"]["status"], "ended")
        self.assertEqual(self.ca.get(A + "status/").json()["status"], "idle")

    def test_suspend_ends_chat_and_explains_at_login(self):
        self.pair()
        self.b.set_password("Str0ng-Pass-123!")
        self.b.save()
        self.assertTrue(suspend(self.b))
        self.assertEqual(self.ca.get(A + "status/").json()["status"], "idle")
        login = lambda pw: self.client.post("/api/auth/login/", {"email": self.b.email, "password": pw}).content.decode()
        self.assertIn("suspended", login("Str0ng-Pass-123!"))
        self.assertNotIn("suspended", login("wrong"))

    def test_staff_cannot_be_suspended(self):
        u = self.student("staff@uiu.ac.bd")
        u.is_staff = True
        self.assertFalse(suspend(u))

    def test_admin_button_suspends_reported_student(self):
        boss = self.student("boss@uiu.ac.bd")
        boss.is_staff = boss.is_superuser = True
        boss.save()
        bad, reporter = self.student("bad@uiu.ac.bd"), self.student("rep@uiu.ac.bd")
        report = Report.objects.create(reporter=reporter, reported_user=bad, reason="harassment")
        self.client.force_login(boss)
        r = self.client.post("/admin/moderation/report/", {"action": "suspend_reported", "_selected_action": [report.pk]})
        self.assertEqual(r.status_code, 302)
        bad.refresh_from_db()
        self.assertFalse(bad.is_active)

    def test_filter(self):
        for ok in ["my number one hobby is cricket", "amar mail ta ashe nai", "GPA 3.75 and 3.80"]:
            self.assertIsNone(find_contact_info(ok), ok)
        for bad in ["O1712345678", "o1712o45678", "john_doe99 on the gram", "tomar number dao", "01712 345 678"]:
            self.assertIsNotNone(find_contact_info(bad), bad)
