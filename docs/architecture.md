# Architecture

First draft of the component view. Solid arrows show data flow inside the
application; dotted arrows are calls to the local model runtime.

```mermaid
flowchart LR
    user(["User"])
    subgraph laptop["Windows laptop: nothing leaves this box"]
        ui["Web UI in browser<br/>record, import, summary, chat"]
        subgraph backend["Python backend on localhost"]
            capture["Audio capture<br/>microphone + system sound"]
            importer["Transcript import<br/>VTT, SRT, TXT"]
            stt["Transcription<br/>faster-whisper"]
            norm["Normalise to segments<br/>speaker, start, end, text"]
            index["Chunk + embed"]
            summ["Summariser<br/>chunk by chunk, then combine"]
            chat["Chat<br/>hybrid retrieval, then answer with citations"]
        end
        ollama["Ollama<br/>LLM 3-4B + embedding model"]
        db[("SQLite<br/>segments, keyword index, vectors,<br/>summaries, chat log")]
        audio[("Audio files")]
    end
    user --> ui
    ui --> capture
    ui --> importer
    ui --> chat
    capture --> audio
    audio --> stt
    stt --> norm
    importer --> norm
    norm --> db
    norm --> index
    index --> db
    norm --> summ
    summ --> db
    chat --> db
    index -.-> ollama
    summ -.-> ollama
    chat -.-> ollama
```

## Open points

- Library and model choices (transcription model size, embedding model) are
  proposals and still need to be measured on CPU-only hardware.
- Audio capture of system sound on Windows is untested and the highest risk.
