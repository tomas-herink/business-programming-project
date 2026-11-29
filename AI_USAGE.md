# AI usage note

This file records how an AI coding assistant was used while building this educational prototype. It does not say that the project authors have reviewed, corrected, or understood the code. That review still needs to be done by the students.

## AI tool

Grok, an AI coding assistant, wrote the application files in this repository from the assignment brief.

## Tasks the AI assisted with

- Creating the Flask application in `app.py`
- Creating the HTML templates, `static/style.css`, and `static/script.js`
- Creating `.gitignore`, `requirements.txt`, and `README.md`
- Choosing a simple project layout with one Python file and no extra frameworks
- Making the Git commits that match the implementation stages

## Technical decisions made by the AI

- All page and database logic stays in `app.py`, using ordinary functions.
- SQLite is accessed with Python's built-in `sqlite3` module and parameterised queries.
- A new ticket omits the status column on insert, so the database default `Open` is used.
- Email addresses are checked with a short regular expression in the standard `re` module. No validation library was added.
- Empty values are rejected after removing surrounding spaces. Status must be exactly `Open` or `Resolved`.
- A missing ticket id uses Flask's normal 404 response.
- The only JavaScript behaviour is a character counter on the description field.
- Flask 3.1.3 is pinned in `requirements.txt` because it was the current stable release when the files were created.
- The development server is started with `app.run(debug=True)` for local learning. The README states that this prototype is not for public deployment.

## What still needs human review

Students should read every file and be able to explain it. In particular, check:

- That each route matches the assignment
- That tickets are saved, listed, viewed, edited, and still present after a restart
- That invalid input is rejected and a missing ticket returns 404
- That the character counter updates while typing
- That nothing beyond the assignment has been added

A local smoke test was run while building the application. Students still need to read the code, run it themselves, and confirm the results. The existence of this file is not a claim that they have already done so.
