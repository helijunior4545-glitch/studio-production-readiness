from django.contrib.auth import get_user_model
from django.db import connection, IntegrityError, transaction
from django.test import TestCase, Client
from django.contrib.staticfiles import finders
from .models import Ticket, Note

class Acceptance(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="alice", password="disposable-test-password-1!")
        self.other = get_user_model().objects.create_user(username="bob", password="disposable-test-password-2!")
        self.ticket = Ticket.objects.create(owner=self.user, title="São Paulo", description="Test request")
        self.foreign = Ticket.objects.create(owner=self.other, title="Private", description="Other owner")
        self.client.force_login(self.user)

    def test_real_health(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.assertEqual(self.client.get("/health/live").status_code, 200)
        response = self.client.get("/health/ready")
        self.assertEqual(response.status_code, 200)
        for key in ("postgresql_verified", "schema_ready", "external_dependency_verified"):
            self.assertIs(response.json()[key], True)

    def test_authentication(self):
        self.client.logout()
        for path in ("/", "/api/tickets/", f"/tickets/{self.ticket.pk}/"):
            self.assertEqual(self.client.get(path).status_code, 302)
        self.assertEqual(self.client.get("/accounts/login/").status_code, 200)
        self.assertEqual(self.client.post("/accounts/login/", {"username": "alice", "password": "disposable-test-password-1!"}).status_code, 302)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_scope(self):
        self.assertContains(self.client.get("/"), "São Paulo")
        self.assertNotContains(self.client.get("/"), "Private")
        self.assertEqual([r["id"] for r in self.client.get("/api/tickets/").json()["tickets"]], [self.ticket.pk])
        for action in ("status", "note", "delete"):
            self.assertEqual(self.client.post(f"/tickets/{self.foreign.pk}/", {"action": action, "status": "closed", "body": "bad"}).status_code, 404)
        self.assertEqual(self.client.get(f"/tickets/{self.foreign.pk}/").status_code, 404)

    def test_create_and_dependency(self):
        response = self.client.post("/tickets/new/", {"title": "Crème brûlée", "description": "Example"})
        self.assertEqual(response.status_code, 302)
        obj = Ticket.objects.get(title="Crème brûlée")
        self.assertEqual(obj.slug, "creme-brulee")
        self.assertEqual(obj.owner, self.user)

    def test_status_and_note_persistence(self):
        url = f"/tickets/{self.ticket.pk}/"
        self.assertEqual(self.client.post(url, {"action": "status", "status": "active"}).status_code, 302)
        self.assertEqual(self.client.post(url, {"action": "note", "body": "Investigating"}).status_code, 302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, "active")
        self.assertContains(self.client.get(url), "Investigating")
        self.assertEqual(Note.objects.get(ticket=self.ticket).body, "Investigating")
        self.assertEqual(self.client.post(url, {"action": "delete"}).status_code, 302)
        self.assertFalse(Ticket.objects.filter(pk=self.ticket.pk).exists())
        self.assertFalse(Note.objects.filter(ticket_id=self.ticket.pk).exists())

    def test_invalid_inputs(self):
        url = f"/tickets/{self.ticket.pk}/"
        self.assertEqual(self.client.post(url, {"action": "status", "status": "invented"}).status_code, 200)
        self.assertEqual(self.client.post(url, {"action": "note", "body": "x"*1001}).status_code, 200)
        self.assertFalse(Note.objects.exists())
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, "open")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ticket.objects.filter(pk=self.ticket.pk).update(status="invented")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(f"/tickets/{self.ticket.pk}/", {"action": "delete"}).status_code, 403)
        self.assertTrue(Ticket.objects.filter(pk=self.ticket.pk).exists())

    def test_escape_and_static(self):
        self.ticket.title = "<script>alert(1)</script>"
        self.ticket.save()
        response = self.client.get("/")
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertTrue(finders.find("desk/style.css"))
        self.assertTrue(finders.find("admin/css/base.css"))

    def test_admin(self):
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        admin = get_user_model().objects.create_superuser(username="admin-test", password="disposable-admin-password-3!")
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
