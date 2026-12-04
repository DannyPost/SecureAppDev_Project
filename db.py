#Database access for helpdesk

import sqlite3
from pathlib import Path #adapted from Lecture 6, slide 25

from flask import current_app, g #adapted from Flask Pallets Projects (https://flask.palletsprojects.com/en/stable/appcontext/)


def get_db():

    #if statement adapted from: Flask Pallets Projects
    #source: 
    #Original example: 
    """from flask import g
        def get_db():
            if 'db' not in g:
               g.db = connect_to_database()
            return g.db"""
    
    if "db" not in g: 
        instance_folder = Path(current_app.instance_path)

        #adapted from python pathlib documentation
        #source: https://docs.python.org/3.13/library/pathlib.html#pathlib.Path.mkdir
        #original example:Path.mkdir(mode=0o777, parents=False, exist_ok=False)
        instance_folder.mkdir(mode=0o700, parents=True, exist_ok=True)

        g.db = sqlite3.connect(instance_folder / "helpdesk.sqlite3") #open db and save open connection
        g.db.row_factory = sqlite3.Row #return result and sql row

        #adapted from SQL Alchemy Foreign Key Support
        #source: https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#foreign-key-support
        #original code: cursor.execute("PRAGMA foreign_keys=ON")
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    db = get_db()

    with current_app.open_resource("schema.sql", mode="r", encoding="utf-8") as schema:
        db.executescript(schema.read())

    #version 0 of the helpdesk stored passwords as plaintext.
    db.execute("PRAGMA secure_delete = ON")
    with db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]

        if version == 0:
            db.execute("UPDATE users SET password_hash = ''")
            db.execute("PRAGMA user_version = 1")


def seed_demo_data():
    db = get_db()
    users = [
        ("Alex Student", "student@ncirl.ie", "student"),
        ("Riley Student", "student2@ncirl.ie", "student"),
        ("Sam Agent", "agent@ncirl.ie", "agent"),
    ]

    for name, email, role in users:
        db.execute(
            """
            INSERT OR IGNORE INTO users (name, email, password_hash, role)
            VALUES (?, ?, '', ?)
            """,
            (name, email, role),
        )

    samples = [
        (
            "Cannot connect to campus Wi-Fi",
            "Laptop cannot see the NCI-WiFi network from room 2.14.",
            "Open",
            "student@ncirl.ie",
        ),
        (
            "Printer jam in the library",
            "The colour printer on floor 1 shows a paper jam.",
            "In Progress",
            "student2@ncirl.ie",
        ),
    ]
    for subject, description, status, email in samples:
        db.execute(
            """
            INSERT INTO tickets (created_by, subject, description, status)
            SELECT user_id, ?, ?, ? FROM users WHERE email = ?
            AND NOT EXISTS (SELECT 1 FROM tickets WHERE subject = ?)
            """,
            (subject, description, status, email, subject),
        )
    db.commit()