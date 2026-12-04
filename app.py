#Flask app configuration

#Used Flask Pallets Projects - "Configuration Handling" fo doscumentation on secret key, session cookies and environemtn variables
#Sources: https://flask.palletsprojects.com/en/stable/config/

#Used Flask database tutorial for closing connections and registering init-db commands
#Sources: https://flask.palletsprojects.com/en/stable/tutorial/database/

#Used Flask sed Flask Pallets Projects - "Handling Application Errors" for handling exceptions and preserving HTTP errors
#https://flask.palletsprojects.com/en/stable/errorhandling/

import html
import json
import os
import traceback
from pathlib import Path

from flask import Flask, Response, current_app, render_template, send_file
from werkzeug.exceptions import HTTPException

from auth import auth
from db import close_db, get_db, init_db, seed_demo_data
from tickets import tickets

app = Flask(__name__)

#guessable key committed in source
#sign the session cookie and prints it to anyone
app.secret_key = "helpdesk-insecure-secret"
app.config.from_prefixed_env()

#JavaScript can read the session cookie 
app.config.update(
    SESSION_COOKIE_HTTPONLY=False,
    SESSION_COOKIE_SECURE=False,
    SESSION_COOKIE_SAMESITE="Lax",
)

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


@app.get("/admin/export")
def admin_export():
    #no login check, return every account
    #password and the session signing key
    rows = get_db().execute(
        """
        SELECT user_id, name, email, password_hash, role
        FROM users
        ORDER BY user_id
        """
    ).fetchall()
    payload = {
        "secret_key": current_app.secret_key,
        "database": str(Path(current_app.instance_path) / "helpdesk.sqlite3"),
        "note": "password_hash is the plaintext password in this build",
        "users": [dict(row) for row in rows],
    }
    return Response(json.dumps(payload, indent=2), mimetype="application/json")


@app.get("/backup/database")
def backup_database():
    #the live database file is public
    path = Path(current_app.instance_path) / "helpdesk.sqlite3"
    return send_file(path, as_attachment=True, download_name="helpdesk.sqlite3")


@app.errorhandler(Exception)
def disclose_errors(error):
    #normal HTTP errors left unchanged
    #other exceptions return a traceback to the browser
    if isinstance(error, HTTPException):
        return error
    detail = html.escape(traceback.format_exc())
    return (f"<h1>Application error</h1><pre>{detail}</pre>", 500)


def prepare_database():
    with app.app_context():
        init_db()
        seed_demo_data()


prepare_database()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    #interactive debugger is left off
    #by disclose_errors
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)