"""Customer Support Ticket Web App.

A small Flask application that lets users submit support tickets,
see all tickets, open and edit a ticket,including its status.
Data is stored in a SQLite table called `ticket`.
"""

import os
import re
import sqlite3
from datetime import datetime

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

# To ensure that the database is always found next to app.py, regardless of where the app is run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# creates the web app called 'app'
app = Flask(__name__)
app.config["DATABASE"] = os.path.join(BASE_DIR, "tickets.db")
app.config["SECRET_KEY"] = "change-this-key-for-real-use"

# The possible status values of a ticket.
STATUSES = ["Open", "In Progress", "Resolved"]

# Length limits shared with the JavaScript checks.
MAX_SUBJECT = 100
MAX_DESCRIPTION = 1000

# to check that emails look like emails.
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    """Open one database connection per request and reuse it."""
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # lets us use row["name"]
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """Close the connection when the request finishes."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the ticket table if it does not exist yet."""
    db = sqlite3.connect(app.config["DATABASE"])
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS ticket (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            email       TEXT NOT NULL,
            subject     TEXT NOT NULL,
            description TEXT NOT NULL,
            status      TEXT NOT NULL DEFAULT 'Open',
            created_at  TEXT NOT NULL
        )
        """
    )
    db.commit()
    db.close()


def get_ticket_or_404(ticket_id):
    """Fetch one ticket or show a 'Not Found' page if it does not exist."""
    ticket = get_db().execute(
        "SELECT * FROM ticket WHERE id = ?", (ticket_id,)
    ).fetchone()
    if ticket is None:
        abort(404)
    return ticket


# ---------------------------------------------------------------------------
# Validation (server side; the browser also checks with JavaScript)
# ---------------------------------------------------------------------------

def validate_ticket(form, check_status=False):
    """Return a list of error messages. An empty list means the data is valid."""
    errors = []
    name = form.get("name", "").strip()
    email = form.get("email", "").strip()
    subject = form.get("subject", "").strip()
    description = form.get("description", "").strip()

    if not name:
        errors.append("Name is required.")
    if not email:
        errors.append("Email is required.")
    elif not EMAIL_PATTERN.match(email):
        errors.append("Please enter a valid email address.")
    if not subject:
        errors.append("Subject is required.")
    elif len(subject) > MAX_SUBJECT:
        errors.append(f"Subject must be {MAX_SUBJECT} characters or fewer.")
    if not description:
        errors.append("Description is required.")
    elif len(description) > MAX_DESCRIPTION:
        errors.append(f"Description must be {MAX_DESCRIPTION} characters or fewer.")
    if check_status and form.get("status") not in STATUSES:
        errors.append("Please choose a valid status.")
    return errors


# ---------------------------------------------------------------------------
# Routes (pages)
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Page explaining the support service."""
    return render_template("index.html")


@app.route("/tickets")
def list_tickets():
    """Page listing all submitted tickets, newest first."""
    tickets = get_db().execute(
        "SELECT id, name, subject, status, created_at FROM ticket ORDER BY id DESC"
    ).fetchall()
    return render_template("tickets.html", tickets=tickets)


@app.route("/tickets/new", methods=["GET", "POST"])
def new_ticket():
    """Show the create form (GET) or save a new ticket (POST)."""
    if request.method == "POST":
        errors = validate_ticket(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("ticket_form.html", ticket=request.form, mode="new"), 400

        db = get_db()
        cursor = db.execute(
            """INSERT INTO ticket (name, email, subject, description, status, created_at)
               VALUES (?, ?, ?, ?, 'Open', ?)""",
            (
                request.form["name"].strip(),
                request.form["email"].strip(),
                request.form["subject"].strip(),
                request.form["description"].strip(),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        db.commit()
        flash(f"Thank you! Ticket #{cursor.lastrowid} has been submitted.", "success")
        return redirect(url_for("ticket_detail", ticket_id=cursor.lastrowid))

    return render_template("ticket_form.html", ticket={}, mode="new")


@app.route("/tickets/<int:ticket_id>")
def ticket_detail(ticket_id):
    """Detail page for one ticket."""
    ticket = get_ticket_or_404(ticket_id)
    return render_template("ticket_detail.html", ticket=ticket)


@app.route("/tickets/<int:ticket_id>/edit", methods=["GET", "POST"])
def edit_ticket(ticket_id):
    """Show the edit form (GET) or save the changes (POST)."""
    ticket = get_ticket_or_404(ticket_id)

    if request.method == "POST":
        errors = validate_ticket(request.form, check_status=True)
        if errors:
            for message in errors:
                flash(message, "error")
            data = dict(request.form, id=ticket_id)
            return render_template("ticket_form.html", ticket=data, mode="edit",
                                   statuses=STATUSES), 400

        db = get_db()
        db.execute(
            """UPDATE ticket
               SET name = ?, email = ?, subject = ?, description = ?, status = ?
               WHERE id = ?""",
            (
                request.form["name"].strip(),
                request.form["email"].strip(),
                request.form["subject"].strip(),
                request.form["description"].strip(),
                request.form["status"],
                ticket_id,
            ),
        )
        db.commit()
        flash(f"Ticket #{ticket_id} has been updated.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    return render_template("ticket_form.html", ticket=ticket, mode="edit", statuses=STATUSES)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


@app.context_processor
def limits():
    """Make the length limits available in every template."""
    return {"MAX_SUBJECT": MAX_SUBJECT, "MAX_DESCRIPTION": MAX_DESCRIPTION}


# Make sure the table exists whenever the app starts.
init_db()

if __name__ == "__main__":
    app.run(debug=True)
