# Local Meeting Notes

Concept for a laptop application that records meetings, transcribes and
summarises them, and lets the user ask questions about the content. Existing
transcripts can be imported. All processing, including the AI models, runs on
the laptop: no meeting content is sent to a cloud service.

**Status:** concept with a working prototype. The prototype imports a
transcript or transcribes an audio file, answers questions about it with
cited passages, and writes a summary, in a web page or from the command line.
Recording a meeting is not built, and a transcribed recording does not say
who is speaking. What works well and what does not is recorded in
[docs/measurements.md](docs/measurements.md).

## Scope

- Target: Windows office laptop, 16 GB RAM, no dedicated GPU.
- Stack: local Python backend (FastAPI) with a web UI in the browser, Ollama
  for the language and embedding models, faster-whisper for transcription.
- Other platforms are treated as later expansion.

## Contents

- [docs/architecture.md](docs/architecture.md): component diagram.
- [docs/tech-stack.md](docs/tech-stack.md): technology choices, decided and
  proposed.
- [docs/implementation-plan.md](docs/implementation-plan.md): stages, effort
  estimates and risks.
- [docs/measurements.md](docs/measurements.md): what has been measured, on
  which machine and how.
- [docs/ui-principles.md](docs/ui-principles.md): how the page applies the
  usability and accessibility rules, and where it does not yet.
- [docs/development-environment.md](docs/development-environment.md): why
  development happens in a Linux virtual machine.
- `docs/references/`: saved text of the standards the project follows
  (WCAG 2.2, PEP 8, PEP 257).
- `prototype/`: Python prototype of the core flow (import, transcribe,
  summarise, chat).
- `data/samples/`: synthetic sample transcripts and test questions. Real
  meeting content is never committed.

## Running the prototype

The prototype needs Python 3.12 or newer and [Ollama](https://ollama.com)
with two models. The scripts for questions and summaries use no other
packages. The web page and transcription need the packages that
`uv sync --locked` installs from the lockfile.

```bash
ollama pull granite4.2:3b
ollama pull embeddinggemma-2:270m
```

From the `prototype` folder, on Linux or macOS:

```bash
PYTHONPATH=src python scripts/ask.py ../data/samples/kundenportal-meeting.vtt "Wann ist der Go-live?"
PYTHONPATH=src python scripts/summarise.py ../data/samples/kundenportal-meeting.vtt
```

The first call takes over a minute while the models load.

To use the web page:

```bash
uv sync --locked
PYTHONPATH=src uv run python scripts/serve.py
```

Then open http://127.0.0.1:8000 in a browser. The server listens on this
machine only. Meetings are stored in `data/meeting-notes.sqlite`, which git
ignores.

The page imports a transcript (`.vtt`) or an audio file (for example `.mp3`,
`.m4a` or `.wav`, up to 500 MB). An audio file is transcribed in the
background and deleted afterwards; only its text is kept.

Transcription needs a speech model, which is downloaded once. This is the
only step that fetches a model outside Ollama. Afterwards the page and the
scripts transcribe without opening a connection.

```bash
PYTHONPATH=src uv run python scripts/transcribe.py recording.mp3 recording.vtt --download
```

The model is named in `src/meeting_notes/settings.py`. A transcription that
is running is lost when the server stops or the page is reloaded.

| Script | Purpose |
|---|---|
| `scripts/serve.py` | Start the web page |
| `scripts/ask.py` | Ask one question about a transcript file |
| `scripts/summarise.py` | Print overview, decisions and action items of a transcript file |
| `scripts/evaluate_retrieval.py` | Measure how often the right passage is found for the sample questions |
| `scripts/evaluate_answers.py` | Write the answers to the sample questions to a report for checking by hand |
| `scripts/evaluate_summary.py` | Write the summary of the sample meeting to a report for checking by hand |
| `scripts/transcribe.py` | Transcribe an audio file into a `.vtt` transcript |
| `scripts/fetch_test_audio.py` | Download public test recordings with their reference texts |
| `scripts/evaluate_transcription.py` | Measure the word error rate and speed of transcription on test recordings |

To run the tests:

```bash
cd prototype
uv sync --locked
uv run pytest
```

## Measuring on Windows

Development happens in a Linux virtual machine, whose speed says little about
the target hardware. The figures that count are measured on Windows itself,
with Ollama restricted to the processor so that they match an office laptop
without a graphics card.

Nothing is installed from the Python package index for this: the measurement
scripts below use only Python's standard library. Running the web page or
measuring transcription on Windows would need the packages from the lockfile,
and is not part of these steps.

All commands are for PowerShell.

1. **Check Python.** Version 3.12 or newer is needed.

   ```powershell
   py --version
   ```

2. **Get the code.**

   ```powershell
   git clone https://github.com/ben-lang-eng/local-meeting-notes.git
   cd local-meeting-notes\prototype
   ```

3. **Restart Ollama so that it uses the processor only.** Quit Ollama from its
   icon in the system tray first. Then, in a PowerShell window that stays
   open:

   ```powershell
   $env:CUDA_VISIBLE_DEVICES = "-1"
   ollama serve
   ```

4. **In a second PowerShell window, get the models and note the version.**

   ```powershell
   ollama --version
   ollama pull granite4.2:3b
   ollama pull embeddinggemma-2:270m
   ```

5. **Check that the processor is used.** Run one question, then look at the
   loaded models. The `PROCESSOR` column must say `100% CPU`.

   ```powershell
   cd local-meeting-notes\prototype
   $env:PYTHONPATH = "src"
   py scripts\ask.py ..\data\samples\kundenportal-meeting.vtt "Wann ist der Go-live?"
   ollama ps
   ```

   If it shows a share of GPU, the figures are not valid for the target. See
   the note below.

6. **Measure reading and writing speed.** Note `prompt eval rate` and
   `eval rate` from the output.

   ```powershell
   ollama run granite4.2:3b --think=false --verbose "Fasse in zwei Sätzen zusammen: Anna berichtet, dass die Migration der Kundendatenbank zwei Wochen Verspätung hat, weil der Lieferant die Schnittstelle noch nicht geliefert hat. Marco schlägt vor, den Go-live vom 15. Januar auf den 1. Februar zu verschieben. Petra ist einverstanden, verlangt aber bis Freitag einen schriftlichen Zeitplan vom Lieferanten. Marco übernimmt es, den Lieferanten heute noch anzurufen."
   ```

7. **Run the three evaluations.** Close other programs first. The reports are
   written to the `data` folder, which git ignores.

   ```powershell
   py scripts\evaluate_retrieval.py
   py scripts\evaluate_answers.py ..\data\answers-windows.md
   py scripts\evaluate_summary.py ..\data\summary-windows.md
   ollama ps
   ```

8. **Record the results** in [docs/measurements.md](docs/measurements.md):
   the laptop model, processor and memory, the Ollama version, the two rates
   from step 6, the `SIZE` values from `ollama ps`, and the times and counts
   at the top of the two reports.

9. **Return Ollama to normal.** Stop `ollama serve` with Ctrl+C, close that
   window, and start Ollama from the Start menu again.

If `ollama ps` shows GPU use in step 5, hiding the graphics card did not
work on that machine. In that case, create processor-only copies of the two
models and name them in `src\meeting_notes\settings.py` for the measurement:

```powershell
"FROM granite4.2:3b`nPARAMETER num_gpu 0" | Set-Content Modelfile
ollama create granite4.2-cpu -f Modelfile
```

These steps were written in the Linux VM and have not yet been run on
Windows.
