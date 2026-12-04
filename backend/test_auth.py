
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_db
from contextlib import closing
from uuid import uuid4

client = TestClient(app)

email = f"test-{uuid4().hex[:10]}@example.com"
password = "FoodInsightTest@123"

user_id = None

try:
    # Test 1: Signup
    response = client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": email,
        "password": password
    })

    print("Signup:", response.status_code)
    assert response.status_code == 201, response.text

    user_id = response.json()["user"]["user_id"]

    # Test 2: Duplicate signup
    response = client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": email,
        "password": password
    })

    print("Duplicate signup:", response.status_code)
    assert response.status_code == 409

    # Test 3: Login
    response = client.post("/api/auth/login", json={
        "email": email,
        "password": password
    })

    print("Login:", response.status_code)
    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Test 4: Incorrect password
    response = client.post("/api/auth/login", json={
        "email": email,
        "password": "WrongPassword123"
    })

    print("Incorrect password:", response.status_code)
    assert response.status_code == 401

    # Test 5: Protected profile
    response = client.get(
        "/api/auth/me",
        headers=headers
    )

    print("Authenticated profile:", response.status_code)
    assert response.status_code == 200
    assert response.json()["email"] == email

    # Test 6: Unauthorized access
    response = client.get("/api/auth/me")

    print("Unauthorized access:", response.status_code)
    assert response.status_code == 401

    # Test 7: Save preferences
    response = client.put(
        "/api/auth/preferences",
        headers=headers,
        json={
            "dietary_preference": "Vegetarian",
            "exclude_allergens": ["Peanut", "Milk"],
            "max_calories": 500,
            "min_protein": 20
        }
    )

    print("Save preferences:", response.status_code)
    assert response.status_code == 200, response.text

    # Test 8: Verify saved preferences
    response = client.get(
        "/api/auth/me",
        headers=headers
    )

    profile = response.json()

    assert response.status_code == 200
    assert profile["dietary_preference"] == "Vegetarian"
    assert set(profile["exclude_allergens"]) == {"Peanut", "Milk"}
    assert profile["max_calories"] == 500
    assert profile["min_protein"] == 20

    print("Preference persistence: PASSED")

    # Test 9: Password hashing
    with closing(get_db()) as conn:
        stored = conn.execute(
            "SELECT password_hash FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()["password_hash"]

        assert stored != password
        assert stored.startswith("$argon2id$")

    print("Password hashing: PASSED")

    print("\nALL 9 AUTHENTICATION TESTS PASSED")

finally:
    # Remove only the temporary test account
    with closing(get_db()) as conn:
        with conn:
            conn.execute("""
                DELETE FROM user_allergies
                WHERE user_id IN (
                    SELECT user_id FROM users WHERE email = ?
                )
            """, (email,))

            conn.execute(
                "DELETE FROM users WHERE email = ?",
                (email,)
            )

    print("Temporary test account cleaned up.")
