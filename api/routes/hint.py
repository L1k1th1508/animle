from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query

from api.data_loader import (
    resolve_anime_name,
    get_all_characters,
    get_character_by_id,
    get_relationships,
)
from api.store import (
    get_or_create_daily_target,
    get_session_guesses,
)
from api.routes.puzzle import HINT_UNLOCK_THRESHOLD
from engine.bfs import bfs_adjacency_list, bfs_tiered_hints

router = APIRouter()

@router.get("/hint/{anime}")
def get_hint(
    anime: str,
    session_id: str = Query(..., description="Client session identifier")
) -> Dict[str, Any]:
    canonical_anime = resolve_anime_name(anime)
    if not canonical_anime:
        raise HTTPException(status_code=404, detail=f"Anime '{anime}' not found.")

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    all_characters = get_all_characters()
    target_id = get_or_create_daily_target(canonical_anime, all_characters, today_str)
    target_char = get_character_by_id(target_id)
    if not target_char:
        raise HTTPException(status_code=500, detail="Target character could not be loaded.")

    session_guesses = get_session_guesses(canonical_anime, today_str, session_id.strip())
    # Count wrong guesses
    wrong_guesses = [gid for gid in session_guesses if gid != target_id]
    wrong_count = len(wrong_guesses)

    if wrong_count < HINT_UNLOCK_THRESHOLD:
        needed = HINT_UNLOCK_THRESHOLD - wrong_count
        return {
            "unlocked": False,
            "required_wrong_guesses": HINT_UNLOCK_THRESHOLD,
            "current_wrong_guesses": wrong_count,
            "needed_guesses": needed,
            "message": f"Hint unlocks after {HINT_UNLOCK_THRESHOLD} wrong guesses. Make {needed} more guess{'es' if needed > 1 else ''} to unlock.",
        }

    # Unlocked: calculate graph relationship hint using BFS
    relationships = get_relationships()
    adj = bfs_adjacency_list(relationships)

    if target_id not in adj or not adj[target_id]:
        # Fallback hint if target is not in the relationship graph
        return {
            "unlocked": True,
            "current_wrong_guesses": wrong_count,
            "required_wrong_guesses": HINT_UNLOCK_THRESHOLD,
            "hint_type": "attribute",
            "tier": 0,
            "message": f"Relationship hint unavailable: Target's introduced arc is '{target_char.get('arc_introduced', 'Unknown')}'.",
            "target_arc": target_char.get("arc_introduced"),
        }

    tiers = bfs_tiered_hints(target_id, adj, max_depth=2)
    tier_1 = tiers.get(1, [])
    tier_2 = tiers.get(2, [])

    hint_char_id = tier_1[0] if tier_1 else (tier_2[0] if tier_2 else None)
    if not hint_char_id:
        return {
            "unlocked": True,
            "current_wrong_guesses": wrong_count,
            "required_wrong_guesses": HINT_UNLOCK_THRESHOLD,
            "hint_type": "attribute",
            "tier": 0,
            "message": f"Target was introduced in: {target_char.get('arc_introduced', 'Unknown')}",
        }

    hint_char = get_character_by_id(hint_char_id)
    hint_name = hint_char["name"] if hint_char else hint_char_id

    # Find the specific relationship type
    rel_type = "connected to"
    for r in relationships:
        if (r["character_a"] == target_id and r["character_b"] == hint_char_id) or \
           (r["character_b"] == target_id and r["character_a"] == hint_char_id):
            rel_type = r.get("relationship_type", "connected to").replace("_", " ")
            break

    tier_level = 1 if hint_char_id in tier_1 else 2

    return {
        "unlocked": True,
        "current_wrong_guesses": wrong_count,
        "required_wrong_guesses": HINT_UNLOCK_THRESHOLD,
        "hint_type": "relationship",
        "tier": tier_level,
        "connected_character": {
            "id": hint_char_id,
            "name": hint_name,
            "relationship": rel_type,
        },
        "message": f"Relationship graph hint (Tier {tier_level}): The target is {rel_type} '{hint_name}'.",
    }
