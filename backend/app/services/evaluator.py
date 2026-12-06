"""Evaluator - blueprint section 6.

Rules:
 1. Trim, lowercase, collapse spaces, strip trailing punctuation.
 2. Text answers must match exactly after cleanup. No "contains".
 3. Numbers: compare with a small tolerance (zero for counts).
 4. Multiple choice: accept the letter or the option text.
 5. True/false: accept true/yes and false/no.
 6. Two conflicting answers in one response => incorrect.

`evaluate` is a pure function so it can be unit-tested without a database.
"""

from __future__ import annotations

import re

_TRAILING_PUNCT = " .,;:!?\"'"

_NUMBER_RE = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?")


def cleanup(text) -> str:
    """Rule 1: trim, lowercase, collapse whitespace, strip outer punctuation."""
    text = re.sub(r"\s+", " ", str(text)).strip().lower()
    return text.strip(_TRAILING_PUNCT)


def extract_numbers(text) -> list[float]:
    """All numbers in the response, in order of appearance."""
    found = []
    for token in _NUMBER_RE.findall(str(text)):
        try:
            found.append(float(token.replace(",", "")))
        except ValueError:
            continue
    return found


def _clean_options(options) -> list[str]:
    return [cleanup(o) for o in (options or []) if str(o).strip()]


def _mentioned(cleaned: str, options: list[str]) -> set[str]:
    return {o for o in options if o and o in cleaned}


def _check_number(raw: str, ground_truth: str, tolerance: float) -> bool:
    numbers = extract_numbers(raw)
    if not numbers:
        return False
    # Rule 6: more than one distinct value = conflicting answers.
    if len({round(n, 6) for n in numbers}) > 1:
        return False
    # Rule 3: first (only) number, compared with tolerance.
    try:
        expected = float(str(ground_truth).replace(",", ""))
    except ValueError:
        return False
    return abs(numbers[0] - expected) <= float(tolerance or 0.0) + 1e-9


def _check_bool(cleaned: str, ground_truth: str) -> bool:
    tokens = set(re.findall(r"[a-z]+", cleaned))
    has_true = bool(tokens & {"true", "yes"})
    has_false = bool(tokens & {"false", "no"})
    if has_true and has_false:  # rule 6
        return False
    if not has_true and not has_false:  # rule 5 requires a recognisable answer
        return False
    expected_true = cleanup(ground_truth) in {"true", "yes"}
    return has_true is expected_true


def _check_mc(raw: str, cleaned: str, ground_truth: str, options: list[str]) -> bool:
    if not options:
        return False
    expected = cleanup(ground_truth)

    # Rule 4a: the bare letter, e.g. "b", "B.", "(b)".
    letter = re.fullmatch(r"\(?([a-z])\)?", cleaned)
    if letter:
        index = ord(letter.group(1)) - 97
        if index < len(options):
            return options[index] == expected
        return False

    # Rule 4a: a letter marker followed by the option text, e.g. "b) Pears".
    marker = re.match(r"^\s*\(?([a-z])\)?[.)]\s*(.+)$", str(raw), re.IGNORECASE)
    if marker:
        rest = cleanup(marker.group(2))
        if rest in options:
            return rest == expected

    # Rule 4b: the option text itself.
    if cleaned in options:
        return cleaned == expected

    # Rule 6: which options are mentioned at all?
    mentioned = _mentioned(cleaned, options)
    if len(mentioned) > 1:
        return False
    if len(mentioned) == 1:
        return mentioned.pop() == expected
    return False


def evaluate(
    question_format: str,
    ground_truth: str,
    response,
    options: list[str] | None = None,
    tolerance: float = 0.0,
) -> bool:
    """Return True when `response` counts as correct for this question."""
    if response is None:
        return False
    raw = str(response)
    cleaned = cleanup(raw)
    if not cleaned:
        return False

    fmt = (question_format or "direct").strip().lower()
    gt_clean = cleanup(ground_truth)

    if fmt == "number":
        return _check_number(raw, str(ground_truth), tolerance)

    if fmt == "bool":
        return _check_bool(cleaned, str(ground_truth))

    if fmt == "mc":
        return _check_mc(raw, cleaned, str(ground_truth), _clean_options(options))

    # Rule 2: direct text, exact match after cleanup.
    if cleaned == gt_clean:
        return True
    # Rule 6 for direct answers that still carry options: >1 option mentioned.
    clean_opts = _clean_options(options)
    if clean_opts and len(_mentioned(cleaned, clean_opts)) > 1:
        return False
    return False
