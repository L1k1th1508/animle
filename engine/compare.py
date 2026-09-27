from typing import Dict, Any, List, Optional

def compare_guess(guess: Dict[str, Any], target: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compares a guessed character dictionary against the daily target character dictionary.
    Returns per-attribute comparison results:
    - exact_match: bool (whether guess ID matches target ID)
    - anime_match: bool (whether anime source matches)
    - role_match: bool (whether character role matches)
    - power_tier_delta: int (target_tier - guess_tier; positive means target is higher)
    - power_tier_direction: str ('higher', 'lower', or 'equal')
    - power_tier_match: bool (whether power tiers match)
    - ability_overlap: list of matching abilities
    - ability_status: str ('exact', 'partial', or 'none')
    - arc_proximity: Optional (omitted/None for v1 as arcs are not chronologically ranked)
    """
    exact_match = (guess.get("id") == target.get("id"))
    anime_match = (guess.get("anime_source") == target.get("anime_source"))

    guess_role = str(guess.get("role", "")).strip().casefold()
    target_role = str(target.get("role", "")).strip().casefold()
    role_match = bool(guess_role and guess_role == target_role)

    guess_tier = int(guess.get("power_tier", 0))
    target_tier = int(target.get("power_tier", 0))
    power_tier_delta = target_tier - guess_tier

    if power_tier_delta > 0:
        power_tier_direction = "higher"
    elif power_tier_delta < 0:
        power_tier_direction = "lower"
    else:
        power_tier_direction = "equal"

    power_tier_match = (power_tier_delta == 0)

    # Ability comparison
    guess_abilities: List[str] = guess.get("abilities", [])
    target_abilities: List[str] = target.get("abilities", [])

    target_norm_map = {
        a.strip().casefold(): a for a in target_abilities if isinstance(a, str)
    }

    overlap = []
    for a in guess_abilities:
        if isinstance(a, str):
            norm = a.strip().casefold()
            if norm in target_norm_map:
                overlap.append(target_norm_map[norm])

    # Deduplicate while preserving order
    seen = set()
    ability_overlap = [x for x in overlap if not (x in seen or seen.add(x))]

    if len(ability_overlap) > 0:
        if len(ability_overlap) == len(target_abilities) and len(ability_overlap) == len(guess_abilities):
            ability_status = "exact"
        else:
            ability_status = "partial"
    else:
        ability_status = "none"

    return {
        "character": {
            "id": guess.get("id"),
            "name": guess.get("name"),
            "anime_source": guess.get("anime_source"),
            "role": guess.get("role"),
            "power_tier": guess.get("power_tier"),
            "abilities": guess.get("abilities", []),
            "arc_introduced": guess.get("arc_introduced"),
        },
        "exact_match": exact_match,
        "anime_match": anime_match,
        "role_match": role_match,
        "power_tier_delta": power_tier_delta,
        "power_tier_direction": power_tier_direction,
        "power_tier_match": power_tier_match,
        "ability_overlap": ability_overlap,
        "ability_status": ability_status,
        "arc_proximity": None,  # Omitted for v1
    }

if __name__ == "__main__":
    c1 = {
        "id": "c1",
        "name": "Luffy",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 5,
        "abilities": ["Haki", "Rubber"],
    }
    c2 = {
        "id": "c2",
        "name": "Zoro",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 4,
        "abilities": ["Haki", "Swordsmanship"],
    }
    print(compare_guess(c2, c1))
