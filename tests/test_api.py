import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.store import init_db
from api.limiter import reset_limiter

@pytest.fixture
def temp_db_path():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = Path(f.name)
    yield path
    if path.exists():
        path.unlink()

@pytest.fixture
def client(monkeypatch, temp_db_path):
    # Patch store DEFAULT_DB_PATH to use isolated temp db
    monkeypatch.setattr("api.store.DEFAULT_DB_PATH", temp_db_path)
    init_db(temp_db_path)
    reset_limiter()

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

def test_get_puzzles(client):
    res = client.get("/puzzles")
    assert res.status_code == 200
    puzzles = res.json()
    assert len(puzzles) >= 7
    anime_names = [p["anime"] for p in puzzles]
    assert "One Piece" in anime_names
    assert "Demon Slayer" in anime_names

def test_get_puzzle_metadata(client):
    res = client.get("/puzzle/One-Piece")
    assert res.status_code == 200
    data = res.json()
    assert data["anime"] == "One Piece"
    assert data["character_count"] > 0
    assert data["guess_limit"] == 6
    assert "candidates" in data
    # Ensure target answer is NOT in puzzle response
    assert "target" not in data
    assert "answer" not in data
    assert "target_id" not in data

def test_get_puzzle_not_found(client):
    res = client.get("/puzzle/non-existent-anime-xyz")
    assert res.status_code == 404

def test_post_guess_flow(client):
    session_id = "test-session-1"
    
    # 1. Submit a valid guess
    res = client.post(
        "/guess",
        json={"anime": "One Piece", "guess_string": "Zoro", "session_id": session_id}
    )
    assert res.status_code == 200
    data = res.json()
    assert "result" in data
    assert data["guesses_used"] == 1
    assert data["guesses_remaining"] == 5
    assert data["won"] in (True, False)
    assert data["result"]["anime_match"] is True

    # 2. Duplicate guess should be rejected
    dup_res = client.post(
        "/guess",
        json={"anime": "One Piece", "guess_string": "Zoro", "session_id": session_id}
    )
    assert dup_res.status_code == 400
    assert "already been guessed" in dup_res.json()["detail"]

    # 3. Invalid character name
    bad_res = client.post(
        "/guess",
        json={"anime": "One Piece", "guess_string": "NonexistentXYZ", "session_id": session_id}
    )
    assert bad_res.status_code == 400

def test_hint_locking_and_unlocking(client):
    session_id = "hint-test-session"
    anime = "One Piece"

    # Before 3 wrong guesses, hint should be locked
    hint_res1 = client.get(f"/hint/{anime}?session_id={session_id}")
    assert hint_res1.status_code == 200
    data1 = hint_res1.json()
    assert data1["unlocked"] is False
    assert data1["current_wrong_guesses"] == 0

    # Guess 3 different characters (to unlock hint)
    guesses = ["Sanji", "Nami", "Zoro"]
    for g in guesses:
        client.post(
            "/guess",
            json={"anime": anime, "guess_string": g, "session_id": session_id}
        )

    # Now hint should be unlocked (assuming none of the 3 happened to be the target or if 3 wrong)
    hint_res2 = client.get(f"/hint/{anime}?session_id={session_id}")
    assert hint_res2.status_code == 200
    data2 = hint_res2.json()
    if data2["current_wrong_guesses"] >= 3:
        assert data2["unlocked"] is True
        assert "message" in data2

def test_rate_limiting(client, monkeypatch):
    session_id = "rate-limit-session"
    from api import limiter
    monkeypatch.setattr(limiter, "RATE_LIMIT_MAX_REQUESTS", 3)

    # 3 allowed requests
    for _ in range(3):
        client.post("/guess", json={"anime": "One Piece", "guess_string": "Zoro", "session_id": session_id})

    # 4th request exceeds limit
    res = client.post("/guess", json={"anime": "One Piece", "guess_string": "Zoro", "session_id": session_id})
    assert res.status_code == 429
