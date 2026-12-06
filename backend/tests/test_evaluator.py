"""Evaluator: at least five tests per rule from blueprint section 6."""

import pytest

from app.services.evaluator import cleanup, evaluate, extract_numbers


# ---------------------------------------------------------------------------
# Rule 1: trim, lowercase, collapse spaces, strip trailing punctuation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("  Apples  ", "apples"),
    ("APPLES", "apples"),
    ("a   b   c", "a b c"),
    ("apples.", "apples"),
    ("apples...", "apples"),
    ("apples,;:!?", "apples"),
    ('"apples"', "apples"),
    (" apples \n", "apples"),
    ("Plums!", "plums"),
    ("Figs??", "figs"),
])
def test_rule1_cleanup(raw, expected):
    assert cleanup(raw) == expected


def test_rule1_empty_is_empty():
    assert cleanup("") == ""
    assert cleanup("   ") == ""


# ---------------------------------------------------------------------------
# Rule 2: text answers match exactly after cleanup - never "contains"
# ---------------------------------------------------------------------------

def test_rule2_exact_match_accepted():
    assert evaluate("direct", "Plums", "  plums.  ") is True


def test_rule2_contains_is_rejected():
    assert evaluate("direct", "Plums", "The answer is Plums") is False


def test_rule2_wrong_text_rejected():
    assert evaluate("direct", "Plums", "Pears") is False


def test_rule2_empty_response_rejected():
    assert evaluate("direct", "Plums", "") is False
    assert evaluate("direct", "Plums", None) is False


def test_rule2_case_and_punctuation_only_rejected_partial():
    # partial text (starts with the answer) must not count
    assert evaluate("direct", "Plums", "Plums are nice") is False


# ---------------------------------------------------------------------------
# Rule 3: numbers - first number, small tolerance, zero for counts
# ---------------------------------------------------------------------------

def test_rule3_exact_number():
    assert evaluate("number", "42", "42") is True


def test_rule3_wrong_number():
    assert evaluate("number", "42", "41") is False


def test_rule3_zero_tolerance_for_counts():
    assert evaluate("number", "10", "10.4") is False       # counts are exact
    assert evaluate("number", "10", "10.4", tolerance=0.0) is False


def test_rule3_percent_tolerance():
    assert evaluate("number", "35.7", "36", tolerance=0.5) is True
    assert evaluate("number", "35.7", "37", tolerance=0.5) is False


def test_rule3_thousands_separator():
    assert evaluate("number", "1200", "1,200") is True


def test_rule3_decimal_and_negative():
    assert evaluate("number", "-5", "the answer is -5") is True
    assert evaluate("number", "-5", "the answer is 5") is False


def test_rule3_no_number_is_wrong():
    assert evaluate("number", "42", "forty two") is False


# ---------------------------------------------------------------------------
# Rule 4: multiple choice - accept the letter or the option text
# ---------------------------------------------------------------------------

OPTIONS = ["Apples", "Pears", "Plums"]


def test_rule4_bare_letter():
    assert evaluate("mc", "Pears", "b", OPTIONS) is True
    assert evaluate("mc", "Pears", "B", OPTIONS) is True
    assert evaluate("mc", "Pears", "B.", OPTIONS) is True
    assert evaluate("mc", "Pears", "(b)", OPTIONS) is True


def test_rule4_wrong_letter():
    assert evaluate("mc", "Pears", "a", OPTIONS) is False
    assert evaluate("mc", "Pears", "d", OPTIONS) is False


def test_rule4_option_text():
    assert evaluate("mc", "Pears", "pears", OPTIONS) is True
    assert evaluate("mc", "Pears", "B) Pears", OPTIONS) is True
    assert evaluate("mc", "Pears", "The answer is Pears", OPTIONS) is True


def test_rule4_wrong_option_text():
    assert evaluate("mc", "Pears", "Plums", OPTIONS) is False


def test_rule4_two_options_conflicting():
    assert evaluate("mc", "Pears", "B or C", OPTIONS) is False
    assert evaluate("mc", "Pears", "Apples, not Pears", OPTIONS) is False


def test_rule4_letter_out_of_range():
    assert evaluate("mc", "Pears", "z", OPTIONS) is False


# ---------------------------------------------------------------------------
# Rule 5: true/false - accept true/yes and false/no
# ---------------------------------------------------------------------------

def test_rule5_true_variants():
    assert evaluate("bool", "true", "true") is True
    assert evaluate("bool", "true", "Yes") is True
    assert evaluate("bool", "true", "TRUE.") is True


def test_rule5_false_variants():
    assert evaluate("bool", "false", "false") is True
    assert evaluate("bool", "false", "No") is True
    assert evaluate("bool", "false", "FALSE!") is True


def test_rule5_inverted_answers():
    assert evaluate("bool", "true", "no") is False
    assert evaluate("bool", "false", "yes") is False


def test_rule5_unrecognised_word():
    assert evaluate("bool", "true", "maybe") is False
    assert evaluate("bool", "true", "rising") is False


def test_rule5_conflicting_words():
    assert evaluate("bool", "true", "yes, or no" ) is False
    assert evaluate("bool", "false", "not true") is False


# ---------------------------------------------------------------------------
# Rule 6: conflicting answers in one response => incorrect
# ---------------------------------------------------------------------------

def test_rule6_ten_not_one():
    # The example from the blueprint: must NOT be read as 1 or 10 by luck.
    assert evaluate("number", "10", "There are 10 circles, not 1") is False
    assert evaluate("number", "1", "There are 10 circles, not 1") is False


def test_rule6_two_distinct_numbers():
    assert evaluate("number", "12", "12 or 13, hard to say") is False
    assert evaluate("number", "5", "5 - 3 = 2") is False


def test_rule6_same_number_twice_is_not_conflicting():
    assert evaluate("number", "12", "12, definitely 12") is True


def test_rule6_conflicting_text_options():
    assert evaluate("direct", "Plums", "either Pears or Plums", ["Pears", "Plums"]) is False


def test_rule6_number_with_correct_arithmetic_still_single_value():
    # one value only -> allowed
    assert evaluate("number", "42", "42 (forty two)") is True
