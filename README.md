# Local Meeting Notes

Concept for a laptop application that records meetings, transcribes and
summarises them, and lets the user ask questions about the content. Existing
transcripts can be imported. All processing, including the AI models, runs on
the laptop: no meeting content is sent to a cloud service.

**Status:** concept stage. This repository holds the design and its history;
there is no working application yet.

## Scope

- Target: Windows office laptop, 16 GB RAM, no dedicated GPU.
- Stack: local Python backend with a web UI in the browser, Ollama for the
  language and embedding models.
- Other platforms are treated as later expansion.

## Contents

- [docs/architecture.md](docs/architecture.md): component diagram.

## Development setup

```bash
uv venv .venv
source .venv/bin/activate
```
