# Customer Support Ticket Web App

A small Flask web application for collecting and managing customer support requests.
Users can read about the support service, submit a ticket, see the list of tickets,
open a ticket's detail page and edit it, including changing its status
(Open, In Progress or Resolved).

**Technologies:** Python, Flask, SQLite, HTML, CSS, JavaScript and pytest.

## How to run

You need Python 3.10 or newer.

1. Open a terminal in the project folder (`business-programming-project`).
2. (Optional) Create and activate a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv venv` then `source venv/bin/activate`
3. Install the packages:
   ```
   pip install -r requirements.txt
   ```
4. Start the app:
   ```
   python app.py
   ```
5. Open <http://127.0.0.1:5000> in a web browser.

The database file `tickets.db` is created automatically the first time the app runs.
The included `tickets.db` already holds a few sample tickets. Delete it to start with an empty database.

## How to run the tests

```
python -m pytest -v
```

The 11 automated tests use a temporary database, so they never change `tickets.db`.

## Project structure

```
business-programming-project/
├── app.py               Flask routes, database and validation logic
├── tickets.db           SQLite database (one table: ticket)
├── requirements.txt     Python packages needed (Flask and pytest)
├── test_app.py          Automated tests (pytest)
├── screenshots/         Screenshots of the tested pages
├── static/
│   ├── style.css        Styling for all pages
│   └── script.js        Character counter and form validation
└── templates/
    ├── base.html        Shared layout: header, navigation, footer
    ├── index.html       About the support service
    ├── tickets.html     List of all tickets
    ├── ticket_detail.html   One ticket in full
    ├── ticket_form.html     Create and edit form (shared)
    └── 404.html         "Ticket not found" page
```

## Pages

| Page | Address | What it does |
|---|---|---|
| About | `/` | Explains the support service |
| Ticket list | `/tickets` | Shows all tickets, newest first |
| New ticket | `/tickets/new` | Form to submit a ticket |
| Ticket detail | `/tickets/<id>` | Shows one ticket in full |
| Edit ticket | `/tickets/<id>/edit` | Form to change a ticket and its status |

## Database

One table, `ticket`:

| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key, added automatically |
| name | TEXT | Required |
| email | TEXT | Required, must look like an email address |
| subject | TEXT | Required, up to 100 characters |
| description | TEXT | Required, up to 1000 characters |
| status | TEXT | Open, In Progress or Resolved (new tickets start as Open) |
| created_at | TEXT | Date and time the ticket was submitted |
