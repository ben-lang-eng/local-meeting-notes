"""Measuring how far a transcription is from a reference text.

The word error rate is the usual measure of speech recognition: the
number of words that must be replaced, removed or added to turn the
transcription into the reference, divided by the number of words in
the reference.

Exports:
normalise_words -- return the words of a text in comparable form
count_word_errors -- return the number of word errors
word_error_rate -- return the word error rate
"""

import re

_NOT_A_WORD_CHARACTER = re.compile(r"[^\w\s]", re.UNICODE)


def normalise_words(text: str) -> list[str]:
    """Return the words of a text in a form that can be compared.

    Arguments:
    text -- a reference text or a transcription

    Case and punctuation are ignored, and "ß" counts as "ss", because
    Swiss texts do not use "ß". Numbers are not rewritten: "9" and
    "neun" count as different words.
    """
    lowered = text.casefold().replace("ß", "ss")
    without_punctuation = _NOT_A_WORD_CHARACTER.sub(" ", lowered)
    return without_punctuation.split()


def count_word_errors(reference: str, hypothesis: str) -> int:
    """Return the number of word errors of a transcription.

    Arguments:
    reference -- the correct text
    hypothesis -- the transcription to judge

    The result is the smallest number of words that have to be
    replaced, removed or added to turn the transcription into the
    reference.
    """
    reference_words = normalise_words(reference)
    hypothesis_words = normalise_words(hypothesis)

    # Edit distance over words, kept one row at a time. Entry j of a
    # row is the number of errors between the reference words read so
    # far and the first j words of the transcription.
    previous = list(range(len(hypothesis_words) + 1))
    for row, reference_word in enumerate(reference_words, start=1):
        current = [row]
        for column, hypothesis_word in enumerate(hypothesis_words, start=1):
            replaced = previous[column - 1] + (
                reference_word != hypothesis_word)
            removed = previous[column] + 1
            added = current[column - 1] + 1
            current.append(min(replaced, removed, added))
        previous = current
    return previous[-1]


def word_error_rate(reference: str, hypothesis: str) -> float:
    """Return the word error rate of a transcription.

    Arguments:
    reference -- the correct text
    hypothesis -- the transcription to judge

    The result is 0 for a perfect transcription. It can be above 1
    when the transcription has many more words than the reference.

    Raise ValueError if the reference contains no words.
    """
    reference_length = len(normalise_words(reference))
    if reference_length == 0:
        raise ValueError("The reference text contains no words.")
    return count_word_errors(reference, hypothesis) / reference_length
