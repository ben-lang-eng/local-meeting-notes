# Local Meeting Notes

Concept for a laptop application that records meetings, transcribes and
summarises them, and lets the user ask questions about the content. Existing
transcripts can be imported. All processing, including the AI models, runs on
the laptop: no meeting content is sent to a cloud service.

**Status:** concept stage. This repository holds the design and its history;
there is no working application yet.

## Scope

- Target: Windows office laptop, 16 GB RAM, no dedicated GPU.
- Stack: local Python backend (FastAPI) with a web UI in the browser, Ollama
  for the language and embedding models.
- Other platforms are treated as later expansion.

## Contents

- [docs/architecture.md](docs/architecture.md): component diagram.
- [docs/tech-stack.md](docs/tech-stack.md): technology choices, decided and
  proposed.
- [docs/implementation-plan.md](docs/implementation-plan.md): stages, effort
  estimates and risks.
- [docs/measurements.md](docs/measurements.md): what has been measured, on
  which machine and how.
- [docs/development-environment.md](docs/development-environment.md): why
  development happens in a Linux virtual machine.
- `docs/references/`: saved text of the standards the project follows
  (WCAG 2.2, PEP 8, PEP 257).
- `prototype/`: Python prototype of the core flow (import, summarise, chat).
- `data/samples/`: synthetic sample transcripts and test questions. Real
  meeting content is never committed.

## Development setup

```bash
cd prototype
uv venv .venv
source .venv/bin/activate
```
