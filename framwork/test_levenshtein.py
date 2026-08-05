# test_levenshtein.py

from levenshtein import levenshtein


test_cases = [
    ("cat", "cut", 1),          # traced by hand earlier — 1 substitution
    ("bakugo", "bakugo", 0),    # identical strings — zero edits
    ("bakugo", "bakugou", 1),   # one extra letter — 1 insertion
    ("", "cat", 3),              # empty string vs "cat" — 3 inserts
    ("cat", "", 3),               # reverse direction — 3 deletes
    ("luffy", "zoro", 5),          # completely different words — should be high
]

for str_a, str_b, expected in test_cases:
    result = levenshtein(str_a, str_b)
    status = "PASS" if result == expected else "FAIL"
    print(f"{status}: distance('{str_a}', '{str_b}') = {result} (expected {expected})")