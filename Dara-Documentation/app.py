import click
import hmac
import os
import re
import secrets
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash


STATUSES = ("Open", "In Progress", "Resolved")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-key-change-before-deploy"),
        DATABASE=str(Path(app.root_path) / "database.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS Account (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL CHECK (length(trim(name)) > 0),
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('customer', 'admin')),
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS Ticket (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL CHECK (length(trim(customer_name)) > 0),
                email TEXT NOT NULL CHECK (length(trim(email)) > 0),
                subject TEXT NOT NULL CHECK (length(trim(subject)) > 0),
                description TEXT NOT NULL CHECK (length(trim(description)) > 0),
                status TEXT NOT NULL DEFAULT 'Open'
                    CHECK (status IN ('Open', 'In Progress', 'Resolved')),
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                owner_id INTEGER REFERENCES Account(id) ON DELETE SET NULL
            )
            """
        )
        ticket_columns = {
            row["name"] for row in db.execute("PRAGMA table_info(Ticket)").fetchall()
        }
        if "owner_id" not in ticket_columns:
            db.execute(
                "ALTER TABLE Ticket ADD COLUMN owner_id INTEGER REFERENCES Account(id) ON DELETE SET NULL"
            )
        db.execute(
            "CREATE INDEX IF NOT EXISTS Ticket_owner_id_idx ON Ticket(owner_id)"
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS TicketStatusHistory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL REFERENCES Ticket(id) ON DELETE CASCADE,
                from_status TEXT CHECK (
                    from_status IS NULL OR from_status IN ('Open', 'In Progress', 'Resolved')
                ),
                to_status TEXT NOT NULL
                    CHECK (to_status IN ('Open', 'In Progress', 'Resolved')),
                changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                changed_by_account_id INTEGER
                    REFERENCES Account(id) ON DELETE SET NULL
            )
            """
        )
        db.execute(
            """
            CREATE INDEX IF NOT EXISTS TicketStatusHistory_ticket_idx
            ON TicketStatusHistory(ticket_id, id)
            """
        )
        db.commit()

    with app.app_context():
        init_db()

    def valid_name(name):
        return bool(name) and any(char.isalpha() for char in name) and not any(
            char.isnumeric() for char in name
        )

    @app.before_request
    def load_request_state():
        g.user = None
        user_id = session.get("user_id")
        if user_id is not None:
            user = get_db().execute(
                "SELECT id, name, email, role FROM Account WHERE id = ?", (user_id,)
            ).fetchone()
            if user is None:
                session.clear()
            else:
                g.user = user

        csrf_token = session.get("_csrf_token")
        if csrf_token is None:
            csrf_token = secrets.token_urlsafe(32)
            session["_csrf_token"] = csrf_token
        g.csrf_token = csrf_token

        if request.method == "POST":
            submitted_token = request.form.get("_csrf_token", "")
            if not hmac.compare_digest(csrf_token, submitted_token):
                abort(400, description="Invalid form submission. Refresh and try again.")

    @app.context_processor
    def inject_template_state():
        return {"csrf_token": g.csrf_token}

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    def role_required(role):
        def decorator(view):
            @wraps(view)
            @login_required
            def wrapped(*args, **kwargs):
                if g.user["role"] != role:
                    abort(403)
                return view(*args, **kwargs)

            return wrapped

        return decorator

    def validate_ticket_form(include_status=False):
        fields = {
            "customer_name": request.form.get("customer_name", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
            "subject": request.form.get("subject", "").strip(),
            "description": request.form.get("description", "").strip(),
        }
        errors = []
        labels = {
            "customer_name": "Customer name",
            "email": "Email address",
            "subject": "Subject",
            "description": "Description",
        }
        for field, value in fields.items():
            if not value:
                errors.append(f"{labels[field]} is required.")
        if fields["customer_name"] and not valid_name(fields["customer_name"]):
            errors.append("Enter a customer name without numbers.")
        if fields["email"] and not EMAIL_PATTERN.fullmatch(fields["email"]):
            errors.append("Enter a valid email address.")

        status = request.form.get("status", "").strip() if include_status else None
        if include_status and status not in STATUSES:
            errors.append("Select a valid ticket status.")
        return fields, status, errors

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/register", methods=("GET", "POST"))
    def register():
        if g.user is not None:
            return redirect(url_for("admin_dashboard" if g.user["role"] == "admin" else "ticket_list"))

        values = {
            "name": "",
            "email": "",
        }
        if request.method == "POST":
            values = {
                "name": request.form.get("name", "").strip(),
                "email": request.form.get("email", "").strip().lower(),
            }
            password = request.form.get("password", "")
            errors = []
            if not values["name"]:
                errors.append("Name is required.")
            elif not valid_name(values["name"]):
                errors.append("Enter a name without numbers.")
            if not values["email"]:
                errors.append("Email address is required.")
            elif not EMAIL_PATTERN.fullmatch(values["email"]):
                errors.append("Enter a valid email address.")
            if len(password) < 8:
                errors.append("Password must be at least 8 characters.")
            if get_db().execute(
                "SELECT 1 FROM Account WHERE email = ?", (values["email"],)
            ).fetchone():
                errors.append("An account with that email already exists.")

            if errors:
                for error in errors:
                    flash(error, "error")
                return render_template("auth.html", mode="register", values=values), 400

            get_db().execute(
                """
                INSERT INTO Account (name, email, password_hash, role)
                VALUES (?, ?, ?, 'customer')
                """,
                (values["name"], values["email"], generate_password_hash(password)),
            )
            get_db().commit()
            flash("Account created. You can now log in.", "success")
            return redirect(url_for("login"))

        return render_template("auth.html", mode="register", values=values)

    @app.route("/login", methods=("GET", "POST"))
    def login():
        if g.user is not None:
            return redirect(url_for("admin_dashboard" if g.user["role"] == "admin" else "ticket_list"))

        values = {"email": ""}
        if request.method == "POST":
            values["email"] = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM Account WHERE email = ?", (values["email"],)
            ).fetchone()
            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Email or password is incorrect.", "error")
                return render_template("auth.html", mode="login", values=values), 401

            session.clear()
            session["user_id"] = user["id"]
            flash("You are now logged in.", "success")
            return redirect(
                url_for("admin_dashboard" if user["role"] == "admin" else "ticket_list")
            )

        return render_template("auth.html", mode="login", values=values)

    @app.route("/logout", methods=("POST",))
    @login_required
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("home"))

    @app.route("/tickets/new", methods=("GET", "POST"))
    @role_required("customer")
    def create_ticket():
        if request.method == "POST":
            fields, _status, errors = validate_ticket_form()
            if errors:
                for error in errors:
                    flash(error, "error")
                return render_template(
                    "ticket_form.html",
                    ticket=None,
                    values=fields,
                    is_admin=False,
                ), 400

            cursor = get_db().execute(
                """
                INSERT INTO Ticket (customer_name, email, subject, description, owner_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (*fields.values(), g.user["id"]),
            )
            ticket_id = cursor.lastrowid
            get_db().execute(
                """
                INSERT INTO TicketStatusHistory
                    (ticket_id, from_status, to_status, changed_by_account_id)
                VALUES (?, NULL, 'Open', ?)
                """,
                (ticket_id, g.user["id"]),
            )
            get_db().commit()
            flash("Your support ticket was created successfully.", "success")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        return render_template(
            "ticket_form.html",
            ticket=None,
            values={"customer_name": g.user["name"], "email": g.user["email"]},
            is_admin=False,
        )

    @app.route("/tickets")
    @role_required("customer")
    def ticket_list():
        query = request.args.get("q", "").strip()
        params = [g.user["id"]]
        sql = "SELECT * FROM Ticket WHERE owner_id = ?"
        if query:
            like_query = f"%{query}%"
            sql += """
                AND (
                    CAST(id AS TEXT) LIKE ?
                    OR customer_name LIKE ?
                    OR email LIKE ?
                    OR subject LIKE ?
                )
            """
            params.extend([like_query] * 4)
        tickets = get_db().execute(
            sql + " ORDER BY id DESC", params
        ).fetchall()
        return render_template("tickets.html", tickets=tickets, query=query)

    @app.route("/admin")
    @role_required("admin")
    def admin_dashboard():
        query = request.args.get("q", "").strip()
        status_filter = request.args.get("status", "").strip()
        if status_filter and status_filter not in STATUSES:
            abort(400)

        db = get_db()
        counts = {status: 0 for status in STATUSES}
        for row in db.execute(
            "SELECT status, COUNT(*) AS total FROM Ticket GROUP BY status"
        ).fetchall():
            counts[row["status"]] = row["total"]

        conditions = []
        params = []
        if query:
            like_query = f"%{query}%"
            conditions.append(
                """
                (
                    CAST(Ticket.id AS TEXT) LIKE ?
                    OR Ticket.customer_name LIKE ?
                    OR Ticket.email LIKE ?
                    OR Ticket.subject LIKE ?
                )
                """
            )
            params.extend([like_query] * 4)
        if status_filter:
            conditions.append("Ticket.status = ?")
            params.append(status_filter)

        sql = """
            SELECT Ticket.*, Account.name AS account_name
            FROM Ticket
            LEFT JOIN Account ON Ticket.owner_id = Account.id
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        tickets = db.execute(sql + " ORDER BY Ticket.id DESC", params).fetchall()
        return render_template(
            "admin.html",
            tickets=tickets,
            counts=counts,
            query=query,
            status_filter=status_filter,
            statuses=STATUSES,
        )

    @app.route("/tickets/<int:ticket_id>")
    @login_required
    def ticket_detail(ticket_id):
        ticket = get_db().execute(
            """
            SELECT Ticket.*, Account.name AS account_name
            FROM Ticket
            LEFT JOIN Account ON Ticket.owner_id = Account.id
            WHERE Ticket.id = ?
            """,
            (ticket_id,),
        ).fetchone()
        if ticket is None:
            abort(404)
        if g.user["role"] != "admin" and ticket["owner_id"] != g.user["id"]:
            abort(404)
        status_history = get_db().execute(
            """
            SELECT TicketStatusHistory.*, Account.name AS changed_by_name
            FROM TicketStatusHistory
            LEFT JOIN Account ON TicketStatusHistory.changed_by_account_id = Account.id
            WHERE TicketStatusHistory.ticket_id = ?
            ORDER BY TicketStatusHistory.id DESC
            """,
            (ticket_id,),
        ).fetchall()
        return render_template(
            "ticket_detail.html",
            ticket=ticket,
            is_admin=g.user["role"] == "admin",
            status_history=status_history,
        )

    @app.route("/tickets/<int:ticket_id>/edit", methods=("GET", "POST"))
    @login_required
    def edit_ticket(ticket_id):
        db = get_db()
        ticket = db.execute(
            """
            SELECT Ticket.*, Account.name AS account_name
            FROM Ticket
            LEFT JOIN Account ON Ticket.owner_id = Account.id
            WHERE Ticket.id = ?
            """,
            (ticket_id,),
        ).fetchone()
        if ticket is None:
            abort(404)

        is_admin = g.user["role"] == "admin"
        if not is_admin and ticket["owner_id"] != g.user["id"]:
            abort(404)

        if request.method == "POST":
            fields, status, errors = validate_ticket_form(include_status=is_admin)
            if errors:
                for error in errors:
                    flash(error, "error")
                values = {**fields, "status": status or ticket["status"]}
                return render_template(
                    "ticket_form.html",
                    ticket=ticket,
                    values=values,
                    is_admin=is_admin,
                ), 400

            if is_admin:
                db.execute(
                    """
                    UPDATE Ticket
                    SET customer_name = ?, email = ?, subject = ?, description = ?,
                        status = ?, updated_at = strftime('%Y-%m-%d %H:%M:%f', 'now')
                    WHERE id = ?
                    """,
                    (*fields.values(), status, ticket_id),
                )
                if status != ticket["status"]:
                    db.execute(
                        """
                        INSERT INTO TicketStatusHistory
                            (ticket_id, from_status, to_status, changed_by_account_id)
                        VALUES (?, ?, ?, ?)
                        """,
                        (ticket_id, ticket["status"], status, g.user["id"]),
                    )
            else:
                db.execute(
                    """
                    UPDATE Ticket
                    SET customer_name = ?, email = ?, subject = ?, description = ?,
                        updated_at = strftime('%Y-%m-%d %H:%M:%f', 'now')
                    WHERE id = ? AND owner_id = ?
                    """,
                    (*fields.values(), ticket_id, g.user["id"]),
                )
            db.commit()
            flash("Your ticket was updated successfully.", "success")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        values = dict(ticket)
        return render_template(
            "ticket_form.html",
            ticket=ticket,
            values=values,
            is_admin=is_admin,
        )

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Admin name")
    @click.option("--email", prompt="Admin email")
    @click.password_option("--password", confirmation_prompt=True)
    def create_admin(name, email, password):
        """Create an administrator account from a private terminal."""
        name = name.strip()
        email = email.strip().lower()
        if not valid_name(name):
            raise click.ClickException("Enter an admin name without numbers.")
        if not EMAIL_PATTERN.fullmatch(email):
            raise click.ClickException("Enter a valid admin email address.")
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters.")

        db = get_db()
        if db.execute("SELECT 1 FROM Account WHERE email = ?", (email,)).fetchone():
            raise click.ClickException("An account with that email already exists.")
        db.execute(
            """
            INSERT INTO Account (name, email, password_hash, role)
            VALUES (?, ?, ?, 'admin')
            """,
            (name, email, generate_password_hash(password)),
        )
        db.commit()
        click.echo(f"Administrator account created for {email}.")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", "5000")))
