import pytest
from engine.compare import compare_guess

@pytest.fixture
def target_char():
    return {
        "id": "op_luffy",
        "name": "Monkey D. Luffy",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 5,
        "abilities": [
            "Gum-Gum powers (Devil Fruit)",
            "Conqueror's Haki",
            "Gear transformations",
        ],
        "arc_introduced": "East Blue",
    }

def test_exact_match(target_char):
    res = compare_guess(target_char, target_char)
    assert res["exact_match"] is True
    assert res["anime_match"] is True
    assert res["role_match"] is True
    assert res["power_tier_match"] is True
    assert res["power_tier_direction"] == "equal"
    assert res["power_tier_delta"] == 0
    assert res["ability_status"] == "exact"
    assert len(res["ability_overlap"]) == 3

def test_no_match(target_char):
    guess = {
        "id": "dn_light",
        "name": "Light Yagami",
        "anime_source": "Death Note",
        "role": "antagonist",
        "power_tier": 2,
        "abilities": ["Genius intellect", "Death Note ownership"],
        "arc_introduced": "L Arc",
    }
    res = compare_guess(guess, target_char)
    assert res["exact_match"] is False
    assert res["anime_match"] is False
    assert res["role_match"] is False
    assert res["power_tier_match"] is False
    assert res["power_tier_direction"] == "higher"  # target (5) is higher than guess (2)
    assert res["power_tier_delta"] == 3
    assert res["ability_status"] == "none"
    assert res["ability_overlap"] == []

def test_partial_ability_overlap(target_char):
    guess = {
        "id": "op_zoro",
        "name": "Roronoa Zoro",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 4,
        "abilities": [
            "Conqueror's Haki",
            "Three-Sword Style",
        ],
    }
    res = compare_guess(guess, target_char)
    assert res["exact_match"] is False
    assert res["anime_match"] is True
    assert res["role_match"] is True
    assert res["ability_status"] == "partial"
    assert "Conqueror's Haki" in res["ability_overlap"]
    assert len(res["ability_overlap"]) == 1

def test_power_tier_directions(target_char):
    # Case: Target higher (guess lower)
    guess_low = {
        "id": "g_low",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 3,
        "abilities": [],
    }
    res_low = compare_guess(guess_low, target_char)
    assert res_low["power_tier_direction"] == "higher"
    assert res_low["power_tier_delta"] == 2
    assert res_low["power_tier_match"] is False

    # Case: Target lower (guess higher)
    guess_high = {
        "id": "g_high",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 7,
        "abilities": [],
    }
    res_high = compare_guess(guess_high, target_char)
    assert res_high["power_tier_direction"] == "lower"
    assert res_high["power_tier_delta"] == -2
    assert res_high["power_tier_match"] is False

    # Case: Equal tier
    guess_equal = {
        "id": "g_eq",
        "anime_source": "One Piece",
        "role": "protagonist",
        "power_tier": 5,
        "abilities": [],
    }
    res_equal = compare_guess(guess_equal, target_char)
    assert res_equal["power_tier_direction"] == "equal"
    assert res_equal["power_tier_delta"] == 0
    assert res_equal["power_tier_match"] is True
