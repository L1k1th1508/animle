import pytest
from engine.closest_match import closest_match

CHARACTERS = [
    {
        "id": "mha_bakugo",
        "name": "Katsuki Bakugo",
        "guess_names": ["Kacchan", "Bakugou Katsuki", "bakugou"],
        "anime_source": "My Hero Academia"
    },
    {
        "id": "mha_deku",
        "name": "Izuku Midoriya",
        "guess_names": ["Deku", "Midoriya Izuku"],
        "anime_source": "My Hero Academia"
    },
    {
        "id": "dn_l",
        "name": "L",
        "guess_names": ["L Lawliet", "Lawliet"],
        "anime_source": "Death Note"
    },
]

def test_exact_name_match():
    match, distance, found = closest_match("Izuku Midoriya", CHARACTERS)
    assert found is True
    assert match["id"] == "mha_deku"
    assert distance == 0

def test_alias_match():
    match, distance, found = closest_match("deku", CHARACTERS)
    assert found is True
    assert match["id"] == "mha_deku"
    assert distance == 0

    match2, distance2, found2 = closest_match("Kacchan", CHARACTERS)
    assert found2 is True
    assert match2["id"] == "mha_bakugo"
    assert distance2 == 0

def test_typo_fuzzy_match():
    # "bakugo" close to "bakugou" alias or "katsuki bakugo"
    match, distance, found = closest_match("bakugo", CHARACTERS)
    assert found is True
    assert match["id"] == "mha_bakugo"

def test_no_match_far_distance():
    match, distance, found = closest_match("asdfghqwerty", CHARACTERS)
    assert found is False
    assert match is None
    assert distance > 0

def test_empty_characters_list():
    with pytest.raises(ValueError):
        closest_match("Deku", [])
