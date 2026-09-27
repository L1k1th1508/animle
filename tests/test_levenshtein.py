import pytest
from engine.levenshtein import levenshtein

def test_identical_strings():
    assert levenshtein("bakugo", "bakugo") == 0
    assert levenshtein("", "") == 0

def test_single_substitution():
    assert levenshtein("cat", "cut") == 1

def test_single_insertion():
    assert levenshtein("bakugo", "bakugou") == 1

def test_single_deletion():
    assert levenshtein("bakugou", "bakugo") == 1

def test_empty_string_comparisons():
    assert levenshtein("", "cat") == 3
    assert levenshtein("cat", "") == 3

def test_completely_different_strings():
    assert levenshtein("luffy", "zoro") == 5

@pytest.mark.parametrize(
    "str_a, str_b, expected",
    [
        ("kitten", "sitting", 3),
        ("rosettacode", "raisethysword", 8),
        ("anime", "animle", 1),
    ],
)
def test_various_cases(str_a, str_b, expected):
    assert levenshtein(str_a, str_b) == expected
