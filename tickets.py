from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from db import get_db


tickets = Blueprint("tickets", __name__)
STATUSES = ("Open", "In Progress", "Resolved")

@tickets.before_request
def require_user():
    if g.user is None:
        return redirect(url_for("auth.login"))


@tickets.route("/tickets/new", methods=["GET", "POST"])
def new_ticket():
    # Only students can create support tickets
    if g.user["role"] != "student":
        abort(403)

    error = None

    # Process submitted ticket form
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()

        # Check that both fields have been completed
        if not subject or not description:
            error = "Subject and description are required."

        else:
            db = get_db()

            # Insert the new support ticket into the database
            db.execute(
                """
                INSERT INTO tickets
                (subject, description, status, created_by)
                VALUES (?, ?, ?, ?)
                """,
                (subject, description, "Open", g.user["user_id"]),
            )

            db.commit()

            flash("Support ticket created successfully.")

            # Redirect the student to their tickets
            return redirect(url_for("tickets.list_tickets"))

    # Display the ticket creation form
    return render_template("new_ticket.html", error=error)


@tickets.get("/tickets")
def list_tickets():
    query = request.args.get("q", "").strip()

    rows = get_db().execute(
        """
        SELECT t.ticket_id, t.subject, t.status, u.name AS student_name
        FROM tickets AS t
        JOIN users AS u ON u.user_id = t.created_by
        WHERE (t.created_by = :viewer OR :role = 'agent')
          AND (instr(lower(t.subject), lower(:q)) > 0
               OR instr(lower(t.description), lower(:q)) > 0)
        ORDER BY t.ticket_id DESC
        """,
        {"viewer": g.user["user_id"], "role": g.user["role"], "q": query},
    ).fetchall()

    return render_template("tickets.html", tickets=rows, query=query)


@tickets.route("/tickets/<int:ticket_id>", methods=["GET", "POST"])
def detail(ticket_id):
    db = get_db()

    ticket = db.execute(
        """
        SELECT ticket_id, subject, description, status
        FROM tickets
        WHERE ticket_id = ? AND (created_by = ? OR ? = 'agent')
        """,
        (ticket_id, g.user["user_id"], g.user["role"]),
    ).fetchone()

    if ticket is None:
        abort(404)

    error = None

    if request.method == "POST":
        body = request.form.get("body", "").strip()

        if not body or len(body) > 2000:
            error = "Enter a comment between 1 and 2,000 characters."
        else:
            db.execute(
                "INSERT INTO comments (ticket_id, author_id, body) VALUES (?, ?, ?)",
                (ticket_id, g.user["user_id"], body),
            )
            db.commit()
            return redirect(url_for("tickets.detail", ticket_id=ticket_id))

    comments = db.execute(
        """
        SELECT c.body, c.created_at, u.name, u.role
        FROM comments AS c
        JOIN users AS u ON u.user_id = c.author_id
        WHERE c.ticket_id = ?
        ORDER BY c.comment_id
        """,
        (ticket_id,),
    ).fetchall()

    return render_template(
        "ticket.html",
        ticket=ticket,
        comments=comments,
        statuses=STATUSES,
        error=error,
    ), (400 if error else 200)


@tickets.post("/tickets/<int:ticket_id>/status")
def update_status(ticket_id):
    if g.user["role"] != "agent":
        abort(403)

    status = request.form.get("status", "")
    if status not in STATUSES:
        abort(400, description="Choose a valid ticket status.")

    with get_db() as db:
        updated = db.execute(
            "UPDATE tickets SET status = ? WHERE ticket_id = ?",
            (status, ticket_id),
        )
        if updated.rowcount == 0:
            abort(404)

    flash("Ticket status updated.")
    return redirect(url_for("tickets.detail", ticket_id=ticket_id))