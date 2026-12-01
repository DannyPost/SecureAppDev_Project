from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from db import get_db


tickets = Blueprint("tickets", __name__)


@tickets.before_request
def require_student():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("auth.login"))

    student = get_db().execute(
        "SELECT user_id FROM users WHERE user_id = ? AND role = 'student'",
        (user_id,),
    ).fetchone()
    if student is None:
        abort(403)


@tickets.route("/tickets/new", methods=["GET", "POST"])
def new_ticket():
    if request.method == "GET":
        return render_template("new_ticket.html")

    subject = request.form.get("subject", "").strip()
    description = request.form.get("description", "").strip()
    if not subject or not description:
        return render_template(
            "new_ticket.html", error="Enter both a subject and a description."
        ), 400

    db = get_db()
    saved_ticket = db.execute(
        "INSERT INTO tickets (created_by, subject, description) VALUES (?, ?, ?)",
        (session["user_id"], subject, description),
    )
    db.commit()
    flash(f"Ticket #{saved_ticket.lastrowid} submitted.")
    return redirect(url_for("home"))