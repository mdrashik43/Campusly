import re

from django.core import mail
from rest_framework.authtoken.models import Token

from .testing import PW, APITestCase, make_user

F, R = "/api/auth/password/forgot/", "/api/auth/password/reset/"
NEW = "Another-Strong-7y!"


class PasswordResetTests(APITestCase):
    def ask(self, email):
        return self.client_for().post(F, {"email": email}, format="json")

    def parts(self):
        uid, token = re.search(r"uid=([^&]+)&token=(\S+)", mail.outbox[-1].body).groups()
        return {"uid": uid, "token": token, "password": NEW}

    def test_reset_changes_password_signs_out_and_link_works_once(self):
        user = make_user("a@uiu.ac.bd")
        Token.objects.create(user=user)
        self.assertEqual(self.ask("A@UIU.AC.BD").status_code, 200)
        body = self.parts()
        self.assertEqual(self.client_for().post(R, body, format="json").status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password(NEW))
        self.assertFalse(Token.objects.filter(user=user).exists())
        self.assertEqual(self.client_for().post(R, body, format="json").status_code, 400)

    def test_unknown_email_gets_same_answer_and_no_mail(self):
        make_user("a@uiu.ac.bd")
        known = self.ask("a@uiu.ac.bd").json()
        mail.outbox.clear()
        self.assertEqual(self.ask("nobody@uiu.ac.bd").json(), known)
        self.assertEqual(len(mail.outbox), 0)

    def test_bad_link_and_weak_password_are_refused(self):
        user = make_user("a@uiu.ac.bd")
        self.ask(user.email)
        for bad in ({"token": "x"}, {"uid": "!!"}, {"password": "123"}):
            r = self.client_for().post(R, {**self.parts(), **bad}, format="json")
            self.assertEqual(r.status_code, 400)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PW))
