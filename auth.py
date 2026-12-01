#student sign in flow adapted from the Flask tutorial "Blueprints and Views"
#https://flask.palletsprojects.com/en/stable/tutorial/views/#login

from flask import Blueprint, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from db import get_db

#group the sign in routes under the name auth
auth = Blueprint("auth", __name__)
@auth.before_app_request
def load_user():
    g.user = None
    user_id = session.get("user_id")

    if user_id is not None:
        g.user = get_db().execute(
            "SELECT user_id, role FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()

        if g.user is None:
            session.clear()


@auth.get("/login")
def login():
    #show form when a student opens the sign in page
    return render_template("login.html")


@auth.post("/login")
def sign_in():
    #trim spaces around the email, spaces can be part of the password
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    #look up a student account by email SQLite binds the email to the ?
    student = get_db().execute(
        """
        SELECT user_id, password_hash
        FROM users
        WHERE email = ?
        """,
        (email,),
    ).fetchone()

    #adapted from lecture 5, slide 28 (Check the stored hash and use one message for either failure)
    if student is None or not check_password_hash(student["password_hash"], password):
        return render_template("login.html", error="Incorrect email or password.")

    #adapted from Lecture 5, slides 5–7 (Remember the signed-in student across requests)
    session.clear()
    session["user_id"] = student["user_id"]
    return redirect(url_for("home"))

@auth.post("/logout")
def logout():
    #clear session so the next request treats the student as signed out
    session.clear()
    return redirect(url_for("home"))