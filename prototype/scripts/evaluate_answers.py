"""Answer the sample questions and write a report for checking by hand.

For every question of the sample meeting the report shows the model's
answer beside the expected one. Three things are checked automatically:
whether the found flag is right, whether an answering cue was among
the passages given to the model, and whether a cited passage contains
an answering cue. Whether the answer text is correct and faithful to
the transcript has to be judged by a person.

The script needs a running Ollama server with the models named in
meeting_notes/settings.py. A run takes several minutes.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/evaluate_answers.py REPORT_FILE
"""

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path

from meeting_notes.answer import Answer, Citation
from meeting_notes.pipeline import create_chat, create_indexer
from meeting_notes.settings import (
    CHUNK_WORDS,
    EMBEDDING_MODEL,
    LANGUAGE_MODEL,
    PASSAGE_COUNT,
)
from meeting_notes.transcript_parser import VttParser
from meeting_notes.vector_store import VectorStore

SAMPLE_FOLDER = Path(__file__).resolve().parents[2] / "data" / "samples"
TRANSCRIPT_FILE = SAMPLE_FOLDER / "kundenportal-meeting.vtt"
QUESTIONS_FILE = SAMPLE_FOLDER / "kundenportal-questions.json"
MEETING_ID = 1


@dataclass(frozen=True)
class Outcome:
    """The result of asking one question.

    Attributes:
    question -- the entry of the question file
    answer -- what the chat returned
    seconds -- how long the answer took
    """

    question: dict[str, object]
    answer: Answer
    seconds: float

    @property
    def has_answer(self) -> bool:
        """Return True if the meeting contains an answer."""
        return len(self.question["passages"]) > 0

    @property
    def flag_correct(self) -> bool:
        """Return True if the found flag matches the question file."""
        return self.answer.found == self.has_answer

    @property
    def passage_retrieved(self) -> bool:
        """Return True if the model was given an answering cue."""
        return self._any_contains(self.answer.consulted)

    @property
    def citation_correct(self) -> bool:
        """Return True if a cited passage contains an answering cue."""
        return self._any_contains(self.answer.citations)

    def _any_contains(self, passages: tuple[Citation, ...]) -> bool:
        """Return True if one of the passages holds an answering cue.

        Arguments:
        passages -- the passages to look through
        """
        return any(
            passage.chunk.contains_cue(cue)
            for passage in passages
            for cue in self.question["passages"]
        )


def ask_all_questions() -> list[Outcome]:
    """Return the outcome of every question of the sample meeting."""
    segments = VttParser().parse(TRANSCRIPT_FILE.read_text(encoding="utf-8"))
    questions = json.loads(
        QUESTIONS_FILE.read_text(encoding="utf-8"))["questions"]

    outcomes = []
    with VectorStore() as store:
        create_indexer(store).index(MEETING_ID, segments)
        chat = create_chat(store)
        for question in questions:
            started = time.monotonic()
            answer = chat.ask(MEETING_ID, question["question"])
            seconds = time.monotonic() - started
            outcomes.append(Outcome(question, answer, seconds))
            print(f"{question['id']} answered in {seconds:.0f} s", flush=True)
    return outcomes


def yes_no(value: bool) -> str:
    """Return a truth value as "yes" or "no".

    Arguments:
    value -- the value to show
    """
    return "yes" if value else "no"


def format_summary(outcomes: list[Outcome]) -> list[str]:
    """Return the lines of the summary at the top of the report.

    Arguments:
    outcomes -- the outcome of every question
    """
    answerable = [o for o in outcomes if o.has_answer]
    unanswerable = [o for o in outcomes if not o.has_answer]
    found = [o for o in answerable if o.answer.found]
    seconds = sorted(o.seconds for o in outcomes)

    return [
        "# Answer evaluation",
        "",
        f"- Language model: `{LANGUAGE_MODEL}`",
        f"- Embedding model: `{EMBEDDING_MODEL}`",
        f"- Chunk size: {CHUNK_WORDS} words; passages per question:"
        f" {PASSAGE_COUNT}",
        "",
        "| Check | Result |",
        "|---|---|",
        "| Answerable questions reported as found"
        f" | {len(found)}/{len(answerable)} |",
        "| Unanswerable questions reported as not found"
        f" | {sum(1 for o in unanswerable if not o.answer.found)}"
        f"/{len(unanswerable)} |",
        "| Answering passage was given to the model"
        f" | {sum(1 for o in answerable if o.passage_retrieved)}"
        f"/{len(answerable)} |",
        "| Found answers that cite an answering passage"
        f" | {sum(1 for o in found if o.citation_correct)}/{len(found)} |",
        f"| Median time per answer | {seconds[len(seconds) // 2]:.0f} s |",
        f"| Longest time per answer | {seconds[-1]:.0f} s |",
        "",
        "The column \"Correct?\" below is filled in by hand.",
        "",
    ]


def format_question(outcome: Outcome) -> list[str]:
    """Return the report lines for one question.

    Arguments:
    outcome -- the outcome of the question
    """
    question = outcome.question
    answer = outcome.answer
    cited = ", ".join(
        f"{c.chunk.first_cue}-{c.chunk.last_cue}" for c in answer.citations)
    consulted = ", ".join(
        f"{c.chunk.first_cue}-{c.chunk.last_cue}" for c in answer.consulted)

    return [
        f"## {question['id']} ({question['type']})",
        "",
        f"**Question:** {question['question']}",
        "",
        f"**Expected:** {question['answer'] or '(not in the meeting)'}",
        "",
        f"**Answer:** {answer.text}",
        "",
        "| Found | Flag right | Passage given | Citation right"
        " | Seconds | Correct? |",
        "|---|---|---|---|---|---|",
        f"| {yes_no(answer.found)} | {yes_no(outcome.flag_correct)}"
        f" | {yes_no(outcome.passage_retrieved)}"
        f" | {yes_no(outcome.citation_correct)}"
        f" | {outcome.seconds:.0f} | |",
        "",
        f"Answering cues: {question['passages'] or 'none'}."
        f" Cited cues: {cited or 'none'}."
        f" Consulted cues: {consulted or 'none'}.",
        "",
    ]


def main() -> None:
    """Ask every question and write the report file."""
    parser = argparse.ArgumentParser(
        description="Answer the sample questions and write a report.")
    parser.add_argument("report", type=Path, help="file to write")
    arguments = parser.parse_args()

    outcomes = ask_all_questions()
    lines = format_summary(outcomes)
    for outcome in outcomes:
        lines += format_question(outcome)
    arguments.report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {arguments.report}")


if __name__ == "__main__":
    main()
