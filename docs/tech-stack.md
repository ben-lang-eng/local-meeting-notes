# Tech stack

The technology choices are shown in two diagrams: the prototype that has
been built, and the development stage that would follow if the concept
becomes a product.

## Prototype

Boxes with a solid border are decided and built. Boxes with a dashed border
are not built, or are a choice that is still open until it is measured on the
target hardware. The figures behind the choices are in
[measurements.md](measurements.md).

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
        jobs["Background threads<br/>for transcription and summary"]
    end

    subgraph audio["Audio and transcription"]
        micro["Microphone recording<br/>in the browser"]
        loopback["System sound<br/>WASAPI loopback, not built"]
        whisper["faster-whisper<br/>on the processor"]
        whispermodel["Whisper model<br/>small or turbo, open"]
        speakers["Speaker recognition<br/>not built"]
    end

    subgraph ai["Local AI runtime"]
        ollama["Ollama"]
        llm["LLM: granite4.2:3b<br/>to be confirmed on Windows"]
        embed["Embedding model<br/>embeddinggemma-2:270m"]
    end

    subgraph data["Storage and retrieval"]
        sqlite["SQLite"]
        fts["Keyword search<br/>SQLite FTS5, not built"]
        vectors["Vector search<br/>compare against all vectors"]
        files["No audio kept<br/>deleted after transcription"]
    end

    subgraph quality["Testing and evaluation"]
        pytest["pytest"]
        golden["Question set and test recordings<br/>to measure the models"]
    end

    platform --> ui
    ui --> backend
    backend --> audio
    backend --> ai
    backend --> data
    quality -.-> backend

    classDef proposed stroke-dasharray: 5 5
    class loopback,whispermodel,speakers,llm,fts proposed
```

Development tooling is not shown in the diagram: Git and GitHub for version
control, uv for the Python environment and Mermaid for diagrams.

### Decided and built

| Layer | Choice | Reason |
|---|---|---|
| Platform | Windows 11 laptop, 16 GB RAM, CPU only | Typical office hardware of the target audience |
| Language | Python | Strongest ecosystem for local AI, and the author's main language |
| Web framework | FastAPI | The app has a small scope: few endpoints, one user |
| UI delivery | Browser talking to a local server | No desktop shell to build or package for a first version |
| Frontend | Plain HTML, CSS and JavaScript, one page | One screen with a transcript, questions and a summary needs no framework |
| Server process | Uvicorn, bound to this machine only | Standard way to run FastAPI; not reachable from the network |
| Background jobs | Threads in the server process | Simplest approach that keeps the page responsive; a running job is lost when the server stops |
| Microphone recording | The browser's own recorder | Needs no audio library and no code for one operating system |
| Transcription | faster-whisper on the processor, 8-bit weights | Runs without a graphics card; 6 to 10% word errors on Standard German test clips |
| Recordings | Deleted after transcription | Only the text is needed; no audio stays on disk |
| Model runtime | Ollama | Already in use by the author; one runtime for LLM and embeddings |
| Embeddings | `embeddinggemma-2:270m` | Finds the right passage as often as `bge-m3` in the test, at less than half the memory |
| Vector search | Compare the question against all stored vectors | Fast enough for single meetings; no extension to install |
| Database | SQLite | One local file with no server, and the author has used it before |
| Testing | pytest; a question set and public test recordings | Behaviour is tested without models; the models are measured separately |

The user interface follows Nielsen's ten usability heuristics and Don Norman's
six design principles, and aims at WCAG 2.2 level AA. See the conventions in
[CLAUDE.md](../CLAUDE.md) and what is not yet checked in
[ui-principles.md](ui-principles.md).

### Open or not built

| Layer | Proposal | Status |
|---|---|---|
| LLM | `granite4.2:3b` | Answers to questions were correct for 19 of 22 in the test. Extracting decisions and action items was unreliable. Speed on Windows is not measured. See the section below |
| Whisper model | `small` or `turbo` | `turbo` makes fewer errors and was slower than real time in the VM. The choice waits for the speed on Windows |
| Swiss German | A model fine-tuned for it | 30 to 40% word errors with both Whisper models on test clips. The largest open risk; not tried |
| System sound | WASAPI loopback | Not built. Needed to record the other participants of a video call; cannot be developed in the VM |
| Speaker recognition | None chosen | Not built. A transcribed recording does not say who is speaking |
| Keyword search | SQLite FTS5 | Not built. Search is by meaning only; whether keywords would recover the missed questions is untested |
| Streaming answers | Tokens sent to the page as they are written | Not built. An answer appears when it is complete |

### Language model choice and fallbacks

The working choice is `granite4.2:3b` from IBM, run through Ollama. The facts
below are taken from its pages on ollama.com as of 4 December 2026. The
memory figure was calculated from the model's metadata; measured in the
development VM it was 2.7 GB with a context of 4,096 tokens and 3.1 GB with
8,192.

| Property | Value |
|---|---|
| Size | 3.66 billion parameters, 2.2 GB on disk at 4-bit quantisation |
| Memory | About 3 GB with an 8,000-token context (calculated) |
| Licence | Apache 2.0, which allows commercial use |
| Languages | 12 named, including German |
| Stated uses | Summarisation, question answering, RAG, JSON output |

It is still a proposal and not a decision. What the prototype has shown, in
the development VM:

- **Answering a question from a few passages works.** 19 of 22 answers were
  correct in the author's review, and both questions without an answer were
  refused.
- **Extracting decisions and action items from a whole meeting does not work
  reliably.** Three versions of the instructions gave three very different
  results. This is fallback level 4 below: the overview with its passages is
  shown as a draft.
- **Speed is the limit, more than memory.** The model read 46 and wrote 10
  tokens per second, and less when the VM was short of memory.

What is still unknown: its speed on a Windows laptop, and whether another
model of this size does better. No other language model was run through the
same questions.

Settings the application fixes and does not leave to defaults:

- **Context length:** set explicitly, about 8,000 tokens. The model supports
  128,000, but that would need about 11 GB for the context alone.
- **Temperature:** low, starting at 0.2, so that output stays close to the
  transcript and is repeatable. The model's default is 1.
- **Thinking mode:** off. It is on by default and adds waiting time on a
  CPU. The "low" setting was not tried.
- **Reply length:** limited to 1,024 tokens, so that a reply that runs on
  cannot block the application for minutes.
- **Answer language:** named in the instructions. Without it, German
  questions were sometimes answered in English.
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

This is the target if the concept becomes a product. None of it is built. Boxes with a thick border are built new at this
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
| Microphone recording in the browser | Audio capture in Rust, microphone and system sound | Direct access to the Windows audio interface, so that a video call is recorded in full |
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
