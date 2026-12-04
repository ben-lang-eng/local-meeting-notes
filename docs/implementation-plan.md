# Implementation plan

The work is planned in three scopes. All effort figures are estimates for
one developer working with an AI coding assistant. They are not based on
measured working speed; the prototype is used to check them.

| Scope | What it is | Estimate |
|---|---|---|
| Prototype | The five functions of the brief on one page, run from source | 1 week, 30 to 44 hours |
| Working internal tool | All functions including live recording of online meetings, basic interface, no installer | 32 to 48 days, about 6 to 10 weeks |
| MVP for customers | The above with an accessible interface, hardware check and installer | 49 to 75 days, about 10 to 15 weeks |

The later development stage, a Tauri application with a Rust core, is
described in [tech-stack.md](tech-stack.md) and is not estimated. The
backend is rewritten for it, and it needs Rust skills the author does not
have today.

## Approach

- **Most valuable and least risky first.** Chat over an imported transcript
  needs no audio, so it is built first.
- **Measure, then decide.** Models and retrieval settings are chosen by
  running a fixed question set. Results go into
  [measurements.md](measurements.md).
- **Develop in the VM, measure on Windows.** See
  [development-environment.md](development-environment.md).

## Prototype

Goal: record or import a meeting, transcribe it, summarise it and chat with
it, with every answer citing the transcript, running locally.

| Step | What is built | Done when | Estimate |
|---|---|---|---|
| 1. Test data | A synthetic German transcript with about 20 questions and the passage that answers each; a few public recordings that come with transcripts | Files and a source list are in `data/samples/` | 2-3 h |
| 2. Import | Transcript file into segments (speaker, start, end, text) in SQLite | Tests pass for normal and edge-case files | 3-4 h |
| 3. Retrieval | Chunk, embed and search; both embedding candidates compared | The share of questions with the right passage in the top results is recorded for each model | 5-7 h |
| 4. Chat | Prompt, model call, answer with cited passages, "not found" when nothing fits | The 20 answers are checked by hand against the transcript | 4-6 h |
| 5. Summary | Chunk by chunk, then combined into summary, decisions and action items as JSON | Every statement can be traced to the transcript | 4-6 h |
| 6. Transcription | An audio file into a transcript with faster-whisper | Word error rate against the known transcripts is recorded | 3-5 h |
| 7. Web page | One page: upload a file, record the microphone in the browser, show summary and chat | The core flow works with the keyboard alone, and the design decisions are mapped to the usability principles | 6-9 h |
| 8. Measurement | The pipeline on Windows in CPU-only mode | Speed and memory are recorded for each candidate model | 3-4 h |

Steps 1 to 4 and 8 are the minimum, about 17 to 24 hours. If time runs
short, items are dropped in this order: microphone recording, the web page
(FastAPI's built-in interactive page is used instead), then the summary.

Not in the prototype: recording the other side of an online call, more than
one meeting, hardware check, installer and desktop shell.

Public recordings are used only if their licence allows it. Candidates are
Wikimedia Commons for German speech and the AMI Meeting Corpus for real
meetings in English. Audio files are not committed; the repository holds
the source list and the results.

## Working internal tool and MVP

| Work package | Content | Days |
|---|---|---|
| Foundation | Project structure, settings, data model for several meetings | 3-5 |
| Import | VTT, SRT, plain text and Teams exports | 3-4 |
| Retrieval | Keyword and vector search combined, evaluation set | 5-7 |
| Chat | Cited answers, follow-up questions, "not found" handling | 4-6 |
| Summary | Summary, decisions and action items in a fixed structure | 4-6 |
| Audio capture | Microphone and system sound on Windows, consent prompt, recording indicator | 5-8 |
| Transcription | Background job with progress shown | 4-6 |
| Basic interface | Recording, meeting list, transcript, summary and chat | 4-6 |
| **Working internal tool** | | **32-48** |
| Accessible interface | Raising the interface to WCAG 2.2 level AA | 4-6 |
| Hardware and models | Hardware check at first start, model download, error states | 3-5 |
| Packaging | Installer, first-run setup, user documentation | 5-8 |
| Testing and reserve | End-to-end tests, evaluation runs, fixes | 5-8 |
| **MVP for customers** | | **49-75** |

An audio capture experiment of two to three days runs at the start, so that
a failure there is known early. The range is wide because audio capture on
Windows, a small model's German and packaging are all uncertain.

## Risks

| Risk | Response |
|---|---|
| System sound cannot be captured reliably on Windows | Early experiment; fall back to microphone only or to importing recordings |
| A small model summarises German poorly | Fallback levels in [tech-stack.md](tech-stack.md) |
| Answers take too long on a CPU (measured in the VM: 46 tokens per second reading, 10 writing) | Small prompts, streamed answers, background processing for summaries |
| The embedding model ranks passages unreliably (first check showed very narrow margins) | Compare two models on the question set; keep keyword search alongside |
| Swiss German is transcribed badly | Test with real recordings early; a larger transcription model as an option |
| Estimates are too optimistic | Compare actual against estimated hours in the prototype and adjust the later figures |
