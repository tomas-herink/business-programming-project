import sqlite3
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app


class TicketAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Path(self.temp_dir.name) / "test.db"
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(database),
                "SECRET_KEY": "test-secret",
            }
        )
        self.customer_id = self.add_account(
            "Alex Customer", "alex@example.com", "customer"
        )
        self.admin_id = self.add_account("Support Admin", "admin@example.com", "admin")
        self.client = self.app.test_client()
        self.admin_client = self.app.test_client()
        self.login(self.client, "alex@example.com")
        self.login(self.admin_client, "admin@example.com")

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_account(self, name, email, role):
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            cursor = db.execute(
                """
                INSERT INTO Account (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (name, email, generate_password_hash("password123"), role),
            )
            db.commit()
            return cursor.lastrowid
        finally:
            db.close()

    def csrf_token(self, client):
        client.get("/")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def login(self, client, email):
        response = client.post(
            "/login",
            data={
                "_csrf_token": self.csrf_token(client),
                "email": email,
                "password": "password123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"You are now logged in.", response.data)

    def create_ticket(self, client=None, **overrides):
        client = client or self.client
        fields = {
            "customer_name": "Alex Customer",
            "email": "alex@example.com",
            "subject": "Cannot access my account",
            "description": "The password reset link is not working.",
        }
        fields.update(overrides)
        fields["_csrf_token"] = self.csrf_token(client)
        return client.post("/tickets/new", data=fields, follow_redirects=True)

    def edit_ticket(self, client, ticket_id, **overrides):
        fields = {
            "customer_name": "Alex Updated",
            "email": "updated@example.com",
            "subject": "Account access",
            "description": "The issue details were updated.",
        }
        fields.update(overrides)
        fields["_csrf_token"] = self.csrf_token(client)
        return client.post(
            f"/tickets/{ticket_id}/edit", data=fields, follow_redirects=True
        )

    def get_ticket(self, ticket_id):
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            return db.execute(
                "SELECT * FROM Ticket WHERE id = ?", (ticket_id,)
            ).fetchone()
        finally:
            db.close()

    def get_status_history(self, ticket_id):
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            return db.execute(
                """
                SELECT from_status, to_status, changed_by_account_id
                FROM TicketStatusHistory
                WHERE ticket_id = ?
                ORDER BY id
                """,
                (ticket_id,),
            ).fetchall()
        finally:
            db.close()

    def test_customer_can_create_ticket_and_view_own_history(self):
        response = self.create_ticket()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your support ticket was created successfully.", response.data)
        self.assertIn(b"Cannot access my account", response.data)
        ticket = self.get_ticket(1)
        self.assertEqual(ticket[1:6], (
            "Alex Customer",
            "alex@example.com",
            "Cannot access my account",
            "The password reset link is not working.",
            "Open",
        ))
        self.assertEqual(ticket[8], self.customer_id)
        self.assertTrue(ticket[6])
        self.assertEqual(ticket[6], ticket[7])
        self.assertIn(b"Cannot access my account", self.client.get("/tickets").data)
        self.assertEqual(
            self.get_status_history(1),
            [(None, "Open", self.customer_id)],
        )

    def test_required_fields_email_and_name_validation(self):
        response = self.create_ticket(
            customer_name=" ",
            email="not-an-email",
            subject="",
            description="",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Customer name is required.", response.data)
        self.assertIn(b"Enter a valid email address.", response.data)
        self.assertIsNone(self.get_ticket(1))

        response = self.create_ticket(customer_name="Alex123")
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Enter a customer name without numbers.", response.data)
        self.create_ticket(customer_name="Jos\u00e9 O'Neil-Smith")
        self.assertEqual(self.get_ticket(1)[1], "Jos\u00e9 O'Neil-Smith")

    def test_customer_cannot_change_status(self):
        self.create_ticket()
        response = self.edit_ticket(self.client, 1, status="Resolved")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.get_ticket(1)[5], "Open")
        self.assertEqual(self.get_ticket(1)[1], "Alex Updated")
        self.assertEqual(
            self.get_status_history(1),
            [(None, "Open", self.customer_id)],
        )
        edit_form = self.client.get("/tickets/1/edit")
        self.assertNotIn(b'name="status"', edit_form.data)

    def test_admin_can_change_status_and_manage_all_tickets(self):
        self.create_ticket()
        response = self.edit_ticket(self.admin_client, 1, status="In Progress")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Manage ticket and status", response.data)
        ticket = self.get_ticket(1)
        self.assertEqual(ticket[5], "In Progress")
        self.assertEqual(ticket[1], "Alex Updated")
        self.assertNotEqual(ticket[6], ticket[7])
        self.assertEqual(
            self.get_status_history(1),
            [
                (None, "Open", self.customer_id),
                ("Open", "In Progress", self.admin_id),
            ],
        )
        self.edit_ticket(self.admin_client, 1, status="Resolved")
        self.assertEqual(self.get_ticket(1)[5], "Resolved")
        self.edit_ticket(self.admin_client, 1, status="Resolved")
        self.assertEqual(
            self.get_status_history(1),
            [
                (None, "Open", self.customer_id),
                ("Open", "In Progress", self.admin_id),
                ("In Progress", "Resolved", self.admin_id),
            ],
        )
        self.assertIn(b"Account owner", self.admin_client.get("/tickets/1").data)
        detail = self.admin_client.get("/tickets/1")
        self.assertIn(b"Status history", detail.data)
        self.assertIn(b"In Progress", detail.data)
        self.assertIn(b"Support Admin", detail.data)
        customer_detail = self.client.get("/tickets/1")
        customer_history = customer_detail.data.split(
            b'<ol class="status-timeline">', 1
        )[1].split(b"</ol>", 1)[0]
        self.assertNotIn(b"Support team", customer_history)
        self.assertNotIn(b"You", customer_history)
        self.assertNotIn(b"Support Admin", customer_history)
        self.assertEqual(customer_history.count(b"<time "), 3)
        self.assertIn(b"Account access", self.admin_client.get("/admin").data)

    def test_customer_history_is_private(self):
        self.create_ticket()
        other_client = self.app.test_client()
        self.add_account("Morgan Customer", "morgan@example.com", "customer")
        self.login(other_client, "morgan@example.com")
        other_response = self.create_ticket(
            other_client,
            customer_name="Morgan Customer",
            email="morgan@example.com",
            subject="Private billing question",
        )
        self.assertEqual(other_response.status_code, 200)
        self.assertNotIn(b"Private billing question", self.client.get("/tickets").data)
        self.assertEqual(self.client.get("/tickets/2").status_code, 404)
        self.assertEqual(self.client.get("/tickets/2/edit").status_code, 404)
        self.assertIn(b"Private billing question", self.admin_client.get("/admin").data)

    def test_customer_cannot_access_admin_dashboard(self):
        self.assertEqual(self.client.get("/admin").status_code, 403)
        guest = self.app.test_client()
        self.assertEqual(guest.get("/admin/accounts/new").status_code, 404)
        self.assertEqual(self.admin_client.get("/admin/accounts/new").status_code, 404)

    def test_login_is_required_and_csrf_protects_posts(self):
        guest = self.app.test_client()
        self.assertEqual(guest.get("/tickets").status_code, 302)
        response = guest.post("/register", data={
            "name": "New Customer",
            "email": "new@example.com",
            "password": "password123",
        })
        self.assertEqual(response.status_code, 400)

    def test_customer_registration_and_password_hashing(self):
        client = self.app.test_client()
        response = client.post(
            "/register",
            data={
                "_csrf_token": self.csrf_token(client),
                "name": "New Customer",
                "email": "NEW@example.com",
                "password": "long-password",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Account created. You can now log in.", response.data)
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            password_hash, role = db.execute(
                "SELECT password_hash, role FROM Account WHERE email = ?",
                ("new@example.com",),
            ).fetchone()
        finally:
            db.close()
        self.assertNotEqual(password_hash, "long-password")
        self.assertTrue(check_password_hash(password_hash, "long-password"))
        self.assertEqual(role, "customer")

    def test_admin_cli_bootstraps_private_admin_account(self):
        runner = self.app.test_cli_runner()
        result = runner.invoke(
            args=["create-admin"],
            input="New Admin\nnew-admin@example.com\nsecure-password\nsecure-password\n",
        )
        self.assertEqual(result.exit_code, 0, result.output)
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            role = db.execute(
                "SELECT role FROM Account WHERE email = ?",
                ("new-admin@example.com",),
            ).fetchone()[0]
        finally:
            db.close()
        self.assertEqual(role, "admin")

    def test_admin_searches_and_filters_ticket_status(self):
        self.create_ticket(subject="Billing question")
        self.edit_ticket(
            self.admin_client, 1, status="Resolved", subject="Billing question"
        )
        self.assertIn(
            b"Billing question",
            self.admin_client.get("/admin?q=billing&status=Resolved").data,
        )
        self.assertNotIn(
            b"Billing question",
            self.admin_client.get("/admin?status=In%20Progress").data,
        )

    def test_ticket_details_and_unknown_ticket(self):
        self.create_ticket()
        response = self.client.get("/tickets/1")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"The password reset link is not working.", response.data)
        self.assertEqual(self.client.get("/tickets/999").status_code, 404)

    def test_existing_database_migrates_unassigned_tickets(self):
        legacy_dir = tempfile.TemporaryDirectory()
        try:
            legacy_path = Path(legacy_dir.name) / "legacy.db"
            db = sqlite3.connect(legacy_path)
            db.execute(
                """
                CREATE TABLE Ticket (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Open',
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            db.execute(
                """
                INSERT INTO Ticket (customer_name, email, subject, description)
                VALUES ('Legacy Customer', 'legacy@example.com', 'Old request', 'Details')
                """
            )
            db.commit()
            db.close()

            create_app(
                {
                    "TESTING": True,
                    "DATABASE": str(legacy_path),
                    "SECRET_KEY": "migration-test",
                }
            )
            migrated = sqlite3.connect(legacy_path)
            try:
                row = migrated.execute(
                    "SELECT customer_name, owner_id FROM Ticket WHERE id = 1"
                ).fetchone()
                columns = {
                    column[1]
                    for column in migrated.execute("PRAGMA table_info(Ticket)")
                }
                history_count = migrated.execute(
                    "SELECT COUNT(*) FROM TicketStatusHistory"
                ).fetchone()[0]
            finally:
                migrated.close()
            self.assertEqual(row, ("Legacy Customer", None))
            self.assertIn("owner_id", columns)
            self.assertEqual(history_count, 0)
        finally:
            legacy_dir.cleanup()

    def test_database_contains_only_account_and_ticket_tables(self):
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            tables = db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        finally:
            db.close()
        self.assertEqual(
            tables,
            [("Account",), ("Ticket",), ("TicketStatusHistory",)],
        )


if __name__ == "__main__":
    unittest.main()
