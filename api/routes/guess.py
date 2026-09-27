from datetime import datetime, timezone
import uuid
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from api.data_loader import (
    resolve_anime_name,
    get_all_characters,
    get_characters_by_anime,
    get_character_by_id,
)
from api.store import (
    get_or_create_daily_target,
    record_guess,
    get_session_guesses,
)
from api.limiter import check_rate_limit
from api.routes.puzzle import DEFAULT_GUESS_LIMIT
from engine.closest_match import closest_match
from engine.compare import compare_guess

router = APIRouter()

class GuessRequest(BaseModel):
    anime: str = Field(..., description="Anime name or category")
    guess_string: str = Field(..., description="The character name guessed by player")
    session_id: Optional[str] = Field(None, description="Client session identifier")

@router.post("/guess")
def submit_guess(payload: GuessRequest, request: Request) -> Dict[str, Any]:
    session_id = payload.session_id.strip() if payload.session_id else str(uuid.uuid4())
    check_rate_limit(request, session_id)

    canonical_anime = resolve_anime_name(payload.anime)
    if not canonical_anime:
        raise HTTPException(status_code=404, detail=f"Anime '{payload.anime}' not found.")

    anime_characters = get_characters_by_anime(canonical_anime)
    if not anime_characters:
        raise HTTPException(status_code=404, detail="No characters found for this anime.")

    # Match character via closest_match
    try:
        matched_char, distance, found = closest_match(payload.guess_string, anime_characters)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not found or matched_char is None:
        raise HTTPException(
            status_code=400,
            detail=f"Character '{payload.guess_string}' not found in {canonical_anime} roster (fuzzy match distance: {distance})."
        )

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    all_characters = get_all_characters()
    target_id = get_or_create_daily_target(canonical_anime, all_characters, today_str)
    target_char = get_character_by_id(target_id)
    if not target_char:
        raise HTTPException(status_code=500, detail="Target character could not be loaded.")

    # Check session history
    past_guesses = get_session_guesses(canonical_anime, today_str, session_id)
    if target_id in past_guesses:
        raise HTTPException(status_code=400, detail="Puzzle already solved for today!")

    if len(past_guesses) >= DEFAULT_GUESS_LIMIT:
        raise HTTPException(
            status_code=400,
            detail="Guess limit reached for today's puzzle."
        )

    if matched_char["id"] in past_guesses:
        raise HTTPException(
            status_code=400,
            detail=f"'{matched_char['name']}' has already been guessed in this session."
        )

    # Record guess
    record_guess(canonical_anime, today_str, session_id, matched_char["id"])

    # Perform comparison
    comparison = compare_guess(matched_char, target_char)

    guesses_used = len(past_guesses) + 1
    guesses_remaining = max(0, DEFAULT_GUESS_LIMIT - guesses_used)
    won = (matched_char["id"] == target_id)
    lost = (not won and guesses_remaining == 0)
    game_over = won or lost

    # Only reveal target if game is over
    revealed_target = target_char if game_over else None

    return {
        "anime": canonical_anime,
        "date": today_str,
        "session_id": session_id,
        "guess_string": payload.guess_string,
        "distance": distance,
        "result": comparison,
        "matched_character": {
            "id": matched_char["id"],
            "name": matched_char["name"],
            "anime_source": matched_char.get("anime_source"),
        },
        "guesses_used": guesses_used,
        "guesses_remaining": guesses_remaining,
        "won": won,
        "lost": lost,
        "game_over": game_over,
        "target": revealed_target,
    }
