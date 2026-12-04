# Tech stack

Current state of the technology choices, by layer. Boxes with a solid border
are decided. Boxes with a dashed border are proposals that still need to be
confirmed by measurement on CPU-only hardware. The bottom group is the product
route and is not part of the prototype.

```mermaid
flowchart TB
    subgraph platform["Target platform"]
        os["Windows 11 office laptop<br/>16 GB RAM, no dedicated GPU"]
    end

    subgraph ui["User interface"]
        browser["Web UI in the browser"]
        frontend["Plain HTML + JavaScript"]
    end

    subgraph backend["Backend"]
        python["Python"]
        fastapi["FastAPI on localhost"]
        uvicorn["Uvicorn server process"]
        jobs["Background worker<br/>for transcription and summary"]
    end

    subgraph audio["Audio and transcription"]
        capture["Microphone + WASAPI loopback"]
        whisper["faster-whisper<br/>model size open"]
    end

    subgraph ai["Local AI runtime"]
        ollama["Ollama"]
        llm["LLM, 3-4B parameters<br/>model open"]
        embed["Embedding model<br/>bge-m3"]
    end

    subgraph data["Storage and retrieval"]
        sqlite["SQLite"]
        fts["Keyword search<br/>SQLite FTS5"]
        vectors["Vector search<br/>compare against all vectors"]
        files["Audio files on disk"]
    end

    subgraph quality["Testing and evaluation"]
        pytest["pytest"]
        golden["Question set with expected excerpts<br/>to measure retrieval"]
    end

    subgraph tooling["Development"]
        dev["Git + GitHub, uv, Mermaid"]
    end

    subgraph later["Later: product route, not in the prototype"]
        tauri["Tauri desktop shell in Rust<br/>replaces the browser tab"]
        bundled["Bundled whisper.cpp and llama-server<br/>replace the separate Ollama install"]
        installer["Single signed Windows installer"]
        otheros["macOS and Linux audio capture"]
        phone["Phone viewer served from the laptop"]
        export["Jira and Confluence export<br/>with user confirmation"]
    end

    platform --> ui
    ui --> backend
    backend --> audio
    backend --> ai
    backend --> data
    quality -.-> backend
    backend -.-> later

    classDef proposed stroke-dasharray: 5 5
    class frontend,uvicorn,jobs,capture,whisper,llm,embed,fts,vectors,files,pytest,golden proposed
```

## Decided

| Layer | Choice | Reason |
|---|---|---|
| Platform | Windows 11 laptop, 16 GB RAM, CPU only | Typical office hardware of the target audience |
| Language | Python | Strongest ecosystem for local AI, and the author's main language |
| Web framework | FastAPI | The app has a small scope: few endpoints, one user, streaming answers |
| UI delivery | Browser talking to a local server | No desktop shell to build or package for a first version |
| Model runtime | Ollama | Already in use by the author; one runtime for LLM and embeddings |
| Database | SQLite | One local file with no server, and the author has used it before |

The user interface follows Nielsen's ten usability heuristics and Don Norman's
six design principles, and conforms to WCAG 2.2 at level AA. See the
conventions in [CLAUDE.md](../CLAUDE.md).

## Proposed

| Layer | Proposal | Open question |
|---|---|---|
| Frontend | Plain HTML and JavaScript | Whether a framework is worth it for a transcript and chat view |
| Server process | Uvicorn | Standard way to run FastAPI; not yet tried on the target laptop |
| Background jobs | Worker thread or process | Simplest approach that keeps the server responsive |
| Audio capture | Microphone plus WASAPI loopback | Untested; highest technical risk |
| Transcription | faster-whisper | Model size versus speed on CPU, quality on German |
| LLM | 3-4B parameter model | Which model summarises German best in about 3 GB of RAM |
| Embeddings | bge-m3 | German support and memory use next to the LLM |
| Keyword search | SQLite FTS5 | Whether it handles German word forms well enough |
| Vector search | Compare the question against all stored vectors | Fast enough at this size; a vector extension is the alternative |
| Testing | pytest and a small question set | Size and content of the question set |

## Later

These belong to a product version and are listed to show where the design can
grow. None of them is built or planned for the prototype.

- Tauri desktop shell in Rust, with tray icon, hotkey and auto-update.
- whisper.cpp and llama-server bundled with the app, so one installer is enough.
- Audio capture for macOS and Linux.
- A phone viewer served from the laptop over the local network.
- Export of action items to Jira and Confluence, each confirmed by the user.
