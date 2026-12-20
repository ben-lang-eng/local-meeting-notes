# How the prototype was built

The prototype was built with an AI coding assistant, Claude Code. This
document records how the assistant was used, what the author decided, how
the output was checked, which errors were caught and what was left
unchecked.

The assistant ran inside the development VM, and for the measurements on
Windows in a cloud session without access to the laptop.

## How the AI assistant was used

- **It wrote the first version of nearly everything in the repository:**
  the documents, the diagrams, the code, the tests and the evaluation
  scripts.
- **It researched options** and gave a recommendation with reasons:
  frameworks, language models, embedding models, speech models and test
  recordings.
- **It ran the measurements** in the development VM and drafted the
  entries of the measurements log.
- **On Windows the author ran every command.** The assistant
  had no access to the laptop. It gave the commands, read the output
  the author pasted, and drafted the log entries from it.
- **It did not decide.** Each batch of work was proposed first, with the
  open decisions listed. Nothing was committed before the author had seen
  it and said so.

## What the author decided

| Decision | Against the assistant's first proposal? |
|---|---|
| Windows first, because the intended users work on Windows | No |
| Python for the prototype, because the author does not know Rust | Yes: the assistant recommended Tauri with Rust |
| FastAPI | Yes: the assistant had suggested Django |
| SQLite, from own experience | No |
| Prototype in Python first, rewritten for the product and not wrapped | Yes: the first product diagram kept the Python backend |
| Development in a Linux VM, with Windows only at milestones | Own requirement |
| Usability rules, WCAG 2.2 level AA, PEP 8, PEP 257, docstrings and type hints everywhere | Own requirement |
| `granite4.2:3b` as language model, and not the smaller alternative | Chosen from the options presented |
| Embedding model chosen after measuring two candidates | Chosen from the measurement |
| Answer language set explicitly, after eight German questions were answered in English | Chosen from the options presented |
| An answer counts as correct when it answers what was asked | Own ruling, against the stricter expected answer |
| Summary: stop tuning the instructions after three versions and record the weakness | Agreed with the proposal |
| Test recordings: Tuda-De and the Swiss Parliaments Corpus | Chosen from the candidates |

## How the output was checked

| Check | What it covers | By whom |
|---|---|---|
| Review before every commit | Every document and every batch of code was shown before it was committed | Author |
| Automated tests | 413 tests for the behaviour of the code, written to stated rules (one behaviour per test, no real model, no network) | Written by the assistant; not read by the author |
| Retrieval evaluation | The right passage is among the first three for about 20 of 22 questions | Script; question set written by the assistant |
| Answer evaluation | All answers read against the transcript: 19 of 22 correct | Author, by hand, in the VM |
| Summary evaluation | Three runs compared with the known decisions and action items | Assistant; **not checked item by item by the author** |
| Transcription evaluation | Word error rate on 80 public clips with human reference texts | Script, in the VM and on Windows |
| Measurement on Windows | Speed and memory on the target laptop, processor only, confirmed with `ollama ps` after every run | Run by the author; output read by the assistant |
| Own trials | Questions asked on the command line | Author |
| Style check | Line lengths, docstrings and type hints on every file | Script written by the assistant |
| Page in a browser | Import, question, summary and audio upload tried on the real page | Assistant, in the VM; author on Windows: import, questions, summary and microphone recording |

### Errors of the assistant that were caught

| Error | Caught by |
|---|---|
| Presented Django as settled, when it was only a recommendation | Author |
| Product diagram that kept prototype parts as overhead | Author |
| German questions answered in English | Author, in the hand review |
| Expected answer for one question stricter than the question | Author |
| Summary that invented sources, then copied the worked example from its instructions | Evaluation |
| Effort estimates too low; corrected from 6–8 weeks to 49–75 days by adding up the parts | Assistant, on being asked to revise |
| A parser that did not decode special characters in speaker names | Automated test |
| An unconfirmed guess about the input format of the embedding model | Assistant; left out |
| Two approved commits pushed as one | Assistant; reported and left as it is |
| Windows guide whose setting did not hide the graphics card; the first figures were four times too fast | `ollama ps`, run by the author; figures discarded, guide corrected |
| Statement that a video call is recorded through the speakers, never tried; the browser removed that sound | Author's recording test; fixed |
| A transcript called complete and correct after reading it only | Author, who had heard the recording |

### What was not checked

- **Only the core of the code was read by the author.** On
  10 December the author read the path of a question through the application:
  `settings`, `pipeline`, `chunker`, `retriever`, `meeting_chat`,
  `language_model`, `summariser` and `web_app`. The other modules, the
  page's JavaScript, the scripts and the tests were not read.
- **The answers of the Windows run were not judged by hand.** Only the
  automatic checks were run there.
- **Memory use of transcription was not noted** on Windows.
- **The page's JavaScript has no automated tests.** The fix to the
  recording was tried by hand only.
- **Accessibility is not audited in full,** and no screen reader was used.
- **The sample meeting is synthetic.** No real meeting was used, because
  none may be shared.

## Sources

- **Standards saved in the repository:** WCAG 2.2, PEP 8, PEP 257.
- **Named in the conventions:** Nielsen's usability heuristics, Norman's
  design principles, the Google C++ style guide, the Rust style guide,
  the ZOMBIES test checklist.
- **Model pages** of the language, embedding and speech models
  considered.
- **Course material** on web development, read for the implementation
  steps and not included in the repository.
- **Advice on the development environment** from Lorna McDonald,
  credited in [development-environment.md](development-environment.md).
