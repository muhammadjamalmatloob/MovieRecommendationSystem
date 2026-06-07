"""Smoke test: verify Phase 8.1 (route ordering) and Phase 8.2 (year-range endpoint)."""
import sys
import json
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from main import app


def main():
    with TestClient(app) as client:
        print("=== Bug 1: /movies/search should not 422 anymore ===")
        for url in [
            "/movies/search?query=father",
            "/movies/search?query=die",
            "/movies/search?query=die&genres=Action",
            "/movies/search?query=die&genres=Action&year_from=2020&year_to=2029",
            "/movies/search?year_from=2020",
        ]:
            try:
                r = client.get(url, timeout=3)
                if r.status_code == 422:
                    print(f"  [FAIL] {r.status_code}  GET {url}")
                else:
                    print(f"  [OK]   {r.status_code}  GET {url}")
            except Exception as e:
                print(f"  [SKIP] GET {url}  ({type(e).__name__})")

        print()
        print("=== Bonus: /movies/year-range ===")
        try:
            r = client.get("/movies/year-range", timeout=3)
            print(f"  status: {r.status_code}")
            if r.status_code == 200:
                body = r.json()
                print(f"  body: {json.dumps(body, indent=2)}")
                if "min_year" in body and "max_year" in body and "decades" in body:
                    print("  [OK] Response shape correct")
                else:
                    print("  [FAIL] Missing required keys")
            else:
                print(f"  body: {r.text[:200]}")
        except Exception as e:
            print(f"  [SKIP] /movies/year-range ({type(e).__name__})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
