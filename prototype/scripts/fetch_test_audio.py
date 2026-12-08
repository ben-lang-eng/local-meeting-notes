"""Download a few public test recordings with their reference texts.

The clips are used to measure how accurate transcription is. They come
from two public speech corpora on Hugging Face and are fetched one by
one, so that no whole corpus has to be downloaded.

Each set is written to its own folder below data/audio, with a file
manifest.json that lists every clip, its reference text and where it
came from. The data folder is ignored by git: the recordings are not
part of this repository.

This script contacts huggingface.co. It is the only script of the
prototype, besides the model downloads, that uses the internet.

Usage, from the prototype folder:

    python scripts/fetch_test_audio.py
"""

import argparse
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

AUDIO_FOLDER = Path(__file__).resolve().parents[2] / "data" / "audio"
ROWS_URL = "https://datasets-server.huggingface.co/rows"
# The server refuses requests for more than 50 rows with audio.
ROWS_PER_REQUEST = 50
MAX_REQUESTS_PER_OFFSET = 4
FILE_ENDINGS = {
    "audio/flac": ".flac",
    "audio/wav": ".wav",
    "audio/mpeg": ".mp3",
}


@dataclass(frozen=True)
class TestSet:
    """A public corpus from which test clips are taken.

    Attributes:
    name -- name of the folder the clips are written to
    dataset -- name of the dataset on Hugging Face
    description -- what kind of speech the corpus contains
    licence -- licence as stated for the corpus
    text_column -- column that holds the reference text
    sentence_column -- column that identifies a sentence, when the
        same sentence was recorded several times; otherwise None
    offsets -- rows of the test split at which clips are taken, to
        spread them over different speakers
    """

    name: str
    dataset: str
    description: str
    licence: str
    text_column: str
    sentence_column: str | None
    offsets: tuple[int, ...]


TEST_SETS = (
    TestSet(
        name="swiss-parliament",
        dataset="yanickschraner/swiss_parliament_corpus",
        description=(
            "Swiss German speech from the parliament of the canton of"
            " Bern, with Standard German sentences from the official"
            " protocol"),
        licence=(
            "MIT according to the SPC_R paper (arXiv 2506.07726); the"
            " dataset card states no licence"),
        text_column="sentence",
        sentence_column=None,
        offsets=(0, 800, 1600, 2400),
    ),
    TestSet(
        name="tuda-de",
        dataset="uhhlt/Tuda-De",
        description=(
            "Standard German sentences from Wikipedia and Europarl,"
            " read aloud by volunteers"),
        licence="CC BY 4.0",
        text_column="sentence",
        sentence_column="sentence_id",
        offsets=(0, 1000, 2000, 3000),
    ),
)


def fetch_rows(dataset: str, offset: int) -> list[dict[str, object]]:
    """Return rows of the test split of a dataset.

    Arguments:
    dataset -- name of the dataset on Hugging Face
    offset -- number of the first row to return

    Each row holds its columns, and for the audio column a web address
    from which the clip can be downloaded.
    """
    query = urllib.parse.urlencode({
        "dataset": dataset,
        "config": "default",
        "split": "test",
        "offset": offset,
        "length": ROWS_PER_REQUEST,
    })
    with urllib.request.urlopen(f"{ROWS_URL}?{query}", timeout=60) as reply:
        data = json.load(reply)
    return [entry["row"] for entry in data["rows"]]


def choose_rows(
        test_set: TestSet, clips_per_offset: int) -> list[dict[str, object]]:
    """Return the rows of the clips to download.

    Arguments:
    test_set -- the corpus to take clips from
    clips_per_offset -- number of clips to take at each offset

    When the corpus has several recordings of one sentence, only the
    first recording of each sentence is taken.
    """
    chosen = []
    seen_sentences = set()
    for offset in test_set.offsets:
        taken = 0
        # Repeated recordings of a sentence are skipped, so several
        # requests can be needed to find enough different sentences.
        for request in range(MAX_REQUESTS_PER_OFFSET):
            rows = fetch_rows(
                test_set.dataset, offset + request * ROWS_PER_REQUEST)
            for row in rows:
                if taken == clips_per_offset:
                    break
                if test_set.sentence_column is not None:
                    sentence = row[test_set.sentence_column]
                    if sentence in seen_sentences:
                        continue
                    seen_sentences.add(sentence)
                chosen.append(row)
                taken += 1
            if taken == clips_per_offset or not rows:
                break
    return chosen


def download_set(test_set: TestSet, clips_per_offset: int) -> None:
    """Download the clips of one corpus and write their manifest.

    Arguments:
    test_set -- the corpus to take clips from
    clips_per_offset -- number of clips to take at each offset
    """
    folder = AUDIO_FOLDER / test_set.name
    folder.mkdir(parents=True, exist_ok=True)

    clips = []
    total_bytes = 0
    rows = choose_rows(test_set, clips_per_offset)
    for number, row in enumerate(rows, start=1):
        audio = row["audio"][0]
        file_name = f"clip_{number:03d}{FILE_ENDINGS[audio['type']]}"
        with urllib.request.urlopen(audio["src"], timeout=60) as reply:
            content = reply.read()
        (folder / file_name).write_bytes(content)
        total_bytes += len(content)
        clips.append({"file": file_name, "text": row[test_set.text_column]})

    manifest = {
        "dataset": test_set.dataset,
        "url": f"https://huggingface.co/datasets/{test_set.dataset}",
        "split": "test",
        "description": test_set.description,
        "licence": test_set.licence,
        "clips": clips,
    }
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(
        f"{test_set.name}: {len(clips)} clips,"
        f" {total_bytes / 1_000_000:.1f} MB, written to {folder}")


def main() -> None:
    """Download the clips of every test set."""
    parser = argparse.ArgumentParser(
        description="Download public test recordings with their texts.")
    parser.add_argument(
        "--clips-per-offset", type=int, default=10,
        help="clips taken at each of four places in a corpus (default 10)")
    arguments = parser.parse_args()

    for test_set in TEST_SETS:
        download_set(test_set, arguments.clips_per_offset)


if __name__ == "__main__":
    main()
