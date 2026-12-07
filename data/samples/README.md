# Sample data

Test data for the prototype. Everything here is invented: the company, the
people, the supplier and the meeting do not exist. No real meeting content
is ever stored in this folder.

## Files

| File | Content |
|---|---|
| `kundenportal-meeting.vtt` | A project meeting in German as a WebVTT transcript: 122 cues, 5 speakers, about 1,440 words and 10.5 minutes |
| `kundenportal-questions.json` | 24 questions with expected answers, plus the decisions and action items of the meeting |

## The meeting

A Swiss fiduciary firm discusses the launch of a customer portal with its
software supplier. The story is set on 2 December 2025, so that weekdays in
the text are correct (for example, 9 February 2026 is a Monday).

The transcript uses the format of a Microsoft Teams export, with one cue per
speaker turn and the speaker in a `<v Name>` tag.

It is written to resemble speech and automatic transcription:

- Filler words, interruptions and short acknowledgements.
- Swiss usage and spelling: "ss" instead of "ß", and words such as
  "Natel", "Traktanden", "gäll" and "merci".
- Three deliberate transcription errors: "Go Life" for "Go-live" (cue 64),
  "zwei Faktor Authentifizierung" (cue 72) and "Alp Sec" for "Alpsec"
  (cue 33).
- A decision that changes during the meeting: the go-live date is first
  15 January, then proposed as 1 February, and finally set to 9 February.
- A closing recap (cue 117) that repeats several facts.
- An unrelated topic, the Christmas dinner (cue 114).

## The questions

Each question lists the cue numbers of the passages that answer it. A
retrieval result counts as correct when it contains at least one of them.
Referring to cues keeps the questions valid whatever chunk size is used.

| Type | Count | What it tests |
|---|---|---|
| `fact`, `number`, `date` | 9 | Plain lookups |
| `person_and_date` | 2 | Who does what by when |
| `two_passages` | 2 | The answer is spread over two cues |
| `rare_name` | 2 | A name that appears once |
| `paraphrase` | 2 | The question uses different words from the transcript |
| `transcription_error` | 2 | The passage contains a deliberate error |
| `changed_decision`, `superseded` | 2 | The final date against an earlier proposal |
| `cross_language` | 1 | An English question about German text |
| `no_answer` | 2 | The meeting does not contain the answer |

The `decisions` and `action_items` lists are the reference for checking
summaries.

## Limits

- The text was drafted with an AI assistant. It is cleaner and more orderly
  than a real meeting, so results on it will look better than on real
  recordings.
- It is shorter than a typical meeting.
- There is no Swiss German dialect, only Standard German with Swiss usage.
