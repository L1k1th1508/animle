from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List

from api.data_loader import (
    resolve_anime_name,
    get_characters_by_anime,
    get_available_animes,
)

router = APIRouter()

DEFAULT_GUESS_LIMIT = 6
HINT_UNLOCK_THRESHOLD = 3

@router.get("/puzzles")
def get_puzzles() -> List[Dict[str, Any]]:
    """List all available anime puzzle categories with metadata."""
    animes = get_available_animes()
    result = []
    for anime in animes:
        chars = get_characters_by_anime(anime)
        result.append({
            "anime": anime,
            "character_count": len(chars),
            "guess_limit": DEFAULT_GUESS_LIMIT,
            "beta": len(chars) < 10,
        })
    return result

@router.get("/puzzle/{anime}")
def get_puzzle(anime: str) -> Dict[str, Any]:
    """
    Get puzzle metadata for a given anime.
    Never exposes the target answer.
    """
    canonical_anime = resolve_anime_name(anime)
    if not canonical_anime:
        raise HTTPException(status_code=404, detail=f"Anime '{anime}' not found.")

    characters = get_characters_by_anime(canonical_anime)
    # Autocomplete candidates (name + aliases only, no target answer revealed)
    candidates = []
    for c in characters:
        candidates.append({
            "name": c["name"],
            "guess_names": c.get("guess_names", []),
        })

    return {
        "anime": canonical_anime,
        "character_count": len(characters),
        "guess_limit": DEFAULT_GUESS_LIMIT,
        "hint_unlock_threshold": HINT_UNLOCK_THRESHOLD,
        "beta": len(characters) < 10,
        "candidates": candidates,
    }
