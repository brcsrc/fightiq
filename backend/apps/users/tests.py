# apps/users/tests/test_auth.py
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token

User = get_user_model()

SIGNUP_URL = "/api/signup/"
LOGIN_URL = "/api/login/"

class AuthTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="chris",
            email="chris@example.com",
            password="supersecret"
        )
        # token auto-created via login/signup view, but ensure baseline here:
        Token.objects.get_or_create(user=self.user)

    def test_signup_success_returns_token_and_creates_user(self):
        payload = {"username": "charlie", "email": "charlie@example.com", "password": "supersecret"}
        r = self.client.post(SIGNUP_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", r.data)
        self.assertTrue(User.objects.filter(username="charlie").exists())

    def test_signup_duplicate_username_rejected(self):
        payload = {"username": "chris", "email": "new@example.com", "password": "supersecret"}
        r = self.client.post(SIGNUP_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_short_password_rejected(self):
        payload = {"username": "mini", "email": "mini@example.com", "password": "short"}
        r = self.client.post(SIGNUP_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_missing_fields_rejected(self):
        r = self.client.post(SIGNUP_URL, {"username": "noemail", "password": "supersecret"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_duplicate_email_rejected(self):
        payload = {"username": "dupemail", "email": "chris@example.com", "password": "supersecret"}
        r = self.client.post(SIGNUP_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)


    def test_login_success_returns_token(self):
        payload = {"username": "chris", "password": "supersecret"}
        r = self.client.post(LOGIN_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIn("token", r.data)
        # Token is stable per user
        self.assertEqual(r.data["token"], Token.objects.get(user=self.user).key)

    def test_login_wrong_password_rejected(self):
        payload = {"username": "chris", "password": "wrongpass"}
        r = self.client.post(LOGIN_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_inactive_user_rejected(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        r = self.client.post(LOGIN_URL, {"username": "chris", "password": "supersecret"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
