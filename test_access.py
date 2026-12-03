"""Access-control and CSRF tests. These need no database connection."""
from app import app


def test_protected_pages_redirect_to_login():
    client = app.test_client()
    for url in ("/dashboard", "/tickets", "/draws/1/book", "/admin", "/admin/users", "/admin/tickets"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"], url


def test_normal_user_cannot_open_admin_pages():
    client = app.test_client()
    with client.session_transaction() as sess:
        sess.update(user_id=2, role="user", name="Alice")
    for url in ("/admin", "/admin/users", "/admin/tickets", "/admin/draws/1/result"):
        assert client.get(url).status_code == 403, url


def test_post_without_csrf_token_is_rejected():
    client = app.test_client()
    assert app.config["CSRF_ENABLED"] is True
    assert client.post("/login", data={"email": "a@b.co", "password": "x"}).status_code == 400
    assert client.post("/logout").status_code == 400
