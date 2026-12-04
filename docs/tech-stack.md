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
        llm["LLM: granite4.2:3b<br/>to be confirmed by test"]
        embed["Embedding model<br/>bge-m3 or embeddinggemma-2"]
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
| LLM | granite4.2:3b | Quality of German summaries and speed on CPU; see the section below |
| Embeddings | bge-m3 or embeddinggemma-2 (270m) | German retrieval quality; the smaller model needs about 300 MB |
| Keyword search | SQLite FTS5 | Whether it handles German word forms well enough |
| Vector search | Compare the question against all stored vectors | Fast enough at this size; a vector extension is the alternative |
| Testing | pytest and a small question set | Size and content of the question set |

### Language model choice and fallbacks

The working choice is `granite4.2:3b` from IBM, run through Ollama. The facts
below are taken from its pages on ollama.com as of 4 December 2026. Memory
figures are calculated from the model's metadata and have not been measured.

| Property | Value |
|---|---|
| Size | 3.66 billion parameters, 2.2 GB on disk at 4-bit quantisation |
| Memory | About 3 GB with an 8,000-token context (calculated) |
| Licence | Apache 2.0, which allows commercial use |
| Languages | 12 named, including German |
| Stated uses | Summarisation, question answering, RAG, JSON output |

It is a proposal and not a decision, because three things are unknown: the
quality of its German summaries, its speed on a CPU, and whether a smaller
or newer model does as well. It will be confirmed or replaced by running the
same German transcript through the candidates in CPU-only mode and comparing
faithfulness to the transcript, speed and memory use.

Settings the application fixes and does not leave to defaults:

- **Context length:** set explicitly, about 8,000 tokens. The model supports
  128,000, but that would need about 11 GB for the context alone.
- **Temperature:** low, starting at 0.2, so that output stays close to the
  transcript and is repeatable. The model's default is 1.
- **Thinking mode:** off to start with. It is on by default and adds waiting
  time on a CPU; "low" is tested on harder questions.
- **Model name:** read from a setting, so that changing model is a
  one-line change.

Fallbacks, from cheapest to most disruptive:

| Level | Fallback | When | Trade-off |
|---|---|---|---|
| 1. Settings | Higher-precision file, thinking on "low", prompt and chunk changes | Quality is close but not enough | More memory or longer waits |
| 2. Other model | `lfm3:1.7b` | Granite is too slow or too heavy | About 1 GB; quality unknown; licence to be read |
| 2. Other model | `gemma4:e2b` | Granite's German is not good enough | 4.6 GB, over the memory budget; licence to be read |
| 2. Other model | `granite4.2:8b` | The laptop has 32 GB or a graphics card | Same licence, larger and slower |
| 3. Hardware tiers | Pick the model by installed memory at first start | Laptops differ widely | More combinations to test |
| 4. Design | Show relevant excerpts with a short summary on top; summarise in smaller steps | No small model summarises German well enough | Less polished summaries |
| 4. Design | One stronger PC in the office serves the laptops | Laptops are too weak | Goes beyond "runs on the laptop" |

A cloud model is not a fallback. The requirement is that no meeting content
leaves the laptop.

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
