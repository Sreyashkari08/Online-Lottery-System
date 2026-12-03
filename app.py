"""Online Lottery System (OLS) - Flask application."""
import os
import secrets
from functools import wraps

import pymysql
from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import db
import utils
from config import Config

 

# A draw is bookable only while it is 'open' AND its draw date is still in the future.
DRAW_SELECT = ("SELECT d.*, (d.status = 'open' AND d.draw_date > NOW()) AS is_bookable "
               "FROM lottery_draws d")

TICKET_SQL = """
SELECT t.id, t.purchased_at, t.total_price, t.user_id, u.full_name, u.email,
       d.id AS draw_id, d.title, d.draw_date, d.numbers_per_ticket,
       GROUP_CONCAT(tn.number_value ORDER BY tn.number_value SEPARATOR ',') AS numbers,
       r.winning_numbers
FROM tickets t
JOIN users u ON u.id = t.user_id
JOIN lottery_draws d ON d.id = t.draw_id
JOIN ticket_numbers tn ON tn.ticket_id = t.id
LEFT JOIN lottery_results r ON r.draw_id = d.id
{where}
GROUP BY t.id, t.purchased_at, t.total_price, t.user_id, u.full_name, u.email,
         d.id, d.title, d.draw_date, d.numbers_per_ticket, r.winning_numbers
ORDER BY t.purchased_at DESC, t.id DESC
"""


# --------------------------------------------------------------------------
# Helpers: CSRF, template filters, access control
# --------------------------------------------------------------------------
def generate_csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]

app = Flask(__name__)
app.config.from_object(Config)
app.teardown_appcontext(db.close_db)

# CSRF token function
app.jinja_env.globals["csrf_token"] = generate_csrf_token


@app.template_filter("dt")
def format_datetime(value):
    return value.strftime("%d %b %Y, %H:%M") if value else "-"


@app.template_filter("money")
def format_money(value):
    return f"${float(value):,.2f}"


@app.before_request
def csrf_protect():
    if request.method == "POST" and app.config.get("CSRF_ENABLED", True):
        sent = request.form.get("_csrf", "")
        if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
            abort(400)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def safe_next(target):
    """Only allow redirects to paths inside this site."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


def get_draw_or_404(draw_id):
    draw = db.query_one(DRAW_SELECT + " WHERE d.id = %s", (draw_id,))
    if draw is None:
        abort(404)
    return draw


def fetch_tickets(where="", params=(), limit=None):
    """Load tickets with their numbers and compare them with published results."""
    sql = TICKET_SQL.format(where=("WHERE " + where) if where else "")
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = db.query_all(sql, params)
    for row in rows:
        row["nums"] = [int(n) for n in row["numbers"].split(",")]
        row["result_published"] = bool(row["winning_numbers"])
        if row["result_published"]:
            winning = [int(n) for n in row["winning_numbers"].split(",")]
            matches, tier = utils.evaluate_ticket(row["nums"], winning, row["numbers_per_ticket"])
            row.update(win_nums=winning, hits=sorted(set(row["nums"]) & set(winning)),
                       matches=matches, tier=tier, is_winner=(tier != "No Prize"))
        else:
            row.update(win_nums=[], hits=[], matches=0, tier="Pending", is_winner=False)
    return rows


# --------------------------------------------------------------------------
# Public pages
# --------------------------------------------------------------------------
@app.route("/")
def index():
    draws = db.query_all(DRAW_SELECT + " WHERE d.status = 'open' AND d.draw_date > NOW() "
                         "ORDER BY d.draw_date LIMIT 3")
    latest = db.query_one(
        "SELECT d.id AS draw_id, d.title, r.winning_numbers, r.published_at "
        "FROM lottery_results r JOIN lottery_draws d ON d.id = r.draw_id "
        "ORDER BY r.published_at DESC, r.id DESC LIMIT 1")
    if latest:
        latest["nums"] = [int(n) for n in latest["winning_numbers"].split(",")]
    return render_template("index.html", draws=draws, latest=latest)


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    form = {}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in ("full_name", "email", "phone")}
        form["email"] = form["email"].lower()
        errors = utils.validate_registration(
            form, request.form.get("password", ""), request.form.get("confirm_password", ""))
        if not errors and db.query_one("SELECT id FROM users WHERE email = %s", (form["email"],)):
            errors.append("An account with this email already exists.")
        if not errors:
            try:
                db.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role) "
                    "VALUES (%s, %s, %s, %s, 'user')",
                    (form["full_name"], form["email"], utils.clean_phone(form["phone"]) or None,
                     generate_password_hash(request.form["password"], method="pbkdf2:sha256")))
            except pymysql.err.IntegrityError:
                errors.append("An account with this email already exists.")
            else:
                flash("Registration successful! Please log in.", "success")
                return redirect(url_for("login"))
        for message in errors:
            flash(message, "danger")
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    next_url = safe_next(request.values.get("next"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.query_one("SELECT id, full_name, role, password_hash FROM users WHERE email = %s",
                            (email,))
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.permanent = True
            session.update(user_id=user["id"], role=user["role"], name=user["full_name"])
            flash(f"Welcome back, {user['full_name']}!", "success")
            if next_url:
                return redirect(next_url)
            return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html", next_url=next_url)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/draws")
def draws_list():
    draws = db.query_all(DRAW_SELECT + " ORDER BY is_bookable DESC, d.draw_date DESC")
    return render_template("draws.html", draws=draws)


@app.route("/results")
def results_list():
    results = db.query_all(
        "SELECT d.id AS draw_id, d.title, d.draw_date, r.winning_numbers, r.published_at "
        "FROM lottery_results r JOIN lottery_draws d ON d.id = r.draw_id "
        "ORDER BY r.published_at DESC, r.id DESC")
    for row in results:
        row["nums"] = [int(n) for n in row["winning_numbers"].split(",")]
    return render_template("results.html", results=results)


@app.route("/results/<int:draw_id>")
def result_detail(draw_id):
    draw = get_draw_or_404(draw_id)
    result = db.query_one("SELECT * FROM lottery_results WHERE draw_id = %s", (draw_id,))
    if result is None:
        flash("The result for this draw has not been published yet.", "info")
        return redirect(url_for("results_list"))
    result["nums"] = [int(n) for n in result["winning_numbers"].split(",")]
    tickets, show_owner = [], False
    if session.get("role") == "admin":
        tickets, show_owner = fetch_tickets("t.draw_id = %s", (draw_id,)), True
    elif "user_id" in session:
        tickets = fetch_tickets("t.draw_id = %s AND t.user_id = %s", (draw_id, session["user_id"]))
    return render_template("result_detail.html", draw=draw, result=result,
                           tickets=tickets, show_owner=show_owner)


# --------------------------------------------------------------------------
# User pages
# --------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    user = db.query_one("SELECT full_name, email, phone, role, created_at FROM users WHERE id = %s", (uid,))
    if user is None:  # account was removed
        session.clear()
        return redirect(url_for("login"))
    tickets = fetch_tickets("t.user_id = %s", (uid,))
    stats = {"tickets": len(tickets),
             "spent": sum(t["total_price"] for t in tickets),
             "wins": sum(1 for t in tickets if t["is_winner"])}
    draws = db.query_all(DRAW_SELECT + " WHERE d.status = 'open' AND d.draw_date > NOW() "
                         "ORDER BY d.draw_date LIMIT 6")
    return render_template("dashboard.html", user=user, stats=stats, tickets=tickets[:5], draws=draws)


@app.route("/draws/<int:draw_id>/book", methods=["GET", "POST"])
@login_required
def book_ticket(draw_id):
    draw = get_draw_or_404(draw_id)
    if not draw["is_bookable"]:
        flash("This draw is closed for ticket sales.", "warning")
        return redirect(url_for("draws_list"))
    selected = ""
    if request.method == "POST":
        selected = request.form.get("numbers", "")
        numbers, error = utils.validate_ticket_numbers(
            selected, draw["numbers_per_ticket"], draw["max_number"])
        if error:
            flash(error, "danger")
        else:
            with db.transaction() as cur:
                cur.execute("INSERT INTO tickets (user_id, draw_id, total_price) VALUES (%s, %s, %s)",
                            (session["user_id"], draw_id, draw["ticket_price"]))
                ticket_id = cur.lastrowid
                cur.executemany("INSERT INTO ticket_numbers (ticket_id, number_value) VALUES (%s, %s)",
                                [(ticket_id, n) for n in numbers])
            flash(f"Ticket #{ticket_id} purchased for {draw['title']}. Good luck!", "success")
            return redirect(url_for("tickets_history"))
    return render_template("book.html", draw=draw, selected=selected)


@app.route("/draws/<int:draw_id>/quick-pick")
@login_required
def quick_pick(draw_id):
    draw = get_draw_or_404(draw_id)
    return jsonify(numbers=utils.generate_random_numbers(draw["numbers_per_ticket"], draw["max_number"]))


@app.route("/tickets")
@login_required
def tickets_history():
    tickets = fetch_tickets("t.user_id = %s", (session["user_id"],))
    return render_template("tickets.html", tickets=tickets)


# --------------------------------------------------------------------------
# Administrator pages
# --------------------------------------------------------------------------
@app.route("/admin")
@admin_required
def admin_dashboard():
    stats = db.query_one(
        "SELECT (SELECT COUNT(*) FROM users) AS users, "
        "(SELECT COUNT(*) FROM lottery_draws) AS draws, "
        "(SELECT COUNT(*) FROM tickets) AS tickets, "
        "(SELECT COALESCE(SUM(total_price), 0) FROM tickets) AS revenue")
    draws = db.query_all(
        "SELECT d.*, (d.status = 'open' AND d.draw_date > NOW()) AS is_bookable, "
        "(SELECT COUNT(*) FROM tickets t WHERE t.draw_id = d.id) AS ticket_count "
        "FROM lottery_draws d ORDER BY d.draw_date DESC")
    return render_template("admin.html", stats=stats, draws=draws,
                           recent=fetch_tickets(limit=5), form=request.args)


@app.route("/admin/draws/create", methods=["POST"])
@admin_required
def admin_create_draw():
    data, errors = utils.validate_draw_form(request.form)
    if errors:
        for message in errors:
            flash(message, "danger")
        return redirect(url_for("admin_dashboard"))
    db.execute(
        "INSERT INTO lottery_draws (title, description, ticket_price, numbers_per_ticket, "
        "max_number, draw_date, status, created_by) VALUES (%s, %s, %s, %s, %s, %s, 'open', %s)",
        (data["title"], data["description"] or None, data["ticket_price"],
         data["numbers_per_ticket"], data["max_number"], data["draw_date"], session["user_id"]))
    flash("New lottery draw created.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/draws/<int:draw_id>/status", methods=["POST"])
@admin_required
def admin_set_status(draw_id):
    draw = get_draw_or_404(draw_id)
    new_status = request.form.get("status")
    if new_status not in ("open", "closed"):
        abort(400)
    if draw["status"] == "completed":
        flash("A completed draw cannot be changed.", "warning")
    else:
        db.execute("UPDATE lottery_draws SET status = %s WHERE id = %s", (new_status, draw_id))
        flash(f"Draw '{draw['title']}' is now {new_status}.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/draws/<int:draw_id>/delete", methods=["POST"])
@admin_required
def admin_delete_draw(draw_id):
    draw = get_draw_or_404(draw_id)
    try:
        db.execute("DELETE FROM lottery_draws WHERE id = %s", (draw_id,))
        flash(f"Draw '{draw['title']}' deleted.", "success")
    except pymysql.err.IntegrityError:
        flash("This draw already has tickets and cannot be deleted. Close it instead.", "danger")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/draws/<int:draw_id>/result", methods=["GET", "POST"])
@admin_required
def admin_result(draw_id):
    draw = get_draw_or_404(draw_id)
    if draw["status"] == "completed":
        flash("The result for this draw has already been published.", "info")
        return redirect(url_for("result_detail", draw_id=draw_id))
    selected = ""
    if request.method == "POST":
        selected = request.form.get("numbers", "")
        numbers, error = utils.validate_ticket_numbers(
            selected, draw["numbers_per_ticket"], draw["max_number"])
        if error:
            flash(error, "danger")
        else:
            try:
                with db.transaction() as cur:
                    cur.execute("INSERT INTO lottery_results (draw_id, winning_numbers, published_by) "
                                "VALUES (%s, %s, %s)",
                                (draw_id, ",".join(str(n) for n in numbers), session["user_id"]))
                    cur.execute("UPDATE lottery_draws SET status = 'completed' WHERE id = %s", (draw_id,))
            except pymysql.err.IntegrityError:
                flash("A result already exists for this draw.", "danger")
            else:
                flash("Winning numbers published.", "success")
                return redirect(url_for("result_detail", draw_id=draw_id))
    return render_template("admin_result.html", draw=draw, selected=selected)


@app.route("/admin/tickets")
@admin_required
def admin_tickets():
    draw_id = request.args.get("draw_id", type=int)
    tickets = fetch_tickets("t.draw_id = %s", (draw_id,)) if draw_id else fetch_tickets()
    draws = db.query_all("SELECT id, title FROM lottery_draws ORDER BY draw_date DESC")
    return render_template("admin_tickets.html", tickets=tickets, draws=draws, draw_id=draw_id)


@app.route("/admin/users")
@admin_required
def admin_users():
    users = db.query_all(
        "SELECT u.id, u.full_name, u.email, u.phone, u.role, u.created_at, COUNT(t.id) AS ticket_count "
        "FROM users u LEFT JOIN tickets t ON t.user_id = u.id "
        "GROUP BY u.id, u.full_name, u.email, u.phone, u.role, u.created_at ORDER BY u.id")
    return render_template("admin_users.html", users=users)


# --------------------------------------------------------------------------
# Error handling
# --------------------------------------------------------------------------
def show_error(code, message):
    return render_template("error.html", code=code, message=message), code


@app.errorhandler(pymysql.MySQLError)
def handle_database_error(exc):
    app.logger.error("Database error: %s", exc)
    return show_error(500, "A database error occurred. Please check that MySQL is running "
                           "and that the OLS database has been initialised, then try again.")


@app.errorhandler(400)
def handle_400(exc):
    return show_error(400, "The request was invalid or your session expired. Please go back and try again.")


@app.errorhandler(403)
def handle_403(exc):
    return show_error(403, "You do not have permission to view this page.")


@app.errorhandler(404)
def handle_404(exc):
    return show_error(404, "The page you are looking for does not exist.")


@app.errorhandler(500)
def handle_500(exc):
    return show_error(500, "Something went wrong on our side. Please try again later.")


if __name__ == "__main__":
    # debug=True is for local development only.
    if __name__ == "__main__":
        app.run(
            host="0.0.0.0",
            port=int(os.environ.get("PORT", 5000)),
            debug=False
        )
