# Architecture

Component view of the prototype as it is built. Solid arrows show data flow
inside the application; dotted arrows are calls to the local model runtime.
Boxes with a dashed border are part of the concept and are not built.

```mermaid
flowchart LR
    user(["User"])
    subgraph laptop["Laptop: nothing leaves this box"]
        subgraph page["Web page in the browser"]
            ui["One page<br/>import, questions, summary, transcript"]
            recorder["Recorder<br/>microphone"]
        end
        subgraph backend["Python backend, reachable from this machine only"]
            web["Web application<br/>routes and views"]
            parser["Transcript import<br/>WebVTT"]
            stt["Transcription<br/>faster-whisper"]
            store["Meetings and segments<br/>speaker, start, end, text"]
            index["Indexer<br/>chunk and embed"]
            chat["Chat<br/>find passages, answer with sources"]
            summ["Summariser<br/>notes per section, joined by the program"]
            jobs["Background jobs<br/>transcription, summary"]
        end
        ollama["Ollama<br/>granite4.2:3b, embeddinggemma-2:270m"]
        db[("SQLite<br/>meetings, segments,<br/>chunks, vectors")]
        sound["System sound capture<br/>other participants of a call"]
        who["Speaker recognition"]
        minutes["Import of minutes<br/>PDF, Word"]
        keyword["Keyword search"]
    end
    user --> ui
    user --> recorder
    recorder -- "recording" --> web
    ui -- "file, question" --> web
    web --> parser
    web --> jobs
    jobs --> stt
    jobs --> summ
    parser --> store
    stt --> store
    store --> db
    store --> index
    index --> db
    web --> chat
    chat --> db
    store --> summ
    index -.-> ollama
    chat -.-> ollama
    summ -.-> ollama
    sound -.- stt
    who -.- stt
    minutes -.- parser
    keyword -.- chat

    classDef planned stroke-dasharray: 5 5
    class sound,who,minutes,keyword planned
```

## How a meeting moves through the application

1. **In.** A transcript file is parsed, or a recording is transcribed in the
   background. A recording comes from a file or from the microphone
   recorder on the page. Both ways end in the same form: segments with
   speaker, start, end and text. A transcribed recording has no speakers.
2. **Stored.** The meeting and its segments are saved in SQLite. An uploaded
   recording is deleted once it is transcribed.
3. **Prepared.** Segments are grouped into passages of about 80 words, and
   each passage gets a vector from the embedding model. Vectors are saved
   with a hash of their text, so the same text is never embedded twice.
4. **Asked.** A question gets a vector as well. The three passages closest
   to it go to the language model, which answers from them alone, names the
   passages it used, or says that the meeting does not contain the answer.
5. **Summarised.** The meeting is cut into sections. The language model
   takes notes on each one. The program joins the notes, so every decision
   and action item points to its section, and the model writes only the
   overview.

## Structure of the code

The code separates what is stored, what is done with it and how it is shown.
The embedder, the language model and the transcriber each have an abstract
base class, so a model can be replaced and the tests use stand-ins.

| Part | Modules | Role |
|---|---|---|
| Records | `segment`, `meeting`, `chunk`, `answer`, `meeting_summary` | Immutable data passed between the other parts |
| Storage | `transcript_store`, `vector_store` | The only modules that touch the database |
| Logic | `transcript_parser`, `importer`, `transcriber`, `chunker`, `indexer`, `retriever`, `meeting_chat`, `summariser` | No knowledge of the web or of the page |
| Models | `embedder`, `language_model`, `ollama_client` | The only modules that call Ollama |
| Views | `web_views` | Decides what the page receives |
| Controller | `web_app`, `background_jobs` | Receives requests, calls the logic, chooses the answer status |
| Page | `static/index.html`, `app.css`, `app.js` | German interface; loads nothing from other servers |
| Assembly | `settings`, `pipeline` | Model names and sizes in one place |

## What the prototype does not keep or do

- **Summaries and answers are not stored.** A summary is held in memory
  and is gone when the server stops. Questions and answers are shown on
  the page and saved nowhere.
- **A running transcription or summary is lost** when the server stops.
- **One user, one machine.** There are no accounts and no access from
  other devices.
- **Model runtime and models are installed by hand.** There is no
  installer and no check of the hardware.

## Open points

- **System sound on Windows** is untested and the highest technical risk.
  Without it, a video call is recorded only as far as the microphone hears
  it.
- **Swiss German** is transcribed with 30 to 40% word errors on test
  clips.
- **Speed on the target hardware** is not measured yet.
- The development stage, with a desktop shell and bundled models, is
  described in [tech-stack.md](tech-stack.md).
