"""Measure how often retrieval finds the right passage.

Runs the question set of the sample meeting against every combination
of embedding model and chunk size, and prints one result line for each.
A question counts as found at rank n when one of the first n results
contains a cue that answers it.

The script needs a running Ollama server with the models listed in
CONFIGURATIONS. A model that is not installed is reported and skipped.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/evaluate_retrieval.py
"""

import json
from dataclasses import dataclass
from pathlib import Path

from meeting_notes.chunker import Chunker
from meeting_notes.embedder import EmbeddingError, OllamaEmbedder
from meeting_notes.indexer import MeetingIndexer
from meeting_notes.retriever import Retriever
from meeting_notes.segment import Segment
from meeting_notes.transcript_parser import VttParser
from meeting_notes.vector_store import VectorStore

SAMPLE_FOLDER = Path(__file__).resolve().parents[2] / "data" / "samples"
TRANSCRIPT_FILE = SAMPLE_FOLDER / "kundenportal-meeting.vtt"
QUESTIONS_FILE = SAMPLE_FOLDER / "kundenportal-questions.json"

CHUNK_SIZES = (40, 80, 120)
SEARCH_LIMIT = 5
MEETING_ID = 1


@dataclass(frozen=True)
class Configuration:
    """One embedding setup to evaluate.

    Attributes:
    label -- short name shown in the results
    model -- name of the embedding model in Ollama
    document_prefix -- text put in front of every chunk
    question_prefix -- text put in front of every question
    """

    label: str
    model: str
    document_prefix: str = ""
    question_prefix: str = ""


# The prefixes of the second entry are a guess, taken from the format
# of the first EmbeddingGemma model. They are not confirmed for
# version 2.
CONFIGURATIONS = (
    Configuration("embeddinggemma-2", "embeddinggemma-2:270m"),
    Configuration(
        "embeddinggemma-2 +prefix", "embeddinggemma-2:270m",
        document_prefix="title: none | text: ",
        question_prefix="task: search result | query: "),
    Configuration("bge-m3", "bge-m3"),
)


@dataclass(frozen=True)
class Outcome:
    """The retrieval result for one question.

    Attributes:
    question_id -- identifier of the question, such as "q04"
    kind -- type of the question, such as "rare_name"
    rank -- rank of the first correct result, or None if none is
        among the results; always None for questions without answer
    passages_found -- how many of the answering cues were retrieved
    passages_expected -- how many answering cues the question has
    top_score -- score of the best result
    """

    question_id: str
    kind: str
    rank: int | None
    passages_found: int
    passages_expected: int
    top_score: float


def load_segments() -> list[Segment]:
    """Return the segments of the sample meeting."""
    text = TRANSCRIPT_FILE.read_text(encoding="utf-8")
    return VttParser().parse(text)


def load_questions() -> list[dict[str, object]]:
    """Return the questions of the sample meeting."""
    data = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    return data["questions"]


def evaluate_question(
        retriever: Retriever, question: dict[str, object]) -> Outcome:
    """Return the retrieval outcome for one question.

    Arguments:
    retriever -- retriever over the indexed sample meeting
    question -- one entry of the question file
    """
    results = retriever.search(
        MEETING_ID, question["question"], limit=SEARCH_LIMIT)
    passages = question["passages"]

    # The rank of a question is that of the first result holding any
    # of its answering cues.
    rank = None
    for result in results:
        if any(result.chunk.contains_cue(cue) for cue in passages):
            rank = result.rank
            break

    passages_found = sum(
        1 for cue in passages
        if any(result.chunk.contains_cue(cue) for result in results)
    )
    return Outcome(
        question_id=question["id"],
        kind=question["type"],
        rank=rank,
        passages_found=passages_found,
        passages_expected=len(passages),
        top_score=results[0].score if results else 0.0,
    )


def evaluate_configuration(
        configuration: Configuration, max_words: int,
        segments: list[Segment],
        questions: list[dict[str, object]]) -> tuple[int, list[Outcome]]:
    """Return the chunk count and the outcome of every question.

    Arguments:
    configuration -- the embedding setup to use
    max_words -- word limit of the chunks
    segments -- the segments of the sample meeting
    questions -- the questions to ask

    Raise EmbeddingError if the model cannot be used.
    """
    embedder = OllamaEmbedder(
        configuration.model,
        document_prefix=configuration.document_prefix,
        question_prefix=configuration.question_prefix,
    )
    with VectorStore() as store:
        indexer = MeetingIndexer(Chunker(max_words=max_words), embedder, store)
        indexer.index(MEETING_ID, segments)
        retriever = Retriever(embedder, store)
        outcomes = [
            evaluate_question(retriever, question) for question in questions
        ]
        return len(store.get_chunks(MEETING_ID)), outcomes


def share_within(outcomes: list[Outcome], limit: int) -> str:
    """Return the share of outcomes found within a rank, as text.

    Arguments:
    outcomes -- outcomes of the questions that have an answer
    limit -- highest rank that still counts as found
    """
    found = sum(
        1 for outcome in outcomes
        if outcome.rank is not None and outcome.rank <= limit
    )
    return f"{found}/{len(outcomes)}"


def format_result_line(
        label: str, max_words: int, chunk_count: int,
        outcomes: list[Outcome]) -> str:
    """Return one line of the results table.

    Arguments:
    label -- name of the configuration
    max_words -- word limit of the chunks
    chunk_count -- number of chunks the meeting was split into
    outcomes -- the outcome of every question
    """
    answerable = [o for o in outcomes if o.passages_expected > 0]
    unanswerable = [o for o in outcomes if o.passages_expected == 0]

    # Only "two_passages" questions need all their cues. For other
    # types, several cues are alternatives and one is enough.
    several = [o for o in answerable if o.kind == "two_passages"]
    all_found = sum(
        1 for o in several if o.passages_found == o.passages_expected)
    missed = [
        o.question_id for o in answerable if o.rank is None or o.rank > 3
    ]

    lowest_answerable = min(o.top_score for o in answerable)
    highest_unanswerable = max(o.top_score for o in unanswerable)
    return (
        f"| {label} | {max_words} | {chunk_count}"
        f" | {share_within(answerable, 1)}"
        f" | {share_within(answerable, 3)}"
        f" | {share_within(answerable, 5)}"
        f" | {all_found}/{len(several)}"
        f" | {lowest_answerable:.3f} | {highest_unanswerable:.3f}"
        f" | {', '.join(missed) or '-'} |"
    )


def main() -> None:
    """Evaluate every configuration and print the results table."""
    segments = load_segments()
    questions = load_questions()

    print(
        "| Model | Words | Chunks | Rank 1 | Top 3 | Top 5"
        " | Both passages | Lowest top score, answerable"
        " | Highest top score, no answer | Not in top 3 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for configuration in CONFIGURATIONS:
        for max_words in CHUNK_SIZES:
            try:
                chunk_count, outcomes = evaluate_configuration(
                    configuration, max_words, segments, questions)
            except EmbeddingError as error:
                print(f"| {configuration.label} | skipped: {error} |")
                break
            print(format_result_line(
                configuration.label, max_words, chunk_count, outcomes))


if __name__ == "__main__":
    main()
