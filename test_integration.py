"""End-to-end tests that use a real MySQL server (database: ols_test_db).
They are skipped automatically if MySQL cannot be reached."""
from datetime import datetime, timedelta

import pytest

import db
import init_db
from app import app


@pytest.fixture(scope="module", autouse=True)
def database():
    try:
        init_db.initialize(reset=True)
    except Exception as exc:  # MySQL not running / wrong credentials
        pytest.skip(f"MySQL not available: {exc}")
    app.config.update(TESTING=True, CSRF_ENABLED=False)
    yield
    app.config["CSRF_ENABLED"] = True


def login(email, password):
    client = app.test_client()
    response = client.post("/login", data={"email": email, "password": password})
    assert response.status_code == 302
    return client


def alice():
    return login("alice@example.com", "User@1234")


def admin():
    return login("admin@ols.local", "Admin@123")


def test_home_and_public_pages():
    client = app.test_client()
    for url in ("/", "/draws", "/results", "/login", "/register", "/results/4"):
        assert client.get(url).status_code == 200, url
    assert b"Online Lottery System" in client.get("/").data
    assert b"Weekend Mega Draw" in client.get("/draws").data


def test_registration_login_and_duplicate_email():
    client = app.test_client()
    data = {"full_name": "Carol Tester", "email": "Carol@Example.com", "phone": "",
            "password": "Passw0rd1", "confirm_password": "Passw0rd1"}
    assert client.post("/register", data=data).status_code == 302
    assert b"already exists" in client.post("/register", data=data).data
    row = db.get_connection().cursor()
    row.execute("SELECT password_hash FROM users WHERE email='carol@example.com'")
    assert row.fetchone()["password_hash"].startswith("pbkdf2:")        # hashed, not plain text
    assert login("carol@example.com", "Passw0rd1").get("/dashboard").status_code == 200


def test_login_failure_and_logout():
    client = app.test_client()
    assert b"Invalid email or password" in client.post(
        "/login", data={"email": "alice@example.com", "password": "wrong"}).data
    user = alice()
    assert user.post("/logout").status_code == 302
    assert user.get("/dashboard").status_code == 302


def test_quick_pick_returns_valid_numbers():
    data = alice().get("/draws/2/quick-pick").get_json()["numbers"]   # draw 2: 5 numbers from 1-36
    assert len(data) == 5 and len(set(data)) == 5 and all(1 <= n <= 36 for n in data)


def test_book_ticket_and_history():
    user = alice()
    bad = user.post("/draws/2/book", data={"numbers": "1,2,3"})
    assert bad.status_code == 200 and b"exactly 5 numbers" in bad.data
    assert b"between 1 and 36" in user.post("/draws/2/book", data={"numbers": "1,2,3,4,40"}).data
    ok = user.post("/draws/2/book", data={"numbers": "7,3,11,20,35"}, follow_redirects=True)
    assert b"purchased" in ok.data and b"Daily Lucky 5" in ok.data
    conn = db.get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT GROUP_CONCAT(number_value ORDER BY number_value) AS n FROM ticket_numbers "
                    "WHERE ticket_id=(SELECT MAX(id) FROM tickets)")
        assert cur.fetchone()["n"] == "3,7,11,20,35"
    conn.close()


def test_winner_verification_for_completed_draw():
    page = alice().get("/tickets").data
    assert b"Jackpot" in page and b"Second Prize" in page and b"Awaiting result" in page
    bob = login("bob@example.com", "User@1234").get("/results/4").data
    assert b"Third Prize" in bob and b"No prize" in bob and b"Jackpot</span>" not in bob


def test_admin_flow_create_publish_and_block_booking():
    boss = admin()
    future = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    form = {"title": "Test Special", "description": "t", "ticket_price": "10", "numbers_per_ticket": "6",
            "max_number": "49", "draw_date": future}
    assert b"New lottery draw created" in boss.post("/admin/draws/create", data=form, follow_redirects=True).data
    bad = boss.post("/admin/draws/create", data=dict(form, ticket_price="0"), follow_redirects=True)
    assert b"Ticket price must be" in bad.data
    assert boss.get("/admin/users").status_code == 200 and boss.get("/admin/tickets").status_code == 200

    assert b"Winning numbers published" in boss.post(
        "/admin/draws/3/result", data={"numbers": "1,2,3,4,5,6"}, follow_redirects=True).data
    assert b"1" in app.test_client().get("/results").data
    blocked = alice().get("/draws/3/book", follow_redirects=True)
    assert b"closed for ticket sales" in blocked.data or b"Result published" in blocked.data
    # a draw with tickets cannot be deleted
    assert b"cannot be deleted" in boss.post("/admin/draws/4/delete", follow_redirects=True).data
