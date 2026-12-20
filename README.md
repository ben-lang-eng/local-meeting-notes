# Local Meeting Notes

Concept for a laptop application that records meetings, transcribes and
summarises them, and lets the user ask questions about the content. Existing
transcripts can be imported. All processing, including the AI models, runs on
the laptop: no meeting content is sent to a cloud service.

**Status:** concept with a working prototype. The prototype imports a
transcript, transcribes an audio file or records the microphone, answers
questions about it with cited passages, and writes a summary, in a web page
or from the command line. The sound of the computer, such as the other
participants of a video call, is not recorded, and a transcribed recording
does not say who is speaking. What works well and what does not is recorded in
[docs/measurements.md](docs/measurements.md).

## About this project

The prototype was built in one week in December 2026, to find out how far a
meeting assistant gets on an ordinary office laptop when nothing may leave
the machine. It is a prototype and not a product: it runs from source, has
no installer, and was measured on one laptop.

Most of the code was written with an AI coding assistant, to the rules in
[CLAUDE.md](CLAUDE.md). The tests and the measurements are the check on its
output; [docs/working-method.md](docs/working-method.md) lists the errors
that were caught and what was left unchecked.

What the repository shows:

- **Question answering from plain parts.** The transcript is cut into
  passages, each passage is turned into a vector, and the question is
  compared against all of them. The three closest passages go to the
  language model, which answers with the passages cited or says that it
  found nothing. Storage is SQLite, without a vector database.
- **Tests that need no model and no network.** 413 tests cover import,
  chunking, retrieval, the web routes and the background jobs with
  stand-ins for the models.
- **Measurements on the target hardware.** Speed, memory and accuracy are
  recorded for the Linux VM and for a Windows laptop restricted to the
  processor, with the method and the weak results beside the good ones.

What would be built next:

- **Keyword search beside the vector search.** The vector search alone
  misses some questions of the sample set.
- **Action items in the summary.** The summary of the sample meeting names
  decisions but no action items.
- **The sound of the computer.** A video call is recorded only as far as it
  is heard through the speakers.
- **A version that needs no installation.** The IT policy of many companies
  does not allow software from a small vendor to be installed. The first
  experiment would run both models inside the browser, with WebAssembly or
  WebGPU, so that nothing is installed and nothing leaves the machine.
  Whether that is fast enough on a laptop without a graphics card has not
  been measured.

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
- [docs/working-method.md](docs/working-method.md): how the AI assistant
  was used, what the author decided, how the output was checked and what
  was left unchecked.
- `docs/references/`: saved text of the standards the project follows
  (WCAG 2.2, PEP 8, PEP 257).
- `prototype/`: Python prototype of the core flow (import, transcribe,
  summarise, chat).
- `data/samples/`: synthetic sample transcripts and test questions. Real
  meeting content is never committed.
- [LICENSE](LICENSE): the MIT licence, which covers the code and the
  documents of this project. The texts in `docs/references/` belong to
  their own authors and keep their own terms.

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

The page can also record a meeting with the microphone of the device and
transcribe it when the recording is ended. The browser asks for permission
to use the microphone the first time. Only the microphone is recorded: voices
from a video call are captured only if they are heard through the speakers.
Recording the sound of the computer itself is part of the later stages in
[docs/implementation-plan.md](docs/implementation-plan.md).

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

The guide has two parts. The first measures the language model and installs
nothing from the Python package index: its scripts use only Python's standard
library. The second measures transcription and needs the packages from the
lockfile. It can be left out.

All commands are for PowerShell.

### Part 1: language model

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
   $env:OLLAMA_VULKAN = "0"
   ollama serve
   ```

   The second setting is needed where Ollama reaches the graphics card
   through Vulkan. The last lines of the server's output must name
   `library=cpu` and `total_vram="0 B"`.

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

### Part 2: transcription

This part installs packages on Windows, which is the exposure described in
[docs/development-environment.md](docs/development-environment.md). The
packages come from the lockfile only, in the versions that already ran in the
VM. It needs Python 3.12 to 3.14, [uv](https://docs.astral.sh/uv/), an
internet connection for steps 10 to 12, and about 3 GB of disk space.

Ollama is not used here and can stay closed. Transcription always runs on the
processor, so nothing has to be set for the graphics card.

10. **Install the packages from the lockfile.** In the `prototype` folder:

    ```powershell
    uv sync --locked --no-dev
    ```

    The command must not change `uv.lock`. If it reports that the lockfile
    is out of date, stop and do not install.

11. **Download the test recordings.** 80 short public clips, about 21 MB,
    from huggingface.co. They are written to `data\audio`, which git
    ignores.

    ```powershell
    $env:PYTHONPATH = "src"
    .venv\Scripts\python.exe scripts\fetch_test_audio.py
    ```

12. **Download the two speech models** by transcribing one clip with each.
    Together they are about 2 GB. This is the last step that uses the
    internet.

    ```powershell
    .venv\Scripts\python.exe scripts\transcribe.py ..\data\audio\tuda-de\clip_001.wav ..\data\clip-small.vtt --model small --download
    .venv\Scripts\python.exe scripts\transcribe.py ..\data\audio\tuda-de\clip_001.wav ..\data\clip-turbo.vtt --model turbo --download
    ```

13. **Measure both models on both sets.** Close other programs first and
    keep the laptop on mains power. In the VM the two runs took about ten
    minutes each.

    ```powershell
    .venv\Scripts\python.exe scripts\evaluate_transcription.py ..\data\audio\tuda-de --report ..\data\transcription-tuda-de-windows.md
    .venv\Scripts\python.exe scripts\evaluate_transcription.py ..\data\audio\swiss-parliament --report ..\data\transcription-swiss-parliament-windows.md
    ```

    While `turbo` runs, note the memory of the `python.exe` process in the
    Task Manager. Memory use was not measured in the VM.

14. **Record the results** in [docs/measurements.md](docs/measurements.md):
    for each model and set the time, the speed against real time and the
    word error rate from the printed table, and the memory noted in step 13.
    The word error rates should be close to those from the VM. The speed is
    the figure that decides between `small` and `turbo`.

15. **Try the web page (optional).** With the packages installed, the page
    runs on Windows as well. It needs Ollama running, with or without the
    graphics card.

    ```powershell
    .venv\Scripts\python.exe scripts\serve.py
    ```

    Then open http://127.0.0.1:8000 and import
    `data\samples\kundenportal-meeting.vtt` or one of the test clips.
    To try recording, choose "Aufnahme starten", allow the microphone, speak
    for a short time and choose "Aufnahme beenden". Recording was only
    tried with a simulated microphone in the VM, which has none.

Both parts were written in the Linux VM and were run on Windows on
9 December 2026.

## Licence

The project is released under the MIT licence, see [LICENSE](LICENSE). The
standards saved in `docs/references/` are not part of it: PEP 8 and PEP 257
are in the public domain, and WCAG 2.2 is copyright of the W3C and is kept
unchanged under the W3C document licence.
