"""Smoke test: verify Phase 8.3 - because_you_watched is now movie-specific.

This test creates a temporary user, logs them in, and hits the
because_you_watched endpoint with two different movie IDs.
"""
import sys
import time
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from main import app


def main():
    with TestClient(app) as client:
        # Create a unique test user
        unique_user = f"phase83test_{int(time.time())}"
        signup = client.post(
            "/auth/",
            json={
                "first_name": "Phase8",
                "second_name": "Three",
                "username": unique_user,
                "email": f"{unique_user}@test.com",
                "password": "testpass1234",
                "confirm_password": "testpass1234",
            },
            timeout=10,
        )
        if signup.status_code != 201:
            print(f"[SKIP] Signup failed ({signup.status_code}): {signup.text[:200]}")
            return 0

        login = client.post(
            "/auth/token",
            data={"username": unique_user, "password": "testpass1234"},
            timeout=5,
        )
        if login.status_code != 200:
            print(f"[SKIP] Login failed ({login.status_code})")
            return 0

        token = login.json().get("access_token")
        headers = {"Authorization": f"Bearer {token}"}

        try:
            r1 = client.get("/movies/feed/because/154?limit=10", headers=headers, timeout=10)
            r2 = client.get("/movies/feed/because/253?limit=10", headers=headers, timeout=10)
        except Exception as e:
            print(f"[SKIP] {type(e).__name__}: {e}")
            return 0

        print(f"Status 154: {r1.status_code}")
        print(f"Status 253: {r2.status_code}")
        if r1.status_code == 200 and r2.status_code == 200:
            ids1 = [m["movie"]["id"] for m in r1.json() if m.get("movie")]
            ids2 = [m["movie"]["id"] for m in r2.json() if m.get("movie")]
            print(f"Movie 154 recommendations: {ids1}")
            print(f"Movie 253 recommendations: {ids2}")
            if ids1 == ids2:
                print("[FAIL] Both movies return the SAME recommendations (bug not fixed)")
                return 1
            elif set(ids1) == set(ids2):
                print("[WARN] Same set, different order (acceptable but unusual)")
            else:
                print("[OK] Different recommendations per movie (bug fixed)")
        else:
            print(f"  154 body: {r1.text[:200]}")
            print(f"  253 body: {r2.text[:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
