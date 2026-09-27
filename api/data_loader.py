import json
from pathlib import Path
from typing import List, Dict, Any, Optional

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_CHARACTERS: Optional[List[Dict[str, Any]]] = None
_RELATIONSHIPS: Optional[List[Dict[str, Any]]] = None
_CHAR_MAP: Optional[Dict[str, Dict[str, Any]]] = None
_ANIME_MAP: Optional[Dict[str, str]] = None

def load_data() -> None:
    global _CHARACTERS, _RELATIONSHIPS, _CHAR_MAP, _ANIME_MAP
    if _CHARACTERS is None:
        chars_path = DATA_DIR / "characters.json"
        with open(chars_path, "r", encoding="utf-8") as f:
            _CHARACTERS = json.load(f)
        _CHAR_MAP = {c["id"]: c for c in _CHARACTERS}

        # Build case-insensitive anime name map
        _ANIME_MAP = {}
        for c in _CHARACTERS:
            anime_source = c.get("anime_source")
            if anime_source:
                _ANIME_MAP[anime_source.casefold()] = anime_source
                # Also support kebab-case and slug versions
                slug = anime_source.casefold().replace(" ", "-")
                _ANIME_MAP[slug] = anime_source

    if _RELATIONSHIPS is None:
        rel_path = DATA_DIR / "relationship.json"
        with open(rel_path, "r", encoding="utf-8") as f:
            _RELATIONSHIPS = json.load(f)

def get_all_characters() -> List[Dict[str, Any]]:
    if _CHARACTERS is None:
        load_data()
    return _CHARACTERS or []

def get_character_by_id(char_id: str) -> Optional[Dict[str, Any]]:
    if _CHAR_MAP is None:
        load_data()
    return (_CHAR_MAP or {}).get(char_id)

def get_relationships() -> List[Dict[str, Any]]:
    if _RELATIONSHIPS is None:
        load_data()
    return _RELATIONSHIPS or []

def resolve_anime_name(input_name: str) -> Optional[str]:
    """Resolves arbitrary casing / slug / format into the canonical anime source name."""
    if _ANIME_MAP is None:
        load_data()
    cleaned = input_name.strip().casefold()
    if cleaned in _ANIME_MAP:
        return _ANIME_MAP[cleaned]
    # Check if cleaned is substring of any known anime
    for k, canonical in _ANIME_MAP.items():
        if cleaned == k.replace("-", " ") or cleaned == k:
            return canonical
    return None

def get_characters_by_anime(anime_name: str) -> List[Dict[str, Any]]:
    canonical = resolve_anime_name(anime_name)
    if not canonical:
        return []
    chars = get_all_characters()
    return [c for c in chars if c.get("anime_source") == canonical]

def get_available_animes() -> List[str]:
    chars = get_all_characters()
    seen = []
    for c in chars:
        src = c.get("anime_source")
        if src and src not in seen:
            seen.append(src)
    return seen
