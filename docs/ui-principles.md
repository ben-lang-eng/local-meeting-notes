# User interface principles in the prototype

The conventions in [CLAUDE.md](../CLAUDE.md) require the interface to follow
Nielsen's ten usability heuristics, Don Norman's six design principles and
WCAG 2.2 at level AA. This document shows how the prototype's page applies
them, and where it does not yet.

The page is in German, because the target users are in German-speaking
Switzerland. It has one screen: the list of meetings with the import form on
the left, and the selected meeting with questions, summary and transcript on
the right.

## Nielsen's usability heuristics

| Heuristic | How the page applies it |
|---|---|
| 1. Visibility of system status | A status bar says what is happening and how long it usually takes: "Die Antwort wird erstellt. Das dauert etwa 15 bis 40 Sekunden." A running summary or transcription shows the minutes since it started. A running recording is marked with "Aufnahme läuft" and its time, and the status bar says that the microphone is on. Buttons are disabled while their action runs. |
| 2. Match between the system and the real world | Words from the office, not from the technology: "Sitzung", "Transkript", "Entscheidungen", "Pendenzen". Times are shown as in a recording. Nothing mentions models, vectors or chunks. |
| 3. User control and freedom | A summary and the transcription of a recording run in the background, so the user can go on asking questions or change the meeting. A summary can be created again. A recording can be discarded, and then nothing is stored. The browser asks before the page is left while a recording runs. |
| 4. Consistency and standards | Every action is a button of the same style in the same blue, every passage of the transcript opens in the same way, and every passage has the same "Im Transkript anzeigen" button. |
| 5. Error prevention | The file dialog offers only transcripts (`.vtt`) and audio files. A transcript or recording without speech is refused and creates no empty meeting. An empty question is not sent. While a recording runs, nothing can be imported, and while an import runs, nothing can be recorded. |
| 6. Recognition rather than recall | Answers name their sources, which open in place, so the user does not have to search the transcript. Imported meetings are listed with their import time. The question field shows an example. |
| 7. Flexibility and efficiency of use | A question is sent with the Enter key. Links at the top of a meeting jump to its three parts. |
| 8. Aesthetic and minimalist design | One screen, three parts per meeting, no decoration. Sources and consulted passages are closed until opened. |
| 9. Help users recognise, diagnose and recover from errors | Errors are in German, start with "Fehler:", say what is wrong and what to do: "Dieser Dateityp wird nicht unterstützt. Bitte wählen Sie ein Transkript (.vtt) oder eine Tonaufnahme (zum Beispiel .mp3, .m4a oder .wav)." |
| 10. Help and documentation | The start screen explains the three steps. Each form has a hint below its field. The import hint says that a recording is turned into text on this device and how long that takes. |

## Norman's design principles

| Principle | How the page applies it |
|---|---|
| Visibility | Everything that can be done with a meeting is on one screen, without menus. |
| Feedback | Every action is answered at once by the status bar, and its result appears where the user is looking. After an answer arrives, the focus moves to it. |
| Affordance | Buttons look like buttons, links are underlined, and passages that open have the usual triangle. |
| Mapping | A source button jumps to exactly the passage it names and marks all its lines. The meeting list on the left controls what is shown on the right. |
| Constraints | The question form is only shown once a meeting is selected. Buttons are disabled while their action runs, so nothing can be started twice. |
| Consistency | See heuristic 4. |

## Trust in the output

Two decisions follow from what was measured (see
[measurements.md](measurements.md)), and go beyond the general principles.

- **Answers show their evidence.** Each answer lists the passages it is
  based on. When the model named no source, the page says so and shows the
  passages that were consulted. When the meeting has no answer, the page
  says that, and does not guess.
- **The summary is labelled as a draft.** The extraction of decisions and
  action items was unreliable in testing. The page therefore shows a notice
  above every summary that it may be incomplete or wrongly assigned, and
  each entry has a button that shows its place in the transcript.
- **A transcript from a recording says what it is.** Transcription makes
  mistakes, more so with Swiss German, and does not recognise who is
  speaking. The page says so above every such transcript, and shows no
  speaker label where none is known.
- **Recording says what it captures.** The hint at the record button says
  that only the microphone is recorded, and asks the user to inform
  everyone present first. The microphone is released as soon as the
  recording ends.

## WCAG 2.2 level AA

| Criterion | How the page meets it | Checked how |
|---|---|---|
| 1.1.1 Non-text content | The page has no images or icon-only buttons; every control has a text label. | Reading the markup |
| 1.4.1 Use of colour | The selected meeting has a bar and bold text. Errors start with "Fehler:". A marked passage has a bar at its side. | Reading the styles |
| 1.4.3 Contrast | Every pair of text and background colour has a ratio of at least 6.6:1. | Calculated for all 12 pairs |
| 1.4.4 Resize text | All sizes are in `rem` and follow the text size of the browser. | Reading the styles |
| 1.4.10 Reflow | Below 800 pixels the page has one column. | At 375 pixels wide in a browser: no sideways scrolling |
| 1.4.11 Non-text contrast | Field borders have 3.07:1 and the focus ring 5.2:1 or more. | Calculated |
| 2.1.1 Keyboard | Only standard buttons, links, fields and `details` elements are used. | A question was sent with the Enter key; not every path was tried |
| 2.4.1 Bypass blocks | A "Zum Inhalt springen" link is the first element. | Reading the markup |
| 2.4.7 Focus visible | A thick outline in a separate colour on every focused element. | Seen in a browser |
| 2.4.11 Focus not obscured | The status bar stays at the top; targets of jumps keep a distance from it. | Reading the styles |
| 2.5.8 Target size | Buttons and fields are at least 44 pixels high. | Reading the styles |
| 3.1.1 Language of page | The page is marked as German. | Automated test |
| 3.3.1 Error identification | Errors are shown as text in an alert region. | Seen in a browser |
| 3.3.2 Labels or instructions | Every field has a visible label and a hint. | Reading the markup |
| 4.1.3 Status messages | Progress is announced through a status region, errors through an alert region. | Reading the markup |

## What is not yet done or not yet checked

- **No test with a screen reader.** The status and alert regions follow the
  standard, but nobody has listened to the page.
- **No complete keyboard walk-through** and no check at 200% and 400% zoom.
- **Not a full audit.** The table lists the criteria most relevant to this
  page. Level AA has more, and they have not been gone through one by one.
- **Error texts are matched by wording.** The page translates the
  application's English error messages by looking for key words. Error
  codes from the application would be more robust.
- **The summary and a transcription cannot be cancelled** once started.
- **A running transcription is not shown again after the page is
  reloaded.** The transcription continues, and the meeting is in the list
  the next time the page is loaded after it is done, but an error would
  not be seen.
- **Transcription shows the minutes passed, not how much is left.**
- **Recording was not tried with a real microphone.** The development VM
  has none. It was tried with a simulated one, and the missing-microphone
  message with none.
- **A recording is held in the browser until it is ended.** If the
  browser is closed before that, it is lost. A recording cannot be paused.
- **No consent step.** The page reminds the user to inform those present,
  and does not ask for confirmation.
- **No dark colour scheme.**
- **English and German are mixed in one place:** the file field shows the
  browser's own "Choose File" button, which follows the browser language.

## Privacy in the interface

The page loads nothing from other servers: no fonts, scripts or images. A
content security policy in the page forbids it, and an automated test checks
that the page contains no outside address. The header says in plain words
that data and models stay on the device.
