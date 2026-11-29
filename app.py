# Customer Support Ticket web application.
# Flask receives browser requests and returns HTML pages.
# SQLite stores the tickets in a single local database file.

import re
import sqlite3

from flask import Flask, abort, redirect, render_template, request

app = Flask(__name__)

# The database file is created in the project folder when the app starts.
DATABASE = "tickets.db"


def get_db_connection():
    """Open a connection to the SQLite database."""
    connection = sqlite3.connect(DATABASE)
    # Rows can be read by column name, for example ticket["subject"].
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """Create the tickets table if it does not already exist."""
    connection = get_db_connection()
    # One table holds every support ticket. New tickets start as Open.
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open'
        )
        """
    )
    connection.commit()
    connection.close()


def is_valid_email(email):
    """Return True when the address looks like name@example.com."""
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return re.fullmatch(pattern, email) is not None


# GET / shows the homepage.
@app.route("/")
def home():
    return render_template("index.html")


# GET /tickets/new shows the form. POST /tickets/new saves a ticket.
@app.route("/tickets/new", methods=["GET", "POST"])
def create_ticket():
    error = None
    # These values refill the form if the user needs to correct a mistake.
    form_data = {
        "name": "",
        "email": "",
        "subject": "",
        "description": "",
    }

    # POST means the user submitted the form.
    if request.method == "POST":
        form_data["name"] = request.form.get("name", "").strip()
        form_data["email"] = request.form.get("email", "").strip()
        form_data["subject"] = request.form.get("subject", "").strip()
        form_data["description"] = request.form.get("description", "").strip()

        if (
            form_data["name"] == ""
            or form_data["email"] == ""
            or form_data["subject"] == ""
            or form_data["description"] == ""
        ):
            error = "All fields are required."
        elif not is_valid_email(form_data["email"]):
            error = "Please enter a valid email address."
        else:
            connection = get_db_connection()
            # The ? placeholders keep user input out of the SQL text.
            # Status is omitted so the database default "Open" is used.
            connection.execute(
                "INSERT INTO tickets (name, email, subject, description) VALUES (?, ?, ?, ?)",
                (
                    form_data["name"],
                    form_data["email"],
                    form_data["subject"],
                    form_data["description"],
                ),
            )
            connection.commit()
            connection.close()
            return redirect("/tickets")

    return render_template("create_ticket.html", error=error, form_data=form_data)


# GET /tickets shows every ticket in a table.
@app.route("/tickets")
def list_tickets():
    connection = get_db_connection()
    tickets = connection.execute(
        "SELECT id, name, subject, status FROM tickets ORDER BY id"
    ).fetchall()
    connection.close()
    return render_template("tickets.html", tickets=tickets)


# GET /tickets/<id> shows one ticket, or 404 if that id does not exist.
@app.route("/tickets/<int:ticket_id>")
def ticket_detail(ticket_id):
    connection = get_db_connection()
    ticket = connection.execute(
        "SELECT * FROM tickets WHERE id = ?",
        (ticket_id,),
    ).fetchone()
    connection.close()

    if ticket is None:
        abort(404)

    return render_template("ticket_detail.html", ticket=ticket)


# GET /tickets/<id>/edit shows the form. POST saves the changes.
@app.route("/tickets/<int:ticket_id>/edit", methods=["GET", "POST"])
def edit_ticket(ticket_id):
    connection = get_db_connection()
    ticket = connection.execute(
        "SELECT * FROM tickets WHERE id = ?",
        (ticket_id,),
    ).fetchone()

    if ticket is None:
        connection.close()
        abort(404)

    error = None

    # POST means the user submitted the edited ticket.
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()
        status = request.form.get("status", "").strip()

        if (
            name == ""
            or email == ""
            or subject == ""
            or description == ""
            or status == ""
        ):
            error = "All fields are required."
        elif not is_valid_email(email):
            error = "Please enter a valid email address."
        elif status not in ("Open", "Resolved"):
            error = "Status must be Open or Resolved."
        else:
            connection.execute(
                """
                UPDATE tickets
                SET name = ?, email = ?, subject = ?, description = ?, status = ?
                WHERE id = ?
                """,
                (name, email, subject, description, status, ticket_id),
            )
            connection.commit()
            connection.close()
            return redirect(f"/tickets/{ticket_id}")

        # Show the values just submitted when validation fails.
        ticket = {
            "id": ticket_id,
            "name": name,
            "email": email,
            "subject": subject,
            "description": description,
            "status": status,
        }

    connection.close()
    return render_template("edit_ticket.html", ticket=ticket, error=error)


if __name__ == "__main__":
    init_db()
    # Start the local development server at http://127.0.0.1:5000.
    app.run(debug=True)
