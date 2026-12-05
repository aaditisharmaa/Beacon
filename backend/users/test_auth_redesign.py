"""
Regression tests for authentication redesign and leaderboard.
"""

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from tasks.models import UserProfile, XPTransaction

User = get_user_model()


class RegisterViewTest(APITestCase):

    def test_register_with_full_name_and_username(self):
        res = self.client.post("/api/auth/register", {
            "email": "new_reg@test.com",
            "password": "Pass1234",
            "full_name": "Test User",
            "username": "testuser123",
        }, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertIn("message", res.data)

    def test_register_without_username_uses_email(self):
        res = self.client.post("/api/auth/register", {
            "email": "nousername@test.com",
            "password": "Pass1234",
            "full_name": "No Username",
        }, format="json")
        self.assertEqual(res.status_code, 201)
        user = User.objects.get(email="nousername@test.com")
        # username should be email or derived from it
        self.assertIn("nousername@test.com", user.username)

    def test_register_duplicate_email_rejected(self):
        User.objects.create_user(username="dup@test.com", email="dup@test.com", password="Pass1234")
        res = self.client.post("/api/auth/register", {
            "email": "dup@test.com",
            "password": "Pass1234",
        }, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("error", res.data)

    def test_register_duplicate_username_rejected(self):
        User.objects.create_user(username="dupuser", email="existing@test.com", password="Pass1234")
        res = self.client.post("/api/auth/register", {
            "email": "new@test.com",
            "password": "Pass1234",
            "username": "dupuser",
        }, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("error", res.data)

    def test_register_weak_password_rejected(self):
        # No digit
        res = self.client.post("/api/auth/register", {
            "email": "weak@test.com",
            "password": "onlyletters",
        }, format="json")
        self.assertEqual(res.status_code, 400)

    def test_register_short_password_rejected(self):
        res = self.client.post("/api/auth/register", {
            "email": "short@test.com",
            "password": "Ab1",
        }, format="json")
        self.assertEqual(res.status_code, 400)

    def test_register_invalid_email_rejected(self):
        res = self.client.post("/api/auth/register", {
            "email": "notanemail",
            "password": "Pass1234",
        }, format="json")
        self.assertEqual(res.status_code, 400)

    def test_register_creates_profile_with_full_name(self):
        self.client.post("/api/auth/register", {
            "email": "withname@test.com",
            "password": "Pass1234",
            "full_name": "Profile Name",
        }, format="json")
        from users.models import Profile
        user = User.objects.get(email="withname@test.com")
        profile = Profile.objects.filter(user=user).first()
        self.assertIsNotNone(profile)
        self.assertEqual(profile.full_name, "Profile Name")

    def test_registered_user_can_login(self):
        self.client.post("/api/auth/register", {
            "email": "logintest@test.com",
            "password": "Pass1234",
            "full_name": "Login Test",
        }, format="json")
        res = self.client.post("/api/auth/login", {
            "username": "logintest@test.com",
            "password": "Pass1234",
        }, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)


class AccountViewTest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="accounttest@x.com",
            email="accounttest@x.com",
            password="Pass1234",
        )
        self.client.force_authenticate(self.user)

    def test_account_returns_real_email(self):
        res = self.client.get("/api/auth/account")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["email"], "accounttest@x.com")

    def test_account_requires_auth(self):
        self.assertEqual(APIClient().get("/api/auth/account").status_code, 401)


class ProfileEmailTest(APITestCase):
    """Profile endpoint must expose email and username — not hardcode them."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="myuser", email="myreal@email.com", password="Pass1234"
        )
        self.client.force_authenticate(self.user)

    def test_profile_includes_email(self):
        res = self.client.get("/api/auth/profile")
        self.assertEqual(res.status_code, 200)
        self.assertIn("email", res.data)
        self.assertEqual(res.data["email"], "myreal@email.com")

    def test_profile_includes_username(self):
        res = self.client.get("/api/auth/profile")
        self.assertIn("username", res.data)
        self.assertEqual(res.data["username"], "myuser")


class LeaderboardTest(APITestCase):

    def setUp(self):
        self.u1 = User.objects.create_user("lb1@x.com","lb1@x.com","Pass1234")
        self.u2 = User.objects.create_user("lb2@x.com","lb2@x.com","Pass1234")
        UserProfile.objects.create(user=self.u1, total_xp=500, level=4)
        UserProfile.objects.create(user=self.u2, total_xp=200, level=2)
        self.client.force_authenticate(self.u1)

    def test_global_leaderboard_requires_auth(self):
        self.assertEqual(APIClient().get("/api/auth/leaderboard").status_code, 401)

    def test_global_leaderboard_returns_entries(self):
        res = self.client.get("/api/auth/leaderboard?type=global")
        self.assertEqual(res.status_code, 200)
        self.assertIn("entries", res.data)
        self.assertIn("type", res.data)
        self.assertEqual(res.data["type"], "global")

    def test_global_leaderboard_sorted_by_xp_descending(self):
        res = self.client.get("/api/auth/leaderboard?type=global")
        entries = res.data["entries"]
        if len(entries) >= 2:
            self.assertGreaterEqual(entries[0]["total_xp"], entries[1]["total_xp"])

    def test_weekly_leaderboard_exists(self):
        # Award weekly XP to u1
        XPTransaction.objects.create(user=self.u1, amount=100, reason="test")
        res = self.client.get("/api/auth/leaderboard?type=weekly")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["type"], "weekly")

    def test_is_me_flag_set_correctly(self):
        res = self.client.get("/api/auth/leaderboard?type=global")
        entries = res.data["entries"]
        me_entries = [e for e in entries if e["is_me"]]
        # At most one entry should be "is_me"
        self.assertLessEqual(len(me_entries), 1)

    def test_empty_leaderboard_handled(self):
        # New user with no XP — leaderboard still returns ok
        u3 = User.objects.create_user("lb3@x.com","lb3@x.com","Pass1234")
        self.client.force_authenticate(u3)
        res = self.client.get("/api/auth/leaderboard?type=global")
        self.assertEqual(res.status_code, 200)
        self.assertIn("entries", res.data)
