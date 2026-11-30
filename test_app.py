"""Automated tests for the Customer Support Ticket Web App.

Run with:  python -m pytest -v
Each test uses its own temporary database, so the real tickets.db is never touched.
"""

import sqlite3

import pytest

import app as ticket_app

VALID_TICKET = {
    "name": "Maria Silva",
    "email": "maria@example.com",
    "subject": "Order not delivered",
    "description": "I ordered a laptop bag on Monday and it has not arrived.",
}


@pytest.fixture
def client(tmp_path):
    ticket_app.app.config["DATABASE"] = str(tmp_path / "test.db")
    ticket_app.app.config["TESTING"] = True
    ticket_app.init_db()
    with ticket_app.app.test_client() as client:
        yield client


def count_tickets():
    db = sqlite3.connect(ticket_app.app.config["DATABASE"])
    total = db.execute("SELECT COUNT(*) FROM ticket").fetchone()[0]
    db.close()
    return total


def test_about_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Customer support, all in one place" in response.data


def test_create_ticket_saves_to_database(client):
    response = client.post("/tickets/new", data=VALID_TICKET, follow_redirects=True)
    assert response.status_code == 200
    assert b"Ticket #1 has been submitted" in response.data
    assert count_tickets() == 1


def test_new_ticket_starts_as_open(client):
    client.post("/tickets/new", data=VALID_TICKET)
    response = client.get("/tickets/1")
    assert b"Open" in response.data


def test_ticket_list_shows_subject_and_status(client):
    client.post("/tickets/new", data=VALID_TICKET)
    response = client.get("/tickets")
    assert b"Order not delivered" in response.data
    assert b"Open" in response.data


def test_detail_page_shows_all_fields(client):
    client.post("/tickets/new", data=VALID_TICKET)
    response = client.get("/tickets/1")
    for value in VALID_TICKET.values():
        assert value.encode() in response.data


def test_edit_ticket_updates_fields_and_status(client):
    client.post("/tickets/new", data=VALID_TICKET)
    changed = dict(VALID_TICKET, subject="Order arrived late", status="Resolved")
    response = client.post("/tickets/1/edit", data=changed, follow_redirects=True)
    assert b"Ticket #1 has been updated" in response.data
    assert b"Order arrived late" in response.data
    assert b"Resolved" in response.data


def test_empty_field_is_rejected(client):
    bad = dict(VALID_TICKET, subject="")
    response = client.post("/tickets/new", data=bad)
    assert response.status_code == 400
    assert b"Subject is required" in response.data
    assert count_tickets() == 0


def test_invalid_email_is_rejected(client):
    bad = dict(VALID_TICKET, email="maria.example.com")
    response = client.post("/tickets/new", data=bad)
    assert response.status_code == 400
    assert b"valid email address" in response.data
    assert count_tickets() == 0


def test_invalid_status_is_rejected(client):
    client.post("/tickets/new", data=VALID_TICKET)
    bad = dict(VALID_TICKET, status="Deleted")
    response = client.post("/tickets/1/edit", data=bad)
    assert response.status_code == 400
    assert b"valid status" in response.data


def test_missing_ticket_shows_404(client):
    response = client.get("/tickets/999")
    assert response.status_code == 404
    assert b"Ticket not found" in response.data


def test_data_persists_after_restart(client):
    client.post("/tickets/new", data=VALID_TICKET)
    # Simulate a restart: a brand-new client reading the same database file.
    with ticket_app.app.test_client() as new_client:
        response = new_client.get("/tickets")
        assert b"Order not delivered" in response.data
