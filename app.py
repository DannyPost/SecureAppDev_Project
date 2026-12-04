#Flask app configuration

#Used Flask Pallets Projects - "Configuration Handling" fo doscumentation on secret key, session cookies and environemtn variables
#Sources: https://flask.palletsprojects.com/en/stable/config/

#Used Flask database tutorial for closing connections and registering init-db commands
#Sources: https://flask.palletsprojects.com/en/stable/tutorial/database/

#Used Flask sed Flask Pallets Projects - "Handling Application Errors" for handling exceptions and preserving HTTP errors
#https://flask.palletsprojects.com/en/stable/errorhandling/

#Fix for data exposure vulnerability
import os

import click
from flask import Flask, render_template
from werkzeug.security import generate_password_hash

from auth import auth
from db import close_db, get_db, init_db, seed_demo_data
from tickets import tickets
from log import configure_security_log

app = Flask(__name__)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
app.config.from_prefixed_env()

if not app.secret_key:
    raise RuntimeError("Set FLASK_SECRET_KEY before starting the secure helpdesk.")

configure_security_log(app)
app.register_blueprint(auth)
app.register_blueprint(tickets)
app.teardown_appcontext(close_db)


@app.cli.command("init-db")
def init_db_command():
    #create the helpdesk tables from schema.sql
    init_db()
    seed_demo_data()
    print("Helpdesk database initialised.")


@app.get("/")
def home():
    return render_template("home.html")


@app.cli.command("set-password")
@click.argument("email")
def set_password(email):
    #set a helpdesk account password from the local terminal
    password = click.prompt(
        "New password",
        hide_input=True,
        confirmation_prompt=True,
    )

    if not password.strip():
        raise click.ClickException("Enter a non-empty password.")

    with get_db() as db:
        updated = db.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?",
            (generate_password_hash(password), email),
        )
        if updated.rowcount == 0:
            raise click.ClickException("Unknown helpdesk account.")

    click.echo("Password updated.")

def prepare_database():
    with app.app_context():
        init_db()
        seed_demo_data()


prepare_database()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    #interactive debugger is left off
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)