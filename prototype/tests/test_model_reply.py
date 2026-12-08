"""Tests for the functions that read replies of the language model."""

import pytest

from meeting_notes.language_model import LanguageModelError
from meeting_notes.model_reply import (
    parse_json_object,
    require_list,
    require_object,
    require_text,
    select_numbers,
)


def test_parse_json_object_returns_the_fields() -> None:
    """Return the fields of a reply that is a JSON object."""
    data = parse_json_object('{"found": true, "answer": "Grüezi"}')

    assert data == {"found": True, "answer": "Grüezi"}


def test_parse_json_object_accepts_an_empty_object() -> None:
    """Return an empty dictionary for an object without fields."""
    assert parse_json_object("{}") == {}


@pytest.mark.parametrize(
    "reply", ["", "Text", "[1, 2]", '"Text"', "5", "null"])
def test_parse_json_object_rejects_other_replies(reply: str) -> None:
    """Reject a reply that is not a JSON object."""
    with pytest.raises(LanguageModelError, match="could not be read"):
        parse_json_object(reply)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("Text", "Text"), ("  Text\n", "Text"), ("", ""), ("   ", "")],
)
def test_require_text_returns_text_without_outer_spaces(
        value: str, expected: str) -> None:
    """Return text with leading and trailing spaces removed."""
    assert require_text(value) == expected


@pytest.mark.parametrize("value", [None, 5, True, ["Text"], {"a": "b"}])
def test_require_text_rejects_other_values(value: object) -> None:
    """Reject a value that is not text."""
    with pytest.raises(LanguageModelError, match="could not be read"):
        require_text(value)


@pytest.mark.parametrize("value", [[], [1, "a", None]])
def test_require_list_returns_the_list(value: list[object]) -> None:
    """Return a list unchanged, whatever it contains."""
    assert require_list(value) == value


@pytest.mark.parametrize("value", [None, "Text", 5, {"a": 1}])
def test_require_list_rejects_other_values(value: object) -> None:
    """Reject a value that is not a list."""
    with pytest.raises(LanguageModelError, match="could not be read"):
        require_list(value)


def test_require_object_returns_the_dictionary() -> None:
    """Return a JSON object unchanged."""
    assert require_object({"task": "Brief"}) == {"task": "Brief"}


@pytest.mark.parametrize("value", [None, "Text", 5, ["a"]])
def test_require_object_rejects_other_values(value: object) -> None:
    """Reject a value that is not a JSON object."""
    with pytest.raises(LanguageModelError, match="could not be read"):
        require_object(value)


@pytest.mark.parametrize(
    ("values", "highest", "expected"),
    [
        ([], 3, []),
        ([1], 3, [1]),
        ([3, 1, 2], 3, [3, 1, 2]),
        ([1, 3], 1, [1]),
        ([0, 4, -1], 3, []),
        ([2, 2, 2], 3, [2]),
        (["2", 2.0, None, True, 2], 3, [2]),
        ([1], 0, []),
    ],
)
def test_select_numbers_keeps_valid_numbers_in_order(
        values: list[object], highest: int, expected: list[int]) -> None:
    """Keep whole numbers from 1 to the highest, once each."""
    assert select_numbers(values, highest) == expected


@pytest.mark.parametrize("values", [None, "1, 2", 2, {"1": 2}])
def test_select_numbers_rejects_values_that_are_no_list(
        values: object) -> None:
    """Reject a value that is not a list of numbers."""
    with pytest.raises(LanguageModelError, match="could not be read"):
        select_numbers(values, 3)
