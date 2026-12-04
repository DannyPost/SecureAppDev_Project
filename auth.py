#student sign in flow adapted from the Flask tutorial "Blueprints and Views"
#https://flask.palletsprojects.com/en/stable/tutorial/views/#login

import sqlite3
from flask import Blueprint, g, redirect, render_template, request, session, url_for
from db import get_db
from werkzeug.security import check_password_hash
from log import log

#group the sign in routes under the name auth
auth = Blueprint("auth", __name__)
@auth.before_app_request
def load_user():
    g.user = None
    user_id = session.get("user_id")

    if user_id is not None:
        g.user = get_db().execute(
            """
            SELECT user_id, name, email, role
            FROM users WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        if g.user is None:
            session.clear()


@auth.get("/login")
def login():
    #show form when a student opens the sign in page
    return render_template("login.html")


@auth.post("/login")
def sign_in():
    email = request.form.get("email", "")
    password = request.form.get("password", "")

    try:
        student = get_db().execute(
            "SELECT user_id, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    except sqlite3.Error:
        log.error("login_database_error route=/login")
        return render_template(
            "login.html",
            error="Unable to sign in. Please try again.",
            email=email,
        ), 500

    if (
        student is None
        or not student["password_hash"]
        or not check_password_hash(student["password_hash"], password)
    ):
        actor = student["user_id"] if student is not None else "unknown"
        log.warning("login_failed user_id=%s route=/login", actor)
        return render_template(
            "login.html",
            error="Incorrect email or password.",
            email=email,
        )

    session.clear()
    session["user_id"] = student["user_id"]
    log.info("login_success user_id=%s route=/login", student["user_id"])
    return redirect(url_for("home"))

@auth.post("/logout")
def logout():
    if g.user is not None:
        log.info("logout user_id=%s route=/logout", g.user["user_id"])

    session.clear()
    return redirect(url_for("home"))