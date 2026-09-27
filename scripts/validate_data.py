"""
Animle Data Hygiene & Validation Script
Validates character and relationship data integrity:
- Checks for JSON syntax errors
- Ensures all characters have required fields and unique IDs
- Verifies that there are no dangling relationship IDs
- Audits roster sizes per anime source and flags beta pools (<10 characters)
"""

import sys
import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

REQUIRED_FIELDS = ["id", "name", "anime_source", "role", "power_tier", "abilities"]
MIN_RECOMMENDED_ROSTER = 10

def validate_data() -> bool:
    chars_file = DATA_DIR / "characters.json"
    rels_file = DATA_DIR / "relationship.json"

    if not chars_file.exists():
        print(f"ERROR: {chars_file} not found.")
        return False

    if not rels_file.exists():
        print(f"ERROR: {rels_file} not found.")
        return False

    try:
        with open(chars_file, "r", encoding="utf-8") as f:
            characters = json.load(f)
    except Exception as e:
        print(f"ERROR reading characters.json: {e}")
        return False

    try:
        with open(rels_file, "r", encoding="utf-8") as f:
            relationships = json.load(f)
    except Exception as e:
        print(f"ERROR reading relationship.json: {e}")
        return False

    has_error = False

    # 1. Validate character fields and unique IDs
    char_ids = set()
    for idx, c in enumerate(characters):
        cid = c.get("id")
        if not cid:
            print(f"ERROR: Character at index {idx} missing 'id'.")
            has_error = True
            continue

        if cid in char_ids:
            print(f"ERROR: Duplicate character ID '{cid}'.")
            has_error = True
        char_ids.add(cid)

        for field in REQUIRED_FIELDS:
            if field not in c:
                print(f"ERROR: Character '{cid}' is missing required field '{field}'.")
                has_error = True

        if not isinstance(c.get("abilities", []), list):
            print(f"ERROR: Character '{cid}' 'abilities' must be a list.")
            has_error = True

    print(f"Validated {len(characters)} characters. Unique IDs: {len(char_ids)}.")

    # 2. Check for dangling relationships
    dangling_count = 0
    for idx, rel in enumerate(relationships):
        char_a = rel.get("character_a")
        char_b = rel.get("character_b")

        if char_a not in char_ids:
            print(f"ERROR: Relationship {idx} character_a '{char_a}' does not exist in characters.json.")
            dangling_count += 1
            has_error = True

        if char_b not in char_ids:
            print(f"ERROR: Relationship {idx} character_b '{char_b}' does not exist in characters.json.")
            dangling_count += 1
            has_error = True

    if dangling_count == 0:
        print(f"Validated {len(relationships)} relationships: No dangling IDs found.")
    else:
        print(f"ERROR: Found {dangling_count} dangling relationship references.")

    # 3. Check anime roster size
    counts = Counter(c.get("anime_source", "Unknown") for c in characters)
    print("\nAnime Roster Breakdown:")
    for anime, count in counts.most_common():
        status = "[OK]" if count >= MIN_RECOMMENDED_ROSTER else "[BETA - Smaller Pool]"
        print(f"  - {anime}: {count} characters {status}")

    if has_error:
        print("\nData validation FAILED.")
        return False

    print("\nAll data hygiene checks PASSED!")
    return True

if __name__ == "__main__":
    success = validate_data()
    sys.exit(0 if success else 1)
