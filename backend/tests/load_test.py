"""
Controlled Load Test for CINEFLIX (simulates hundreds of concurrent users).
Usage:
    python tests/load_test.py --users 250 --base-url http://127.0.0.1:8000
"""
import argparse
import statistics
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests


def run_user_journey(user_idx: int, base_url: str, show_id: int, seat_ids: list):
    session = requests.Session()
    session.trust_env = False
    t0 = time.perf_counter()
    results = {"browse_ms": 0.0, "seats_ms": 0.0, "hold_status": None, "throttled": 0, "error": None}
    try:
        b_start = time.perf_counter()
        r1 = session.get(f"{base_url}/api/movies/", timeout=10)
        results["browse_ms"] = (time.perf_counter() - b_start) * 1000
        if r1.status_code == 429:
            results["throttled"] += 1
            return results
        r1.raise_for_status()

        s_start = time.perf_counter()
        r2 = session.get(f"{base_url}/api/shows/{show_id}/seats/", timeout=10)
        results["seats_ms"] = (time.perf_counter() - s_start) * 1000
        if r2.status_code == 429:
            results["throttled"] += 1
            return results
        r2.raise_for_status()

        # Attempt registration + contested seat lock
        if seat_ids:
            email = f"loadtest_{user_idx}_{uuid.uuid4().hex[:6]}@cineflix.local"
            reg = session.post(
                f"{base_url}/api/auth/register/",
                json={"email": email, "full_name": f"Load User {user_idx}", "password": "LoadUser@123"},
                timeout=10,
            )
            if reg.status_code == 429:
                results["throttled"] += 1
            elif reg.status_code == 201:
                token = reg.json()["access"]
                target = seat_ids[user_idx % len(seat_ids)]
                hold = session.post(
                    f"{base_url}/api/seating/holds/",
                    json={"show_id": show_id, "show_seat_ids": [target]},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10,
                )
                results["hold_status"] = hold.status_code
    except Exception as exc:
        results["error"] = str(exc)
    results["total_ms"] = (time.perf_counter() - t0) * 1000
    return results


def main():
    parser = argparse.ArgumentParser(description="CINEFLIX Controlled Load Simulator")
    parser.add_argument("--users", type=int, default=200)
    parser.add_argument("--workers", type=int, default=40)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    client = requests.Session()
    client.trust_env = False
    shows_resp = client.get(f"{args.base_url}/api/shows/", timeout=10).json()
    if not shows_resp:
        print("No scheduled shows found. Seed the database first.")
        return
    show_id = shows_resp[0]["id"]
    seats_resp = client.get(f"{args.base_url}/api/shows/{show_id}/seats/", timeout=10).json()
    avail_ids = [s["id"] for s in seats_resp["seats"] if s["status"] == "AVAILABLE"][:10]

    print(f"Starting controlled load test: {args.users} simulated users ({args.workers} concurrent workers)...")
    t_start = time.perf_counter()
    outcomes = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [
            pool.submit(run_user_journey, i, args.base_url, show_id, avail_ids)
            for i in range(args.users)
        ]
        for f in as_completed(futs):
            outcomes.append(f.result())

    elapsed = time.perf_counter() - t_start
    errors = [o for o in outcomes if o["error"]]
    throttled = sum(o["throttled"] for o in outcomes)
    browse_lat = [o["browse_ms"] for o in outcomes if not o["error"] and o["browse_ms"] > 0]
    hold_201 = sum(1 for o in outcomes if o["hold_status"] == 201)
    hold_409 = sum(1 for o in outcomes if o["hold_status"] == 409)

    print(f"Completed {args.users} journeys in {elapsed:.2f}s ({args.users / elapsed:.1f} req/s)")
    print(f"Errors: {len(errors)} | Rate-limited (429): {throttled}")
    if browse_lat:
        print(f"Browse p50: {statistics.median(browse_lat):.1f}ms | max: {max(browse_lat):.1f}ms")
    print(f"Contested Seat Holds -> 201 Created: {hold_201} | 409 Conflict (prevented double-hold): {hold_409}")


if __name__ == "__main__":
    main()
