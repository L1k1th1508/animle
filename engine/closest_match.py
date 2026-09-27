from engine.normalize import normalize
from engine.levenshtein import levenshtein

def closest_match(guess: str, characters: list) -> tuple:
    if len(characters) == 0:
        raise ValueError("characters list is empty")

    better_guess = normalize(guess)
    best_match = None
    best_distance = float('inf')

    for character in characters:
        all_cases = [character["name"]] + character.get("guess_names", [])
        for case in all_cases:
            normalized_case = normalize(case)
            current_distance = levenshtein(better_guess, normalized_case)

            if current_distance < best_distance:
                best_distance = current_distance
                best_match = character

    if best_match is None:
        raise ValueError("No matches found")

    max_distance = max(1, len(best_match["name"]) // 4)

    if best_distance <= max_distance:
        return (best_match, best_distance, True)
    else:
        return (None, best_distance, False)


if __name__ == "__main__":
    test_chars = [
        {"id": "mha_bakugo", "name": "Katsuki Bakugo", "guess_names": ["Kacchan", "Bakugou Katsuki", "bakugou"]},
        {"id": "mha_deku", "name": "Izuku Midoriya", "guess_names": ["Deku", "Midoriya Izuku"]},
        {"id": "dn_l", "name": "L", "guess_names": ["L Lawliet", "Lawliet"]},
    ]

    print(closest_match("bakugou", test_chars))
    print(closest_match("deku", test_chars))
    print(closest_match("asdfgh", test_chars))
    print(closest_match("k", test_chars))
