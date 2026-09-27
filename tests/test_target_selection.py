import json
from pathlib import Path
import pytest
from engine.target_selection import (
    pick_daily_target,
    get_exclusion_count,
    get_eligible_candidates,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

@pytest.fixture
def all_characters():
    with open(DATA_DIR / "characters.json", "r", encoding="utf-8") as f:
        return json.load(f)

def test_deterministic_per_date(all_characters):
    date_str = "2026-09-27"
    choice1 = pick_daily_target("One Piece", all_characters, history_store={}, target_date=date_str)
    choice2 = pick_daily_target("One Piece", all_characters, history_store={}, target_date=date_str)
    assert choice1["id"] == choice2["id"]
    assert choice1["name"] == choice2["name"]

def test_different_dates_produce_valid_targets(all_characters):
    target_a = pick_daily_target("One Piece", all_characters, history_store={}, target_date="2026-01-01")
    target_b = pick_daily_target("One Piece", all_characters, history_store={}, target_date="2026-01-02")
    assert target_a["anime_source"] == "One Piece"
    assert target_b["anime_source"] == "One Piece"

def test_exclusion_count():
    dummy = [{"id": f"c_{i}", "anime_source": "AnimeA"} for i in range(10)]
    count = get_exclusion_count("AnimeA", dummy)
    assert count == 4  # 10 * 0.4 = 4

def test_history_exclusion(all_characters):
    history = {"One Piece": ["op_luffy", "op_zoro"]}
    eligible = get_eligible_candidates("One Piece", all_characters, history)
    eligible_ids = {c["id"] for c in eligible}
    assert "op_luffy" not in eligible_ids
    assert "op_zoro" not in eligible_ids

def test_invalid_anime_source(all_characters):
    with pytest.raises(ValueError, match="No candidates found"):
        pick_daily_target("NonExistentAnime", all_characters)
