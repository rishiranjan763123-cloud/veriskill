def test_login_me_and_refresh(client, world):
    r = client.post("/api/v1/auth/login", json={"email": "officer@meridian.edu", "password": "Demo@12345"})
    assert r.status_code == 200, r.text
    tokens = r.json()
    assert tokens["role"] == "officer"
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200 and me.json()["user"]["email"] == "officer@meridian.edu"
    again = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert again.status_code == 200 and again.json()["role"] == "officer"


def test_wrong_password_is_rejected(client, world):
    r = client.post("/api/v1/auth/login", json={"email": "officer@meridian.edu", "password": "nope-nope"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"


def test_refresh_token_cannot_be_used_as_access_token(client, world):
    tokens = client.post("/api/v1/auth/login", json={"email": "rahul.kumar@meridian.edu", "password": "Demo@12345"}).json()
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"})
    assert r.status_code == 401


def test_forgot_password_does_not_reveal_accounts(client, world):
    a = client.post("/api/v1/auth/forgot-password", json={"email": "officer@meridian.edu"})
    b = client.post("/api/v1/auth/forgot-password", json={"email": "ghost@nowhere.com"})
    assert a.status_code == b.status_code == 202 and a.json() == b.json()


def test_password_reset_flow_activates_invited_user(client, world, db):
    from sqlalchemy import select

    from app.core.security import create_reset_token
    from app.models.user import User

    user = db.scalar(select(User).where(User.email == "c.student@coastal.edu"))
    user.status = "invited"
    db.commit()
    assert client.post("/api/v1/auth/login", json={"email": user.email, "password": "whatever1"}).status_code in (401, 403)
    r = client.post("/api/v1/auth/reset-password", json={"token": create_reset_token(user.id), "new_password": "BrandNew#123"})
    assert r.status_code == 204
    assert client.post("/api/v1/auth/login", json={"email": user.email, "password": "BrandNew#123"}).status_code == 200


def test_login_is_rate_limited(client, world):
    codes = [client.post("/api/v1/auth/login", json={"email": "x@y.com", "password": "wrongwrong"}).status_code for _ in range(12)]
    assert 429 in codes
