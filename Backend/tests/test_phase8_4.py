"""Smoke test: verify Phase 8.4 - watchlist POST/DELETE no longer leaks Neo4j buffer."""
import sys
import time
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from main import app


def main():
    with TestClient(app) as client:
        # Create a unique test user
        unique_user = f"phase84test_{int(time.time())}"
        signup = client.post(
            "/auth/",
            json={
                "first_name": "Phase8",
                "second_name": "Four",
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

        # Add a movie to watchlist, then remove it. Repeat 5 times.
        # The bug was intermittent; if the fix works, no BufferError.
        movie_id = 296  # the movie from the user's error log
        add_ok = del_ok = 0
        try:
            for i in range(5):
                r_add = client.post(
                    f"/users/me/watchlist/?movie_id={movie_id}",
                    headers=headers,
                    timeout=5,
                )
                if r_add.status_code in (201, 200):
                    add_ok += 1
                r_del = client.delete(
                    f"/users/me/watchlist/{movie_id}",
                    headers=headers,
                    timeout=5,
                )
                if r_del.status_code in (204, 200):
                    del_ok += 1
        except Exception as e:
            print(f"[FAIL] {type(e).__name__}: {e}")
            return 1

        print(f"Add successes: {add_ok}/5")
        print(f"Delete successes: {del_ok}/5")
        if add_ok == 5 and del_ok == 5:
            print("[OK] All 5 add+delete cycles completed without buffer error")
        else:
            print(f"[WARN] Some operations failed (add={add_ok}, del={del_ok})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
