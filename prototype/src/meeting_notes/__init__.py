"""Local meeting notes prototype.

Modules:
segment -- the Segment record for one stretch of speech
meeting -- the Meeting record for one imported transcript
transcript_parser -- parsers that turn transcript files into segments
transcript_store -- storage of meetings and segments in SQLite
importer -- import of transcript files into the store
chunk -- the Chunk record for one searchable passage
chunker -- grouping of segments into chunks
embedder -- turning text into vectors with an embedding model
vector_store -- storage of chunks and their vectors in SQLite
indexer -- preparing a meeting for search
retriever -- finding the passages that best match a question
ollama_client -- sending requests to the local Ollama server
language_model -- generating text with a language model
timecode -- showing a time within a meeting as text
answer -- the records for an answer and its sources
meeting_chat -- answering questions from the transcript
model_reply -- reading the JSON replies of the language model
meeting_summary -- the records for the summary of a meeting
summariser -- summarising a meeting from its transcript
background_jobs -- running long work in the background
web_views -- turning records into data for the web page
web_app -- the web application
transcriber -- turning recorded speech into segments
vtt_writer -- writing segments as a WebVTT file
word_error_rate -- measuring the accuracy of a transcription
settings -- the settings of the prototype in one place
pipeline -- putting the parts together with the settings
"""
