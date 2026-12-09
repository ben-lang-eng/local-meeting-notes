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

## 8 December 2026: retrieval on the sample meeting

### Method

Run with `prototype/scripts/evaluate_retrieval.py` in the development VM
described above. The sample meeting in `data/samples/` was split into
chunks of whole cues up to a word limit, with one cue of overlap. Each of
the 22 answerable questions was asked, and it counts as found at rank n
when one of the first n results contains a cue that answers it.

Three embedding setups were compared at three chunk sizes. The prefixes
tried with `embeddinggemma-2` are a guess based on the first EmbeddingGemma
model and are not confirmed for version 2.

### Results

| Model | Words | Chunks | Rank 1 | Top 3 | Top 5 | Not in top 3 |
|---|---|---|---|---|---|---|
| embeddinggemma-2:270m | 40 | 66 | 17/22 | 20/22 | 20/22 | q01, q22 |
| embeddinggemma-2:270m | 80 | 24 | 16/22 | 20/22 | 21/22 | q20, q22 |
| embeddinggemma-2:270m | 120 | 15 | 14/22 | 18/22 | 21/22 | q07, q10, q20, q22 |
| embeddinggemma-2:270m, guessed prefixes | 40 | 66 | 17/22 | 20/22 | 20/22 | q01, q22 |
| embeddinggemma-2:270m, guessed prefixes | 80 | 24 | 17/22 | 21/22 | 22/22 | q22 |
| embeddinggemma-2:270m, guessed prefixes | 120 | 15 | 16/22 | 18/22 | 20/22 | q07, q10, q20, q22 |
| bge-m3 | 40 | 66 | 19/22 | 20/22 | 21/22 | q01, q22 |
| bge-m3 | 80 | 24 | 17/22 | 20/22 | 21/22 | q13, q22 |
| bge-m3 | 120 | 15 | 15/22 | 19/22 | 22/22 | q13, q16, q22 |

Top scores, to see whether a cut-off could detect questions that the
meeting does not answer:

| Model | Words | Lowest top score, answerable | Highest top score, no answer |
|---|---|---|---|
| embeddinggemma-2:270m | 80 | 0.713 | 0.728 |
| embeddinggemma-2:270m, guessed prefixes | 80 | 0.673 | 0.700 |
| bge-m3 | 80 | 0.487 | 0.532 |

Memory when loaded: 528 MB for `embeddinggemma-2:270m` and 1.2 GB for
`bge-m3`. The whole run took about two minutes.

### Observations

- **The right passage is usually found, but not always first.** It is the
  top result for about three questions in four and among the top three for
  about nine in ten.
- **The two models perform about the same.** `bge-m3` is ahead at rank 1
  with small chunks and level in the top three, at more than twice the
  memory.
- **Smaller chunks rank better.** At 120 words more questions fall out of
  the top three with both models.
- **The English question (q22) is never in the top three,** with either
  model. Asking in another language than the meeting is a weakness.
- **A score cut-off cannot detect unanswerable questions.** For every
  setup, the best score of a question without an answer lies inside the
  range of the answerable ones.

### Limits of this evaluation

- One short, invented and clean transcript. With 15 to 66 chunks, being in
  the top five is a generous target.
- 22 questions, so one question is 4.5 percentage points.
- Questions and transcript were drafted with an AI assistant.

### What changed as a result

- `embeddinggemma-2:270m` is kept as the embedding model, because `bge-m3`
  is not clearly better and needs more memory.
- Chunks of about 80 words, with three to five passed to the chat.
- "Not found" is decided by the language model from the passages, not by a
  score cut-off.
- Keyword search and a longer test transcript are the next things to try
  against the questions that failed.

## 8 December 2026: answers to the sample questions

### Method

Run with `prototype/scripts/evaluate_answers.py` in the development VM.
For each of the 24 questions, the three best passages (chunks of about 80
words, `embeddinggemma-2:270m`) were given to `granite4.2:3b`, which had to
answer from them alone, name the passages it used, and report when they
contain no answer. Thinking mode was off, the temperature 0.2 and the
context 8,192 tokens.

The script checks three things automatically. Whether an answer is correct
was judged by the author, reading each answer against the expected one.

Two runs were made. In the first, the model was told to answer in the
language of the question. In the second, it was told to answer in German,
and the "no answer" message came from the code.

### Automatic checks

| Check | First run | Second run |
|---|---|---|
| Answerable questions reported as found | 21/22 | 21/22 |
| Unanswerable questions reported as not found | 2/2 | 2/2 |
| Answering passage was given to the model | 20/22 | 20/22 |
| Found answers that cite an answering passage | 18/21 | 17/21 |
| Median time per answer | 17 s | 14 s |
| Longest time per answer | 27 s | 23 s |

Another program used the processor during part of the first run, so its
times are less reliable. Granite used 3.1 GB of memory with the context of
8,192 tokens, as predicted on 4 December.

### Review by hand

Verdicts of the author on the 22 answerable questions:

| Verdict | First run | Second run |
|---|---|---|
| Correct, in German | 14 | 19 |
| Correct, but in English | 5 | 0 |
| Incorrect | 3 (q07, q20, q22) | 3 (q07, q20, q22) |

An answer counts as correct when it answers what was asked. The expected
answers in the question file sometimes say more: for q16 they include a
deadline that the question does not ask for.

The two unanswerable questions were refused in both runs, in English in
the first and in German in the second.

### Observations

- **The instruction "answer in the language of the question" was not
  followed reliably.** In the first run, eight of the 23 German questions
  were answered in English. Naming the language outright fixed this for
  all of them.
- **Wrong answers follow from retrieval misses.** For q20 and q22 the
  answering passage was not among the three given to the model. For q20
  the model reported no answer, which is the safe outcome. For q22, the
  English question, it gave the superseded date, and in the first run it
  also invented a year that appears nowhere in the transcript.
- **The model drops and adds details.** For q07 it had the right passages
  and still left out one of the two amounts. Some correct answers
  carry an unrelated extra sentence.
- **The final decision was found.** Asked for the go-live date, the model
  gave 9 February and not one of the two earlier dates.
- **Citations make errors checkable.** In q22 the cited passage does not
  contain the date given, which a reader would see at once.
- **Some correct answers cite a neighbouring passage** and not the one
  that holds the answer, because consecutive chunks overlap.

### Limits of this evaluation

- One short, invented and clean transcript, and 24 questions.
- Questions, expected answers and transcript were drafted with an AI
  assistant. The verdicts are the author's.
- Times are from the VM and are not valid for the target laptop.

### What changed as a result

- The answer language is a setting, named explicitly in the prompt, with
  German as the default.
- The "no answer" message is fixed text from the code.
- Better retrieval is the most valuable next improvement, since both
  retrieval misses led to a wrong or missing answer. Keyword search is the
  first thing to try.

## 8 December 2026: summary of the sample meeting

### Method

Run with `prototype/scripts/evaluate_summary.py` in the development VM.
The sample meeting was split into five sections of up to 350 words.
`granite4.2:3b` took notes on each section as JSON: decisions, action
items and a short summary. The result was compared with the eight
decisions and eight action items listed in the sample data.

Three versions were run. They differ in the instructions and in how the
notes of the sections are brought together:

1. Summary asked for first. A further model call combined the notes of all
   sections and named the section each item came from.
2. Decisions asked for first, with a wider definition of a decision and one
   worked example in the instructions. The program joins the notes, so the
   source of each item is exact. The model only writes the overview.
3. As version 2, without the worked example. This is the version in the
   repository.

### Results

| Measure | Version 1 | Version 2 | Version 3 |
|---|---|---|---|
| Time | 603 s | 400 s | 262 s |
| Decisions produced | 7 | 26 | 13 |
| Expected decisions found | 2 of 8 | 5 of 8 | 3 of 8 |
| Action items produced | 13 | 10 | 0 |
| Expected action items found | about 5 of 8 | about 4 of 8 | 0 of 8 |

The counts of expected items found come from reading the three reports
with the AI assistant. They have not been checked item by item by the
author and are approximate.

### Observations

- **The result changes with the wording of the instructions more than
  with the meeting.** Three versions gave three very different lists.
- **Version 1 left the decisions empty** for four of five sections. The
  model wrote them into the summary sentence. The combining call then
  named sections in sequence, whatever the content, and took almost five
  minutes by itself.
- **Version 2 copied the example.** The instructions showed a sample reply
  about choosing a supplier, and the model reported that choice as a
  decision of the meeting. With the wider definition, most of the 26
  entries were facts and not decisions.
- **Version 3 produced no action items.** Several tasks appear in the
  decisions list. Three of five sections returned no decisions.
- **Tasks are over-assigned in versions 1 and 2.** A person mentioned near
  a topic becomes the owner of a task that nobody was given.
- **The overview text is the usable part.** It reads well in all versions
  but contains single errors, such as a wrong earlier date.
- **Writing is slow.** The model wrote 5 to 7 tokens per second in these
  runs, against 10 on 4 December, while the VM was using swap memory.

### Conclusion

With this model on a processor, answering one question from a few passages
works (see the entry above), and extracting structured decisions and
action items from a whole meeting does not work reliably. More changes to
the instructions would be guesswork. The fallbacks are those listed in
[tech-stack.md](tech-stack.md): a larger model for summarising where the
hardware allows it, and showing the overview with the relevant passages
in place of extracted lists.

### What changed as a result

- The program joins the notes of the sections, so sources are exact.
- The instructions contain no worked example.
- Replies of the language model are limited to 1,024 tokens.
- Tuning of the summary instructions was stopped after three versions.

## 8 December 2026: transcription of test recordings

### Method

Run with `prototype/scripts/evaluate_transcription.py` in the development
VM, on the processor, with faster-whisper 1.2.1 and 8-bit weights. The
language was set to German. Two Whisper models were compared: `small` and
`turbo` (large-v3-turbo).

The test recordings are 40 short clips from each of two public corpora,
fetched with `prototype/scripts/fetch_test_audio.py`:

| Set | Content | Length | Words |
|---|---|---|---|
| Tuda-De | Standard German sentences read aloud by volunteers | 333 s | 664 |
| Swiss Parliaments Corpus | Swiss German speeches from the parliament of the canton of Bern | 276 s | 613 |

The measure is the word error rate: the number of words that have to be
replaced, removed or added to turn the transcribed text into the reference
text, divided by the number of words in the reference. Case and
punctuation are ignored. Speed is the length of the audio divided by the
time taken, without the time to load the model.

### Results

| Model | Set | Word errors | Word error rate | Speed against real time | Clips without error |
|---|---|---|---|---|---|
| small | Tuda-De | 67 of 664 | 10.1% | 2.1x | 12 of 40 |
| turbo | Tuda-De | 41 of 664 | 6.2% | 0.9x | 18 of 40 |
| small | Swiss Parliaments | 242 of 613 | 39.5% | 1.9x | 9 of 40 |
| turbo | Swiss Parliaments | 184 of 613 | 30.0% | 0.8x | 5 of 40 |

The `turbo` model takes 1.5 GB on disk.

### Observations

- **Standard German works.** Most errors on Tuda-De are single words:
  a similar-sounding word, a name, or a compound split differently.
- **Swiss German is much worse, with both models.** About every third
  word differs from the reference with `turbo`.
- **Part of the Swiss German error is not a hearing error.** The
  reference is the official protocol, which is edited Standard German.
  The model writes closer to what was said. "Wie zum Beispiel
  Ergänzungsleistungen" counts as several errors against "wie
  beispielsweise die EL". The rate therefore overstates how wrong the
  text is, by an amount that was not measured.
- **Some errors change the meaning.** A number was heard as 275 in place
  of 175, by both models. Such errors matter more for meeting notes than
  the rate shows.
- **The larger model is slower than real time here.** With `turbo`, an
  hour of meeting would take over an hour in the VM. `small` needs about
  half an hour.

### Limits of this evaluation

- **Short, clean clips.** Each clip is one sentence by one speaker. A
  meeting has several speakers, interruptions, laptop microphones and
  mixed languages. None of that was tested.
- **Small sample.** 40 clips per set, about five minutes each. A few
  clips move the rate by whole percentage points.
- **One dialect region.** All Swiss German clips are from Bern.
- **Speed is from the VM,** with four processor threads and other
  programs running at times. It says little about a Windows laptop.
- **Memory use was not measured.**
- **Speakers are not recognised.** Whisper does not tell speakers apart,
  so the transcript of a recording names nobody.
- **The licence of the Swiss corpus is not stated on its dataset page.**
  A paper by its authors names MIT. The clips are used for measuring only
  and are not in the repository.

### What changed as a result

- The page labels a transcript that comes from a recording, and says that
  words can be wrong, especially in dialect.
- `av` is held below version 19, because faster-whisper 1.2.1 fails with
  it.
- The default model is `turbo`, chosen before these figures were known.
  Whether the gain in accuracy is worth the loss in speed is open until
  both are measured on Windows.
- Swiss German stays the largest open risk of the concept. Fine-tuned
  models for German and Swiss German exist and were not tried.

## 9 December 2026: language model on Windows, processor only

### Machine

| Item | Value |
|---|---|
| Environment | Windows 11, PowerShell, run from source |
| Laptop | Lenovo 82K1 |
| Processor | Intel Core i5-11320H, 4 cores, 8 logical processors |
| Memory | 16 GB (15.8 GiB reported) |
| Graphics card | Hidden from Ollama; see method |
| Model runtime | Ollama 0.40.21 |

This is the laptop that hosts the development VM, so the figures show
what the VM itself costs.

### Method

The steps of "Measuring on Windows" in the README, part 1. Ollama was
started with `CUDA_VISIBLE_DEVICES=-1` and `OLLAMA_VULKAN=0`. After
every run, `ollama ps` showed `100% CPU` for both models.

Setting `CUDA_VISIBLE_DEVICES` alone was not enough on this machine:
the embedding model still ran at `100% GPU`. With `OLLAMA_VULKAN=0`
added, the server log reported `library=cpu` and `total_vram="0 B"`.

### Results

| Measure | VM | Windows |
|---|---|---|
| Reading the prompt | 45.6 tokens/s | 82.5 tokens/s |
| Writing the answer | 10.3 tokens/s | 15.9 tokens/s |
| Granite loaded, context 4,096 | 2.7 GB | 2.7 GB |
| Granite loaded, context 8,192 | 3.1 GB | 3.1 GB |
| Embedding model loaded | 528 MB | 528 MB |
| Median time per answer | 14 s | 9 s |
| Longest time per answer | 23 s | 20 s |
| Summary of the sample meeting | 262 s | 140 s |

Answer evaluation, automatic checks:

| Check | VM, second run | Windows |
|---|---|---|
| Answerable questions reported as found | 21/22 | 21/22 |
| Unanswerable questions reported as not found | 2/2 | 2/2 |
| Answering passage was given to the model | 20/22 | 20/22 |
| Found answers that cite an answering passage | 17/21 | 19/21 |

Retrieval gave the same ranks as on 8 December for
`embeddinggemma-2:270m` without prefixes. With the guessed prefixes at
80 words, rank 1 was 18/22 against 17/22. `bge-m3` was not pulled on
Windows and was skipped.

The summary produced 8 decisions and 0 action items, against 8 and 8
expected.

### Observations

- **Windows is faster than the VM on the same laptop.** Reading is
  about 1.8 times as fast and writing about 1.5 times.
- **Answers arrive in about 9 seconds.** The longest, 20 seconds, was
  the first question, which includes loading the model. The projection
  of 4 December was about 20 seconds before the first word.
- **Memory matches the VM** for both models and both context sizes.
- **The summary still produces no action items.** The number of
  decisions differs from run to run: 13 in the VM, 8 here, and 2 in the
  run on the graphics card below.
- **Hiding the graphics card needs two settings** on this machine.

### Side note: with the graphics card

One set of runs was made by mistake with Ollama's normal server, where
`ollama ps` showed `8%/92% CPU/GPU`. These figures are not valid for
the target and are recorded for comparison only: 63.5 tokens per second
reading, 45.2 writing, a median of 3 seconds per answer and 30 seconds
for the summary.

### Limits of this evaluation

- One laptop, one run of each script.
- The answers have not been checked by hand. Only the automatic checks
  are recorded.
- Whether the 8 decisions are among the 8 expected has not been
  checked.
- Transcription (part 2 of the guide) was not measured.

### What changed as a result

- The risk "answers take too long on a CPU" is smaller than the VM
  figures suggested.
- The README names `OLLAMA_VULKAN=0` in the step that restricts Ollama
  to the processor.

## 9 December 2026: recording with a real microphone on Windows

### Method

Tried by hand in the web page on the Windows laptop described above,
in Chrome, with the built-in microphone and speakers and the `turbo`
model. The "Audio enhancements" of Windows were left on. Each
recording was up to a minute long. The transcripts were read and not
scored, so there is no word error rate.

### Results

| What was recorded | Result |
|---|---|
| The author speaking three sentences | Correct word for word |
| Two music videos with singing | "No speech recognised" |
| A German news programme played on a phone beside the laptop | Complete and readable |
| A German news programme played on the laptop itself | "No speech recognised" |
| The same after echo cancellation was switched off | Complete and readable |
| An Italian video played on the laptop | Transcribed in Italian |
| A Standard German video played on the laptop | Readable, with some errors |

### Observations

- **Recording works with a real microphone.** Until now it had only
  been tried with a simulated one.
- **The browser removed the laptop's own sound.** Echo cancellation
  is on by default and takes out what the device itself plays. A
  video call heard through the speakers would have been recorded as
  silence. Sound from another device was not affected.
- **Asking for the microphone without echo cancellation was enough.**
  No setting in Windows had to be changed.
- **Music is dropped.** The voice detection of the transcriber treats
  singing over instruments as no speech.
- **Near-silence can produce invented words.** One recording that
  held almost no sound came back as "Vielen Dank.", which nobody
  said. The page probably still ran the earlier script at that
  point; this was not confirmed.
- **Italian came out as Italian,** although the language is set to
  German.

### Limits of these checks

- One laptop, one browser, a quiet room and a few short recordings.
- No real video call was recorded, and nobody spoke while the
  speakers played.
- Without echo cancellation the browser also switches noise
  suppression off. Whether that makes the transcript of the user's
  own voice worse was not checked.
- Headphones were not tried. With them the other side of a call does
  not reach the microphone at all.

### What changed as a result

- Recording asks for the microphone with echo cancellation off and
  automatic volume control on.
- Recording the sound of the computer directly stays the reliable
  way to capture a call, as planned for the later stages.

## 9 December 2026: transcription on Windows

### Method

Part 2 of "Measuring on Windows" in the README, on the Windows laptop
described above, with the packages from the lockfile. The same 40
clips per set and the same two models as on 8 December. The Tuda-De
set was run twice.

### Results

| Model | Set | Word error rate, VM | Word error rate, Windows | Speed, VM | Speed, Windows |
|---|---|---|---|---|---|
| small | Tuda-De | 10.1% | 10.5% | 2.1x | 4.0x and 3.8x |
| turbo | Tuda-De | 6.2% | 6.3% | 0.9x | 1.3x and 1.2x |
| small | Swiss Parliaments | 39.5% | 39.2% | 1.9x | 3.4x |
| turbo | Swiss Parliaments | 30.0% | 30.2% | 0.8x | 1.0x |

Speed is the length of the recordings divided by the time taken.

### Observations

- **The word error rates match the VM** to within half a percentage
  point, so the accuracy figures of 8 December hold on Windows.
- **Windows is faster than the VM.** `small` is nearly twice as fast
  and `turbo` about 1.3 to 1.4 times.
- **`turbo` runs at about real time.** An hour of meeting would take
  between 45 minutes and an hour to transcribe. `small` would take
  about a quarter of an hour.
- **`small` is three to four times as fast as `turbo`** and makes
  about two thirds more word errors on Standard German and about a
  third more on Swiss German.

### Limits of this evaluation

- The limits named on 8 December apply: short, clean clips of one
  speaker, 40 per set.
- **Memory use was not noted,** so it remains unmeasured.
- It was not recorded which other programs were running.

### What changed as a result

- Nothing in the code. The figures needed to choose between `small`
  and `turbo` are now available; the choice is not yet made, and
  `turbo` stays the default.
