"""Settings of the prototype in one place.

The values are the ones chosen in docs/tech-stack.md and confirmed by
the results in docs/measurements.md. Changing a model is a change to
one line here.

Exports:
LANGUAGE_MODEL -- Ollama name of the model that writes answers
EMBEDDING_MODEL -- Ollama name of the model that embeds text
CHUNK_WORDS -- word limit of a chunk
PASSAGE_COUNT -- number of passages given to the language model
ANSWER_LANGUAGE -- language in which answers and summaries are written
SUMMARY_SECTION_WORDS -- word limit of a section when summarising
TRANSCRIPTION_MODEL -- name of the Whisper model that transcribes
TRANSCRIPTION_LANGUAGE -- language of the recordings
"""

LANGUAGE_MODEL = "granite4.2:3b"
EMBEDDING_MODEL = "embeddinggemma-2:270m"
CHUNK_WORDS = 80
PASSAGE_COUNT = 3
ANSWER_LANGUAGE = "German"
SUMMARY_SECTION_WORDS = 350
TRANSCRIPTION_MODEL = "turbo"
TRANSCRIPTION_LANGUAGE = "de"
