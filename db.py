#Database access for helpdesk

import sqlite3
from pathlib import Path #adapted from Lecture 6, slide 25

from flask import current_app, g # adapted from Flask Pallets Projects (https://flask.palletsprojects.com/en/stable/appcontext/)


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
        #Source: https://docs.python.org/3.13/library/pathlib.html#pathlib.Path.mkdir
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
    with current_app.open_resource("schema.sql", mode="r", encoding="utf-8") as schema:
        get_db().executescript(schema.read())