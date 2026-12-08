"""Reading the JSON replies of the language model safely.

A small model does not always keep to the requested format. These
functions check each part of a reply and raise one kind of error when
something is not as expected.

Exports:
parse_json_object -- return a reply as a dictionary
require_text -- return a value as text
require_list -- return a value as a list
require_object -- return a value as a dictionary
select_numbers -- return the valid reference numbers in a list
"""

import json

from meeting_notes.language_model import LanguageModelError

_UNREADABLE = "The model's reply could not be read."


def parse_json_object(reply: str) -> dict[str, object]:
    """Return a model reply as a dictionary.

    Arguments:
    reply -- the text the model returned

    Raise LanguageModelError if the reply is not a JSON object.
    """
    try:
        data = json.loads(reply)
    except ValueError as error:
        raise LanguageModelError(_UNREADABLE) from error
    if not isinstance(data, dict):
        raise LanguageModelError(_UNREADABLE)
    return data


def require_text(value: object) -> str:
    """Return a value from a reply as text without surrounding spaces.

    Arguments:
    value -- the value to check

    Raise LanguageModelError if the value is not text.
    """
    if not isinstance(value, str):
        raise LanguageModelError(_UNREADABLE)
    return value.strip()


def require_list(value: object) -> list[object]:
    """Return a value from a reply as a list.

    Arguments:
    value -- the value to check

    Raise LanguageModelError if the value is not a list.
    """
    if not isinstance(value, list):
        raise LanguageModelError(_UNREADABLE)
    return value


def require_object(value: object) -> dict[str, object]:
    """Return a value from a reply as a dictionary.

    Arguments:
    value -- the value to check

    Raise LanguageModelError if the value is not a JSON object.
    """
    if not isinstance(value, dict):
        raise LanguageModelError(_UNREADABLE)
    return value


def select_numbers(values: object, highest: int) -> list[int]:
    """Return the valid reference numbers in a list from a reply.

    Arguments:
    values -- the list the model gave, such as passage numbers
    highest -- the highest number the model was allowed to name

    A number is valid when it is a whole number from 1 to highest.
    Other entries and repeats are dropped; the order is kept.

    Raise LanguageModelError if values is not a list.
    """
    numbers = []
    for value in require_list(values):
        is_number = isinstance(value, int) and not isinstance(value, bool)
        if is_number and 1 <= value <= highest and value not in numbers:
            numbers.append(value)
    return numbers
