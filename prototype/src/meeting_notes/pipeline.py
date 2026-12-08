"""Putting the parts of the prototype together with its settings.

Exports:
create_indexer -- return an indexer that uses the configured models
create_chat -- return a chat that uses the configured models
create_summariser -- return a summariser that uses the configured model
create_transcriber -- return a transcriber that uses the configured model
"""

from meeting_notes.chunker import Chunker
from meeting_notes.embedder import OllamaEmbedder
from meeting_notes.indexer import MeetingIndexer
from meeting_notes.language_model import OllamaLanguageModel
from meeting_notes.meeting_chat import MeetingChat
from meeting_notes.retriever import Retriever
from meeting_notes.settings import (
    ANSWER_LANGUAGE,
    CHUNK_WORDS,
    EMBEDDING_MODEL,
    LANGUAGE_MODEL,
    PASSAGE_COUNT,
    SUMMARY_SECTION_WORDS,
    TRANSCRIPTION_LANGUAGE,
    TRANSCRIPTION_MODEL,
)
from meeting_notes.summariser import MeetingSummariser
from meeting_notes.transcriber import Transcriber, WhisperTranscriber
from meeting_notes.vector_store import VectorStore


def create_indexer(vector_store: VectorStore) -> MeetingIndexer:
    """Return an indexer that uses the configured chunk size and model.

    Arguments:
    vector_store -- where chunks and vectors are saved
    """
    return MeetingIndexer(
        Chunker(max_words=CHUNK_WORDS),
        OllamaEmbedder(EMBEDDING_MODEL),
        vector_store,
    )


def create_chat(
        vector_store: VectorStore,
        passage_count: int = PASSAGE_COUNT) -> MeetingChat:
    """Return a chat that uses the configured models.

    Arguments:
    vector_store -- holds the chunks and vectors of the meetings
    passage_count -- number of passages given to the language model
        (default: the configured number)
    """
    retriever = Retriever(OllamaEmbedder(EMBEDDING_MODEL), vector_store)
    return MeetingChat(
        retriever, OllamaLanguageModel(LANGUAGE_MODEL), passage_count,
        ANSWER_LANGUAGE)


def create_summariser() -> MeetingSummariser:
    """Return a summariser that uses the configured model and language.

    Sections do not overlap, so that nothing is noted twice.
    """
    return MeetingSummariser(
        OllamaLanguageModel(LANGUAGE_MODEL),
        Chunker(max_words=SUMMARY_SECTION_WORDS, overlap_cues=0),
        ANSWER_LANGUAGE,
    )


def create_transcriber() -> Transcriber:
    """Return a transcriber that uses the configured model and language.

    The model must already be on this machine: the transcriber
    downloads nothing.
    """
    return WhisperTranscriber(TRANSCRIPTION_MODEL, TRANSCRIPTION_LANGUAGE)
