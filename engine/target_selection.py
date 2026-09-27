from datetime import datetime, timezone, date
import hashlib
import random
from typing import List, Dict, Any, Optional, Union

repeat_rate = 0.4

def get_exclusion_count(anime_id: str, all_characters: List[Dict[str, Any]]) -> int:
    candidates = [c for c in all_characters if c.get("anime_source") == anime_id]
    total = len(candidates)
    exclusion_count = int(total * repeat_rate)
    exclusion_count = min(exclusion_count, max(0, total - 1))
    return exclusion_count

def load_recent_history(anime_id: str, history_store: Union[Dict[str, List[str]], Any]) -> List[str]:
    if history_store is None:
        return []
    if isinstance(history_store, dict):
        return list(history_store.get(anime_id, []))
    if isinstance(history_store, list):
        return list(history_store)
    return []

def get_eligible_candidates(anime_id: str, all_characters: List[Dict[str, Any]], history_store: Any = None) -> List[Dict[str, Any]]:
    candidates = [c for c in all_characters if c.get("anime_source") == anime_id]
    if len(candidates) == 0:
        raise ValueError(f"No candidates found for anime_id: {anime_id}")
    recent_history = load_recent_history(anime_id, history_store)
    exclusion_count = get_exclusion_count(anime_id, all_characters)
    trimmed_history = recent_history[-exclusion_count:] if exclusion_count > 0 else []
    eligible_candidates = [c for c in candidates if c["id"] not in trimmed_history]
    if len(eligible_candidates) == 0:
        raise ValueError(f"No eligible candidates found for anime_id: {anime_id} after applying exclusion criteria.")
    return eligible_candidates

def pick_daily_target(
    anime_id: str,
    all_characters: List[Dict[str, Any]],
    history_store: Any = None,
    target_date: Optional[Union[date, str]] = None
) -> Dict[str, Any]:
    """
    Deterministically pick a daily target character for a given anime_id on a UTC date.
    If target_date is not provided, defaults to current UTC date.
    """
    eligible_candidates = get_eligible_candidates(anime_id, all_characters, history_store)
    # Sort for deterministic order across platforms and loads
    sorted_candidates = sorted(eligible_candidates, key=lambda c: c["id"])

    if target_date is None:
        target_date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    elif isinstance(target_date, (datetime, date)):
        target_date_str = target_date.strftime("%Y-%m-%d")
    else:
        target_date_str = str(target_date)

    seed_str = f"{anime_id}:{target_date_str}"
    seed_int = int(hashlib.sha256(seed_str.encode("utf-8")).hexdigest(), 16)
    rng = random.Random(seed_int)

    chosen_character = rng.choice(sorted_candidates)

    if isinstance(history_store, dict):
        full_history = load_recent_history(anime_id, history_store)
        full_history.append(chosen_character["id"])
        history_store[anime_id] = full_history

    return chosen_character

if __name__ == "__main__":
    test_chars = [
        {"id": "c1", "anime_source": "Test", "name": "One"},
        {"id": "c2", "anime_source": "Test", "name": "Two"},
        {"id": "c3", "anime_source": "Test", "name": "Three"},
    ]
    pick1 = pick_daily_target("Test", test_chars, target_date="2026-09-27")
    pick2 = pick_daily_target("Test", test_chars, target_date="2026-09-27")
    assert pick1["id"] == pick2["id"], "Deterministic target selection failed"
    print("Picked deterministically:", pick1["id"])
