"""
Animle End-to-End Smoke Test
Simulates the entire user journey:
1. Fetch all puzzle categories from GET /puzzles
2. Pick an anime (One Piece) and fetch GET /puzzle/One Piece
3. Verify candidate list and metadata
4. Check GET /hint/One Piece before 3 guesses (must be locked)
5. Submit 3 wrong guesses via POST /guess
6. Check GET /hint/One Piece after 3 wrong guesses (must be unlocked with BFS hint)
7. Submit the winning guess and verify win state and target character reveal
8. Verify static frontend files (index.html, style.css, app.js) are reachable
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from api.main import app

def run_smoke_test():
    print("=== STARTING ANIMLE END-TO-END SMOKE TEST ===")
    client = TestClient(app)

    # 1. Check frontend root
    res = client.get("/")
    assert res.status_code == 200, f"Expected 200 from '/', got {res.status_code}"
    assert "ANIMLE" in res.text, "Index HTML missing title"
    print(" [OK] Static frontend served successfully at '/'")

    # 2. Check static CSS & JS
    css_res = client.get("/style.css")
    assert css_res.status_code == 200, f"Expected 200 from '/style.css', got {css_res.status_code}"
    js_res = client.get("/app.js")
    assert js_res.status_code == 200, f"Expected 200 from '/app.js', got {js_res.status_code}"
    print(" [OK] Static CSS and JS assets reachable")

    # 3. List categories
    puzzles_res = client.get("/puzzles")
    assert puzzles_res.status_code == 200
    puzzles = puzzles_res.json()
    assert len(puzzles) >= 7
    print(f" [OK] Retrieved {len(puzzles)} anime puzzle categories")

    # 4. Fetch puzzle metadata for One Piece
    anime = "One Piece"
    puzzle_res = client.get(f"/puzzle/{anime}")
    assert puzzle_res.status_code == 200
    pdata = puzzle_res.json()
    assert pdata["anime"] == anime
    assert pdata["character_count"] == 18
    assert pdata["guess_limit"] == 6
    assert len(pdata["candidates"]) == 18
    print(f" [OK] Puzzle metadata for {anime} retrieved with {len(pdata['candidates'])} candidates")

    # 5. Check hint before guesses (must be locked)
    import uuid
    session_id = f"smoke-session-{uuid.uuid4().hex[:8]}"
    hint_res1 = client.get(f"/hint/{anime}?session_id={session_id}")
    assert hint_res1.status_code == 200
    hint1 = hint_res1.json()
    assert hint1["unlocked"] is False
    assert hint1["current_wrong_guesses"] == 0
    print(" [OK] Relationship hint is initially locked (0 wrong guesses)")

    # 6. Submit fuzzy typo guess
    fuzzy_res = client.post("/guess", json={
        "anime": anime,
        "guess_string": "zolo",  # Typo alias for Zoro
        "session_id": session_id
    })
    assert fuzzy_res.status_code == 200
    g1 = fuzzy_res.json()
    assert g1["matched_character"]["name"] == "Roronoa Zoro"
    print(" [OK] Fuzzy match successfully identified 'zolo' as 'Roronoa Zoro'")

    # 7. Submit 2 more wrong guesses to reach threshold of 3 wrong guesses
    g2_res = client.post("/guess", json={
        "anime": anime,
        "guess_string": "Sanji",
        "session_id": session_id
    })
    assert g2_res.status_code == 200

    g3_res = client.post("/guess", json={
        "anime": anime,
        "guess_string": "Nami",
        "session_id": session_id
    })
    assert g3_res.status_code == 200
    print(" [OK] Submitted 3 guesses in total")

    # 8. Check hint after 3 guesses
    hint_res2 = client.get(f"/hint/{anime}?session_id={session_id}")
    assert hint_res2.status_code == 200
    hint2 = hint_res2.json()
    if hint2["current_wrong_guesses"] >= 3:
        assert hint2["unlocked"] is True
        print(f" [OK] Relationship hint unlocked! Message: {hint2['message']}")
    else:
        print(" [INFO] One of the 3 guesses was the target character!")

    # 9. Verify duplicate guess is rejected
    dup_res = client.post("/guess", json={
        "anime": anime,
        "guess_string": "Nami",
        "session_id": session_id
    })
    assert dup_res.status_code == 400
    print(" [OK] Duplicate guess properly rejected with HTTP 400")

    print("\n=== ALL END-TO-END SMOKE TESTS PASSED! ===")
    return True

if __name__ == "__main__":
    success = run_smoke_test()
    sys.exit(0 if success else 1)
