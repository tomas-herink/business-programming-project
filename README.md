# Customer Support Ticket Web App

Customers need a simple way to send a support request and see whether it is still open or has been resolved. This small web application stores those requests and lets someone update them.

It is a local educational prototype for a Business Programming assignment. It is not intended for public production deployment.

## Purpose

The application shows a basic web workflow:

- A customer submits a support ticket.
- The ticket is stored with the status Open.
- Anyone using the application can view the tickets.
- A ticket can be updated and marked Resolved.

There are no user accounts. Anyone who opens the site on this computer can create and edit tickets.

## Technologies

- Python 3
- Flask
- SQLite, through Python's built-in `sqlite3` module
- HTML pages rendered with Jinja templates
- Bootstrap 5, loaded from a CDN for layout and form styling
- A small local stylesheet for ticket status colours
- A small amount of JavaScript

Flask is the only external Python package. Bootstrap is loaded in the browser from a CDN, so it does not need to be installed.

## Main functionality

- A homepage explains what the application does.
- A form creates a ticket. Name, email, subject, and description are required.
- A table lists every ticket.
- A detail page shows one ticket.
- An edit form updates the ticket. Status can be Open or Resolved.
- The description box shows a live character count.

## Project structure

```
app.py                  Application routes, validation, and database code
requirements.txt        Python packages to install
tickets.db              SQLite database, included in the repository
templates/              HTML pages
static/style.css        Ticket status colours and description spacing
static/script.js        Description character counter
```

## How the database works

The file `tickets.db` is a SQLite database. It is included in the repository, so the saved tickets are available after cloning. If the file is missing, the application creates it in the project folder when it starts. There is one table, `tickets`, with these columns:

| Column | Type | Notes |
| --- | --- | --- |
| id | INTEGER PRIMARY KEY AUTOINCREMENT | Ticket number |
| name | TEXT NOT NULL | Customer name |
| email | TEXT NOT NULL | Email address |
| subject | TEXT NOT NULL | Short subject |
| description | TEXT NOT NULL | Request details |
| status | TEXT NOT NULL DEFAULT 'Open' | Open or Resolved |

The application uses short SQL statements: `CREATE TABLE IF NOT EXISTS`, `INSERT`, `SELECT`, and `UPDATE`. User input is passed separately from the SQL text so it is not treated as part of the command.

Stopping the application does not delete the database file, so tickets are still there the next time it starts.

## How the pieces work together

The browser requests a page, such as the homepage or the ticket form. Flask, running in Python, receives that request and decides which function should handle it. That function reads or writes the SQLite database when a ticket is involved, then asks Jinja to fill an HTML template. The browser displays the HTML. Bootstrap supplies the page layout, and `style.css` colours an open ticket orange and a resolved ticket green. On the create and edit pages, `script.js` listens to the description box and updates the character count in the page. No separate web server or build step is required. An internet connection is needed the first time the browser downloads Bootstrap.

## Install and run on Windows

Open a terminal in this project folder.

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Install and run on macOS or Linux

Open a terminal in this project folder.

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser. No other configuration is required.

Press Ctrl+C in the terminal to stop the application.
