# Tech stack

The technology choices are shown in two diagrams: the prototype that is being
built now, and the development stage that would follow if the concept becomes
a product.

## Prototype

Boxes with a solid border are decided. Boxes with a dashed border are
proposals that still need to be confirmed by measurement on CPU-only hardware.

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

    platform --> ui
    ui --> backend
    backend --> audio
    backend --> ai
    backend --> data
    quality -.-> backend

    classDef proposed stroke-dasharray: 5 5
    class frontend,uvicorn,jobs,capture,whisper,llm,embed,fts,vectors,files,pytest,golden proposed
```

Development tooling is not shown in the diagram: Git and GitHub for version
control, uv for the Python environment and Mermaid for diagrams.

### Decided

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

### Proposed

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

## Development stage

This is the target if the concept becomes a product. None of it is built or
planned for the prototype. Boxes with a thick border are built new at this
stage; the others carry over from the prototype.

```mermaid
flowchart TB
    subgraph shell["Desktop application"]
        tauri["Tauri<br/>window, tray icon, hotkey, auto-update"]
        lockdown["Network access denied<br/>in the app configuration"]
    end

    subgraph ui["User interface"]
        webui["Web UI from the prototype<br/>HTML + JavaScript"]
    end

    subgraph core["Application core in Rust"]
        pipeline["Pipeline and job queue<br/>import, chunking, retrieval, summary"]
        capture["Audio capture<br/>microphone + WASAPI loopback"]
    end

    subgraph ai["Local AI, bundled as sidecar processes"]
        whisper["whisper.cpp<br/>transcription"]
        llama["llama-server<br/>LLM and embeddings"]
    end

    subgraph data["Storage and retrieval"]
        sqlite["SQLite schema from the prototype"]
        search["Keyword and vector search"]
        files["Audio files on disk"]
    end

    subgraph knowledge["Carried over as knowledge, not code"]
        settings["Model choice, prompts,<br/>chunk and retrieval settings"]
        evals["Evaluation question set<br/>and measured timings"]
    end

    subgraph delivery["Delivery"]
        installer["Single signed Windows installer"]
    end

    shell --> ui
    ui --> core
    core --> ai
    core --> data
    knowledge -.-> core
    shell --> delivery

    classDef added stroke-width: 3px
    class tauri,lockdown,pipeline,capture,whisper,llama,installer added
```

| Prototype | Development stage | Why |
|---|---|---|
| Browser tab | Tauri desktop window | A real desktop app with tray icon, hotkey and auto-update |
| FastAPI, Uvicorn and Python worker | Rust core with a job queue | One compiled program, no bundled Python runtime, less memory beside the models |
| Python audio libraries | Audio capture in Rust | Direct access to the Windows audio interface |
| Ollama, installed separately | whisper.cpp and llama-server, bundled | One installer with nothing else to set up |
| faster-whisper | whisper.cpp | Fits the bundled approach; no Python needed |
| Manual setup | Single signed installer | Needed for non-technical office users |
| Local server open on a port | Network access denied by configuration | The local-only promise is enforced, not just intended |

The backend is rewritten, not wrapped. What carries over from the prototype is
the web UI, the database schema, the model and retrieval settings, and the
evaluation set. A possible migration path is to wrap the Python backend in
Tauri first and move it to Rust one module at a time.

### Expansion beyond the Windows laptop

These are later features, not part of either stack:

- Audio capture for macOS and Linux.
- A phone viewer served from the laptop over the local network.
- Export of action items to Jira and Confluence, each confirmed by the user.
