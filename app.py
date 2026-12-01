from flask import Flask, render_template
from db import close_db, init_db
from auth import auth
from tickets import tickets

app = Flask(__name__)
app.config.from_prefixed_env()
app.register_blueprint(auth)
app.register_blueprint(tickets)
app.teardown_appcontext(close_db)


@app.cli.command("init-db")
def init_db_command():
    #create the helpdesk tables from schema.sql
    init_db()
    print("Helpdesk database initialised.")


@app.get("/")
def home():
    return render_template("home.html")