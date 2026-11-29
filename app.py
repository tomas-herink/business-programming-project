# Customer Support Ticket web application.
# Flask receives browser requests and returns HTML pages.

from flask import Flask, render_template

app = Flask(__name__)


# GET / shows the homepage.
@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    # Start the local development server at http://127.0.0.1:5000.
    app.run(debug=True)
