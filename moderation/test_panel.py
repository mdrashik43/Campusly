from rest_framework.test import APITestCase

from accounts.models import User

from .models import Report


class PanelTests(APITestCase):
    def setUp(self):
        self.boss = User.objects.create_user(email="boss@x.com", password="Str0ng-Pass-123!", is_staff=True)
        self.bad = User.objects.create_user(email="bad@x.com", password="Str0ng-Pass-123!")
        self.rep = User.objects.create_user(email="rep@x.com", password="Str0ng-Pass-123!")
        self.report = Report.objects.create(reporter=self.rep, reported_user=self.bad, reason="harassment")

    def test_students_and_guests_are_refused(self):
        paths = ["stats/", "reports/", "students/"]
        for p in paths:
            self.assertEqual(self.client.get("/api/panel/" + p).status_code, 401, p)
        self.client.force_authenticate(self.rep)
        for p in paths:
            self.assertEqual(self.client.get("/api/panel/" + p).status_code, 403, p)
        r = self.client.post(f"/api/panel/students/{self.bad.pk}/", {"action": "suspend"})
        self.assertEqual(r.status_code, 403)

    def test_staff_can_review_and_suspend(self):
        self.client.force_authenticate(self.boss)
        self.assertEqual(self.client.get("/api/panel/stats/").json()["open_reports"], 1)
        self.assertEqual(self.client.get("/api/panel/reports/").json()[0]["reported"], "bad@x.com")
        self.client.post(f"/api/panel/reports/{self.report.pk}/", {"action": "suspend"})
        self.bad.refresh_from_db()
        self.assertFalse(self.bad.is_active)
        self.assertEqual(self.client.get("/api/panel/students/?q=bad").json()[0]["active"], False)
        self.client.post(f"/api/panel/students/{self.bad.pk}/", {"action": "unsuspend"})
        self.bad.refresh_from_db()
        self.assertTrue(self.bad.is_active)

    def test_dismiss_and_staff_are_protected(self):
        self.client.force_authenticate(self.boss)
        self.client.post(f"/api/panel/reports/{self.report.pk}/", {"action": "dismiss"})
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, "dismissed")
        r = self.client.post(f"/api/panel/students/{self.boss.pk}/", {"action": "suspend"})
        self.assertEqual(r.status_code, 404)

    def test_delete_needs_the_email_typed(self):
        self.client.force_authenticate(self.boss)
        url = f"/api/panel/students/{self.bad.pk}/"
        self.assertEqual(self.client.post(url, {"action": "delete", "confirm": "no@x.com"}).status_code, 400)
        self.assertTrue(User.objects.filter(pk=self.bad.pk).exists())
        self.assertEqual(self.client.post(url, {"action": "delete", "confirm": "bad@x.com"}).status_code, 200)
        self.assertFalse(User.objects.filter(pk=self.bad.pk).exists())
