# Measurements

A log of what has been measured, on which machine and how. Figures from the
development VM show whether an approach is workable. They are not valid for
the target hardware; those figures come from runs on Windows itself.

## 4 December 2026: first model checks in the development VM

### Machine

| Item | Value |
|---|---|
| Environment | Ubuntu 26.04 virtual machine under Hyper-V on a Windows 11 laptop |
| Processor | Intel Core i5-11320H; the VM has 4 logical processors |
| Memory | Dynamic, up to 10 GB |
| Graphics card | None available in the VM; models run on the processor only |
| Model runtime | Ollama 0.40.20 |

### Language model: granite4.2:3b

Default 4-bit file, default context of 4,096 tokens, read with `ollama ps`
and `ollama run --verbose`.

| Measure | Value |
|---|---|
| Size on disk | 2.2 GB |
| Memory when loaded | 2.7 GB (calculated beforehand: about 2.5 GB) |
| Reading the prompt | 45.6 tokens per second |
| Writing the answer | 10.3 tokens per second |
| One summary, 129 tokens in and 102 out | 12.5 seconds, model already loaded |

Test input: a four-sentence invented German meeting passage with a delay, a
proposed new date, a condition and an action item. The instruction was to
summarise it in two sentences.

Observations:

- **Faithful.** All facts in the summary were correct (cause, two-week
  delay, both dates, the Friday deadline, who does what) and nothing was
  invented. The German was natural.
- **Format not followed.** It wrote three sentences when asked for two.
  Where the format matters, the application uses JSON output and does not
  rely on wording.
- **Thinking mode is costly.** With thinking on, which is the default, a
  one-sentence task produced about 450 words of reasoning that repeated
  itself, in English, before a correct one-sentence answer. With thinking
  off the answer came directly. Thinking mode did not change memory use.
- **The first test prompt was a poor test.** It asked for a one-sentence
  summary of a single sentence, which left nothing to summarise.

### Embedding model: embeddinggemma-2:270m

Called through Ollama's local API from a short script.

| Measure | Value |
|---|---|
| Size on disk | 303 MB |
| Memory when loaded | 528 MB |
| Vector size | 768 |
| Five short sentences | 0.2 seconds once loaded, 1.6 seconds on first use |

Similarity between four questions and three German passages. A higher score
means more similar; the highest in each row is the passage the model would
pick.

| Question | Go-live passage | Migration passage | Unrelated passage |
|---|---|---|---|
| Wann soll das System neu in Betrieb gehen? | **0.722** | 0.718 | 0.655 |
| Auf welches Datum wurde der Starttermin verlegt? | **0.756** | 0.727 | 0.655 |
| Was gibt es zu essen? | 0.650 | 0.629 | **0.683** |
| When will the system go live? | **0.665** | 0.663 | 0.595 |

Observations:

- **The best match was right in four of four,** including an English
  question against German text.
- **The margins are very small.** The right passage won by as little as
  0.002, and an unrelated passage still scored about 0.65.
- **Consequence:** ranking may be unreliable on real transcripts, and a
  fixed score for "not found" will be hard to set. This is a reason to
  compare against `bge-m3` on the full question set and to keep keyword
  search alongside vector search.

### Both models together

Granite and the embedding model loaded at the same time used about 3.2 GB.

### Projections from these figures

These are calculated from the rates above and have not been measured.

| Task | Input | Estimated time |
|---|---|---|
| Chat answer from five chunks | about 1,700 tokens | about 37 seconds before the first word |
| Chat answer from three smaller chunks | about 900 tokens | about 20 seconds before the first word |
| Summary of a one-hour meeting | about 15,000 tokens | about 9 minutes |
| Granite with an 8,192-token context | | about 3.0 to 3.1 GB of memory |

### Limits of these checks

- One short passage for the language model, and three passages with four
  questions for the embedding model. This is a first check, not an
  evaluation.
- The VM shares the processor with Windows, so speeds on the target laptop
  will differ.
- All test text was written for the purpose and is clean. Real transcripts
  contain errors, crosstalk and Swiss German.

### What changed as a result

- Thinking mode is confirmed as off by default in the application.
- The context length is set explicitly; Ollama's default is 4,096 tokens.
- Chat prompts are kept small, because reading speed limits how much
  context can be sent.
- The embedding model is not yet chosen.
