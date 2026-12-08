"""A stand-in language model for tests that need no model.

Exports:
FakeLanguageModel -- returns replies that the test chose beforehand
"""

from meeting_notes.language_model import LanguageModel, LanguageModelError


class FakeLanguageModel(LanguageModel):
    """Returns replies that the test chose beforehand.

    Attributes:
    calls -- instructions, prompt and reply schema of every call

    Public methods:
    generate -- return the next chosen reply and record the call
    """

    def __init__(self, *replies: str, failing: bool = False) -> None:
        """Choose the replies the model returns, in order.

        Arguments:
        replies -- the reply of each call, first call first
        failing -- raise LanguageModelError on every call when True
        """
        self._replies = list(replies)
        self._failing = failing
        self.calls: list[tuple[str, str, dict[str, object] | None]] = []

    def generate(
            self,
            instructions: str,
            prompt: str,
            reply_schema: dict[str, object] | None = None) -> str:
        """Return the next chosen reply and record the call.

        Arguments:
        instructions -- the instructions given to the model
        prompt -- the prompt given to the model
        reply_schema -- the reply schema given to the model

        Raise LanguageModelError if the model was created as failing
        or has no reply left.
        """
        self.calls.append((instructions, prompt, reply_schema))
        if self._failing or not self._replies:
            raise LanguageModelError("The fake model has no reply.")
        return self._replies.pop(0)
