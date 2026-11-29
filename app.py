# Customer Support Ticket web application.
# Flask receives browser requests and returns HTML pages.
# SQLite stores the tickets in a single local database file.

import sqlite3

from flask import Flask, render_template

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


# GET / shows the homepage.
@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    init_db()
    # Start the local development server at http://127.0.0.1:5000.
    app.run(debug=True)
