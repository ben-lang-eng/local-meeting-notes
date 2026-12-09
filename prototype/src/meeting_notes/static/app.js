/**
 * Behaviour of the meeting notes page.
 *
 * The page talks only to the application on this machine. All text
 * that comes from a transcript or from the model is inserted as text
 * and never as HTML, so nothing in a transcript can change the page.
 */

const SUMMARY_POLL_MILLISECONDS = 3000;
const RECORDING_POLL_MILLISECONDS = 3000;
const TRANSCRIPT_ENDING = ".vtt";
const TIMER_MILLISECONDS = 1000;
const RECORDER_SLICE_MILLISECONDS = 1000;

/** Recording formats in order of preference, with their file ending. */
const RECORDING_FORMATS = [
  ["audio/webm;codecs=opus", ".webm"],
  ["audio/ogg;codecs=opus", ".ogg"],
  ["audio/mp4", ".mp4"],
];

/** German messages for the reasons a microphone cannot be used. */
const MICROPHONE_MESSAGES = {
  NotAllowedError: "Der Zugriff auf das Mikrofon wurde nicht erlaubt. "
    + "Bitte erlauben Sie ihn in den Einstellungen des Browsers und "
    + "versuchen Sie es erneut.",
  NotFoundError: "Es wurde kein Mikrofon gefunden. Bitte schliessen "
    + "Sie ein Mikrofon an und versuchen Sie es erneut.",
  NotReadableError: "Das Mikrofon kann nicht verwendet werden. Bitte "
    + "prüfen Sie, ob ein anderes Programm es belegt.",
};

/** German messages for the errors the application reports. */
const ERROR_MESSAGES = [
  [/not supported/, "Dieser Dateityp wird nicht unterstützt. Bitte "
    + "wählen Sie ein Transkript (.vtt) oder eine Tonaufnahme "
    + "(zum Beispiel .mp3, .m4a oder .wav)."],
  [/recording contains no speech/, "In der Aufnahme wurde keine "
    + "Sprache erkannt. Bitte prüfen Sie, ob Sie die richtige Datei "
    + "gewählt haben."],
  [/could not be transcribed/, "Die Aufnahme konnte nicht gelesen "
    + "werden. Bitte prüfen Sie, ob die Datei eine gültige "
    + "Tonaufnahme ist."],
  [/could not be loaded/, "Das Modell für die Umwandlung von Sprache "
    + "in Text ist auf diesem Gerät nicht installiert."],
  [/larger than 500 MB/, "Die Aufnahme ist grösser als 500 MB."],
  [/file is empty/, "Die Datei ist leer. Bitte wählen Sie eine andere."],
  [/no speech/, "Das Transkript enthält keinen gesprochenen Text. "
    + "Bitte prüfen Sie, ob Sie die richtige Datei gewählt haben."],
  [/WEBVTT header/, "Die Datei ist kein gültiges WebVTT-Transkript."],
  [/Cue (\d+)/, "Das Transkript ist beschädigt (Eintrag $1) und "
    + "konnte nicht importiert werden."],
  [/UTF-8/, "Die Datei ist nicht als UTF-8-Text gespeichert."],
  [/larger than/, "Die Datei ist grösser als 5 MB."],
  [/blank/, "Bitte geben Sie eine Frage ein."],
  [/not reachable|reported an error/, "Das lokale KI-Modell ist nicht "
    + "erreichbar. Bitte prüfen Sie, ob Ollama läuft, und versuchen "
    + "Sie es erneut."],
];

const elements = {
  status: document.getElementById("status"),
  error: document.getElementById("error"),
  uploadForm: document.getElementById("upload-form"),
  uploadFile: document.getElementById("upload-file"),
  uploadButton: document.getElementById("upload-button"),
  recordingProgress: document.getElementById("recording-progress"),
  recordButton: document.getElementById("record-button"),
  discardButton: document.getElementById("discard-button"),
  recordIndicator: document.getElementById("record-indicator"),
  recordTime: document.getElementById("record-time"),
  recorderHint: document.getElementById("recorder-hint"),
  noMeetings: document.getElementById("no-meetings"),
  meetingList: document.getElementById("meeting-list"),
  welcome: document.getElementById("welcome"),
  meeting: document.getElementById("meeting"),
  meetingTitle: document.getElementById("meeting-title"),
  questionForm: document.getElementById("question-form"),
  questionInput: document.getElementById("question-input"),
  questionButton: document.getElementById("question-button"),
  answers: document.getElementById("answers"),
  summaryButton: document.getElementById("summary-button"),
  summaryProgress: document.getElementById("summary-progress"),
  summaryResult: document.getElementById("summary-result"),
  transcriptList: document.getElementById("transcript-list"),
  noSpeakers: document.getElementById("no-speakers"),
};

const state = {
  meetings: [],
  selectedId: null,
  summaryTimer: null,
  summaryStarted: null,
  recorder: null,
  recorderStream: null,
  recorderParts: [],
  recorderStarted: null,
  recorderTimer: null,
  recorderDiscarded: false,
};

/**
 * Create an element with text content.
 *
 * @param {string} tag - name of the element
 * @param {string} [text] - text to put inside
 * @param {string} [className] - class of the element
 * @returns {HTMLElement} the new element
 */
function createElement(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) {
    element.className = className;
  }
  return element;
}

/**
 * Show a progress message, or clear it.
 *
 * @param {string} message - the message, or an empty text
 */
function showStatus(message) {
  elements.status.textContent = message;
}

/**
 * Show an error message, or clear it.
 *
 * @param {string} message - the message, or an empty text
 */
function showError(message) {
  elements.error.textContent = message ? `Fehler: ${message}` : "";
}

/**
 * Translate an error reported by the application into German.
 *
 * @param {string} detail - the reason given by the application
 * @returns {string} a message that says what to do
 */
function translateError(detail) {
  for (const [pattern, message] of ERROR_MESSAGES) {
    const match = pattern.exec(detail);
    if (match) {
      return message.replace("$1", match[1] ?? "");
    }
  }
  return `Unerwarteter Fehler. Technische Angabe: ${detail}`;
}

/**
 * Send a request to the application and return the data of the answer.
 *
 * @param {string} path - path of the request
 * @param {RequestInit} [options] - method and content of the request
 * @returns {Promise<object>} the data the application returned
 * @throws {Error} with a German message if the request fails
 */
async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Die Anwendung ist nicht erreichbar. Bitte prüfen "
      + "Sie, ob sie noch läuft.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(translateError(String(data.detail ?? response.status)));
  }
  return data;
}

/**
 * Format the time of an import for the meeting list.
 *
 * @param {string} isoTime - time as stored by the application
 * @returns {string} date and time in Swiss German form
 */
function formatImportTime(isoTime) {
  return new Date(isoTime).toLocaleString("de-CH", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

/** Load the meetings and show them in the list. */
async function loadMeetings() {
  state.meetings = await request("/api/meetings");
  elements.meetingList.replaceChildren();
  elements.noMeetings.hidden = state.meetings.length > 0;

  for (const meeting of state.meetings) {
    const button = createElement("button", meeting.title);
    button.type = "button";
    button.append(createElement(
      "span", `Importiert am ${formatImportTime(meeting.imported_at)}`,
      "meeting-date"));
    if (meeting.id === state.selectedId) {
      button.setAttribute("aria-current", "true");
    }
    button.addEventListener("click", () => selectMeeting(meeting.id));

    const item = document.createElement("li");
    item.append(button);
    elements.meetingList.append(item);
  }
}

/**
 * Show a meeting: its transcript and the state of its summary.
 *
 * @param {number} meetingId - identifier of the meeting
 */
async function selectMeeting(meetingId) {
  showError("");
  stopSummaryPolling();
  state.selectedId = meetingId;
  const meeting = state.meetings.find((entry) => entry.id === meetingId);

  try {
    const segments = await request(`/api/meetings/${meetingId}/segments`);
    renderTranscript(segments);
    const summary = await request(`/api/meetings/${meetingId}/summary`);
    showSummaryState(summary);
  } catch (error) {
    showError(error.message);
    return;
  }

  elements.meetingTitle.textContent = meeting.title;
  elements.answers.replaceChildren();
  elements.welcome.hidden = true;
  elements.meeting.hidden = false;
  await loadMeetings();
  elements.meetingTitle.focus();
}

/**
 * Show the transcript of a meeting.
 *
 * @param {object[]} segments - the segments of the transcript
 */
function renderTranscript(segments) {
  elements.transcriptList.replaceChildren();
  // A transcript made from a recording names no speakers. A note says
  // so once, in place of "unknown" in front of every line.
  elements.noSpeakers.hidden = segments.some((segment) => segment.speaker);
  for (const segment of segments) {
    const item = document.createElement("li");
    item.id = `cue-${segment.cue}`;
    item.tabIndex = -1;
    item.append(createElement("span", segment.start, "cue-time"));
    if (segment.speaker) {
      item.append(
        createElement("span", `${segment.speaker}: `, "cue-speaker"));
    }
    item.append(createElement("span", segment.text));
    elements.transcriptList.append(item);
  }
}

/**
 * Jump to a passage in the transcript and mark all its cues.
 *
 * @param {number} firstCue - number of the first cue of the passage
 * @param {number} lastCue - number of the last cue of the passage
 */
function showInTranscript(firstCue, lastCue) {
  for (const item of elements.transcriptList.children) {
    const cue = Number(item.id.replace("cue-", ""));
    item.classList.toggle(
      "highlighted", cue >= firstCue && cue <= lastCue);
  }
  const target = document.getElementById(`cue-${firstCue}`);
  if (target) {
    target.scrollIntoView({ block: "start" });
    target.focus({ preventScroll: true });
  }
}

/**
 * Create the display of one passage of the transcript.
 *
 * @param {object} passage - the passage, with times and text
 * @param {string} label - text of the line that opens the passage
 * @returns {HTMLElement} a block that can be opened and closed
 */
function createPassage(passage, label) {
  const details = document.createElement("details");
  details.append(
    createElement("summary", `${label} (${passage.start} – ${passage.end})`),
    createElement("p", passage.text, "passage"));

  const button = createElement("button", "Im Transkript anzeigen");
  button.type = "button";
  button.addEventListener(
    "click", () => showInTranscript(passage.first_cue, passage.last_cue));
  details.append(button);
  return details;
}

/**
 * Show an answer below the question form.
 *
 * @param {object} answer - the answer returned by the application
 */
function renderAnswer(answer) {
  const card = createElement(
    "article", "", answer.found ? "answer" : "answer not-found");
  const heading = createElement("h4", "Antwort");
  heading.tabIndex = -1;
  card.append(
    createElement("p", `Frage: ${answer.question}`, "answer-question"),
    heading,
    createElement("p", answer.text, "answer-text"));

  if (answer.sources_confirmed) {
    card.append(createElement("h4", "Quellen im Transkript"));
    for (const citation of answer.citations) {
      card.append(createPassage(citation, `Quelle ${citation.number}`));
    }
  } else {
    const notice = answer.found
      ? "Hinweis: Das Modell hat keine Quelle genannt. Bitte prüfen "
        + "Sie die Antwort anhand der folgenden Abschnitte."
      : "Diese Abschnitte wurden geprüft:";
    card.append(createElement("p", notice, answer.found ? "notice" : ""));
    for (const passage of answer.consulted) {
      card.append(createPassage(passage, `Abschnitt ${passage.number}`));
    }
  }

  elements.answers.prepend(card);
  heading.focus();
}

/** Send the question in the form and show the answer. */
async function askQuestion(event) {
  event.preventDefault();
  const question = elements.questionInput.value.trim();
  if (!question) {
    showError("Bitte geben Sie eine Frage ein.");
    elements.questionInput.focus();
    return;
  }

  showError("");
  showStatus("Die Antwort wird erstellt. Das dauert etwa 15 bis 40 "
    + "Sekunden.");
  elements.questionButton.disabled = true;
  try {
    const answer = await request(
      `/api/meetings/${state.selectedId}/questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
    renderAnswer(answer);
    elements.questionInput.value = "";
    showStatus("Die Antwort ist da.");
  } catch (error) {
    showStatus("");
    showError(error.message);
  } finally {
    elements.questionButton.disabled = false;
  }
}

/**
 * Wait for a number of milliseconds.
 *
 * @param {number} milliseconds - how long to wait
 * @returns {Promise<void>} a promise that is fulfilled afterwards
 */
function pause(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

/**
 * Upload a transcript file and return the new meeting.
 *
 * @param {FormData} content - the form content with the file
 * @returns {Promise<object>} the imported meeting
 */
async function importTranscript(content) {
  showStatus("Das Transkript wird importiert und für Fragen "
    + "vorbereitet. Das dauert etwa 10 bis 30 Sekunden.");
  return request("/api/meetings", { method: "POST", body: content });
}

/**
 * Upload a recording, wait for its transcription and return the meeting.
 *
 * @param {FormData} content - the form content with the file
 * @returns {Promise<object>} the meeting made from the recording
 * @throws {Error} with a German message if the transcription fails
 */
async function importRecording(content) {
  showStatus("Die Aufnahme wird hochgeladen.");
  let job = await request(
    "/api/recordings", { method: "POST", body: content });
  showStatus("Die Aufnahme wird in Text umgewandelt. Sie können in "
    + "dieser Zeit mit anderen Sitzungen weiterarbeiten.");

  const started = Date.now();
  elements.recordingProgress.hidden = false;
  try {
    while (job.status === "running") {
      const minutes = Math.floor((Date.now() - started) / 60000);
      elements.recordingProgress.textContent =
        `Umwandlung läuft … (seit ${minutes} Min.)`;
      await pause(RECORDING_POLL_MILLISECONDS);
      job = await request(`/api/recordings/${job.id}`);
    }
  } finally {
    elements.recordingProgress.hidden = true;
  }
  if (job.status === "failed") {
    throw new Error(translateError(job.error ?? ""));
  }
  return job.meeting;
}

/**
 * Import a transcript or recording and show the new meeting.
 *
 * Importing and recording are blocked until the import has ended, so
 * that only one of them runs at a time.
 *
 * @param {File} file - the transcript or recording
 */
async function importFile(file) {
  showError("");
  elements.uploadButton.disabled = true;
  elements.recordButton.disabled = true;
  const content = new FormData();
  content.append("file", file);
  const isTranscript = file.name.toLowerCase().endsWith(TRANSCRIPT_ENDING);
  try {
    const meeting = isTranscript
      ? await importTranscript(content)
      : await importRecording(content);
    elements.uploadForm.reset();
    await loadMeetings();
    await selectMeeting(meeting.id);
    showStatus(`«${meeting.title}» wurde importiert.`);
  } catch (error) {
    showStatus("");
    showError(error.message);
    await loadMeetings().catch(() => {});
  } finally {
    elements.uploadButton.disabled = false;
    elements.recordButton.disabled = false;
  }
}

/** Import the file chosen in the form. */
async function uploadFile(event) {
  event.preventDefault();
  const file = elements.uploadFile.files[0];
  if (!file) {
    showError("Bitte wählen Sie zuerst eine Datei.");
    elements.uploadFile.focus();
    return;
  }
  await importFile(file);
}

/**
 * Write a number with two digits.
 *
 * @param {number} value - a number from 0 to 99
 * @returns {string} the number, with a leading zero if needed
 */
function twoDigits(value) {
  return String(value).padStart(2, "0");
}

/**
 * Return the name for a recording that starts at the given time.
 *
 * The name becomes the title of the meeting. It contains no
 * characters that are forbidden in file names.
 *
 * @param {Date} started - when the recording started
 * @param {string} ending - file ending of the recording format
 * @returns {string} for example "Aufnahme 2026-12-11 11.00.webm"
 */
function recordingFileName(started, ending) {
  const day = [
    started.getFullYear(),
    twoDigits(started.getMonth() + 1),
    twoDigits(started.getDate()),
  ].join("-");
  const time = `${twoDigits(started.getHours())}.`
    + twoDigits(started.getMinutes());
  return `Aufnahme ${day} ${time}${ending}`;
}

/**
 * Return the recording format this browser supports.
 *
 * @returns {string[]} the format and its file ending; the format is
 *   empty if the browser has to choose it
 */
function chooseRecordingFormat() {
  const supported = RECORDING_FORMATS.find(
    ([format]) => MediaRecorder.isTypeSupported(format));
  return supported ?? ["", ".webm"];
}

/** Show how long the recording has been running. */
function showRecordingTime() {
  const seconds = Math.floor((Date.now() - state.recorderStarted) / 1000);
  elements.recordTime.textContent =
    `${twoDigits(Math.floor(seconds / 60))}:${twoDigits(seconds % 60)}`;
}

/**
 * Show whether a recording is running.
 *
 * @param {boolean} running - true while the microphone is recorded
 */
function showRecorderState(running) {
  elements.recordButton.textContent =
    running ? "Aufnahme beenden" : "Aufnahme starten";
  elements.discardButton.hidden = !running;
  elements.recordIndicator.hidden = !running;
  elements.uploadButton.disabled = running;
}

/**
 * What is asked of the microphone.
 *
 * Echo cancellation is switched off, because it removes the sound
 * of the device's own speakers, which are the voices of a video call.
 * Chrome then switches the volume control off as well, so it is asked
 * for by name to keep quiet voices audible.
 */
const MICROPHONE_CONSTRAINTS = {
  audio: { echoCancellation: false, autoGainControl: true },
};

/** Start recording the microphone. */
async function startRecording() {
  showError("");
  showStatus("");
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia(
      MICROPHONE_CONSTRAINTS);
  } catch (error) {
    showError(MICROPHONE_MESSAGES[error.name]
      ?? `Die Aufnahme konnte nicht gestartet werden (${error.name}).`);
    return;
  }

  const [format, ending] = chooseRecordingFormat();
  let recorder;
  try {
    recorder = new MediaRecorder(
      stream, format ? { mimeType: format } : {});
    recorder.start(RECORDER_SLICE_MILLISECONDS);
  } catch (error) {
    // Nothing is recorded, so the microphone is released again.
    stream.getTracks().forEach((track) => track.stop());
    showError(
      `Die Aufnahme konnte nicht gestartet werden (${error.name}).`);
    return;
  }
  state.recorder = recorder;
  state.recorderStream = stream;
  state.recorderParts = [];
  state.recorderStarted = Date.now();
  state.recorderDiscarded = false;
  recorder.addEventListener("dataavailable", (event) => {
    state.recorderParts.push(event.data);
  });
  recorder.addEventListener(
    "stop", () => finishRecording(format, ending), { once: true });

  showRecordingTime();
  state.recorderTimer = setInterval(showRecordingTime, TIMER_MILLISECONDS);
  showRecorderState(true);
  showStatus("Die Aufnahme läuft. Das Mikrofon ist eingeschaltet.");
}

/**
 * Switch the microphone off and import what was recorded.
 *
 * Runs when the recorder has stopped, whether the recording was
 * ended or discarded.
 *
 * @param {string} format - format of the recording
 * @param {string} ending - file ending of that format
 */
async function finishRecording(format, ending) {
  clearInterval(state.recorderTimer);
  // Stopping the tracks releases the microphone, so the browser no
  // longer shows that it is in use.
  state.recorderStream.getTracks().forEach((track) => track.stop());
  const parts = state.recorderParts;
  const started = new Date(state.recorderStarted);
  state.recorder = null;
  state.recorderStream = null;
  state.recorderParts = [];
  showRecorderState(false);
  elements.recordButton.focus();

  if (state.recorderDiscarded) {
    showStatus("Die Aufnahme wurde verworfen. Es wurde nichts "
      + "gespeichert.");
    return;
  }
  const recording = new Blob(parts, { type: format || parts[0]?.type });
  if (recording.size === 0) {
    showStatus("");
    showError("Es wurde nichts aufgenommen. Bitte versuchen Sie es "
      + "erneut.");
    return;
  }
  await importFile(new File(
    [recording], recordingFileName(started, ending),
    { type: recording.type }));
}

/** Start a recording, or end the running one and import it. */
async function toggleRecording() {
  if (state.recorder) {
    state.recorder.stop();
  } else {
    await startRecording();
  }
}

/** End the running recording without keeping it. */
function discardRecording() {
  if (state.recorder) {
    state.recorderDiscarded = true;
    state.recorder.stop();
  }
}

/**
 * Ask before the page is left while a recording is running.
 *
 * @param {BeforeUnloadEvent} event - the event of leaving the page
 */
function warnBeforeLeaving(event) {
  if (state.recorder) {
    event.preventDefault();
  }
}

/** Offer recording only where the browser can record. */
function setUpRecorder() {
  if (navigator.mediaDevices?.getUserMedia && window.MediaRecorder) {
    elements.recordButton.addEventListener("click", toggleRecording);
    elements.discardButton.addEventListener("click", discardRecording);
    window.addEventListener("beforeunload", warnBeforeLeaving);
    return;
  }
  elements.recordButton.hidden = true;
  elements.recorderHint.textContent =
    "Dieser Browser kann das Mikrofon nicht aufnehmen. Sie können "
    + "eine Aufnahme aus einem anderen Programm importieren.";
}

/**
 * Create a list of decisions or action items with their sources.
 *
 * @param {object[]} entries - the entries to list
 * @param {function(object): string} describe - text of one entry
 * @returns {HTMLElement} the list, or a note that there are none
 */
function createDraftList(entries, describe) {
  if (entries.length === 0) {
    return createElement("p", "Keine gefunden.", "hint");
  }
  const list = createElement("ul", "", "draft-list");
  for (const entry of entries) {
    const item = createElement("li", describe(entry));
    for (const source of entry.sources) {
      const button = createElement(
        "button", `Stelle ${source.start} anzeigen`);
      button.type = "button";
      button.addEventListener(
        "click",
        () => showInTranscript(source.first_cue, source.last_cue));
      item.append(document.createElement("br"), button);
    }
    list.append(item);
  }
  return list;
}

/**
 * Show a finished summary.
 *
 * @param {object} summary - overview, decisions and action items
 */
function renderSummary(summary) {
  elements.summaryResult.replaceChildren(
    createElement("p", "Hinweis: Automatisch erstellter Entwurf. "
      + "Entscheidungen und Pendenzen können unvollständig oder "
      + "falsch zugeordnet sein. Bitte prüfen Sie sie anhand des "
      + "Transkripts.", "notice"),
    createElement("h4", "Überblick"),
    createElement("p", summary.text),
    createElement("h4", "Entscheidungen"),
    createDraftList(summary.decisions, (decision) => decision.text),
    createElement("h4", "Pendenzen"),
    createDraftList(summary.action_items, (item) => {
      const owner = item.owner ?? "Niemand genannt";
      const due = item.due ? ` (bis ${item.due})` : "";
      return `${owner}: ${item.task}${due}`;
    }));
}

/** Stop asking for the state of the summary. */
function stopSummaryPolling() {
  clearInterval(state.summaryTimer);
  state.summaryTimer = null;
}

/**
 * Show the state of the summary and keep asking while it is running.
 *
 * @param {object} job - state of the summary from the application
 */
function showSummaryState(job) {
  elements.summaryButton.disabled = job.status === "running";
  elements.summaryProgress.hidden = job.status !== "running";

  if (job.status === "running") {
    state.summaryStarted ??= Date.now();
    const minutes = Math.floor((Date.now() - state.summaryStarted) / 60000);
    elements.summaryProgress.textContent =
      `Die Zusammenfassung wird erstellt … (seit ${minutes} Min.)`;
    state.summaryTimer ??= setInterval(
      pollSummary, SUMMARY_POLL_MILLISECONDS);
    return;
  }

  stopSummaryPolling();
  state.summaryStarted = null;
  if (job.status === "done") {
    renderSummary(job.summary);
    elements.summaryButton.textContent = "Zusammenfassung neu erstellen";
  } else if (job.status === "failed") {
    elements.summaryResult.replaceChildren();
    showError(translateError(job.error ?? ""));
  } else {
    elements.summaryResult.replaceChildren();
    elements.summaryButton.textContent = "Zusammenfassung erstellen";
  }
}

/** Ask for the state of the summary once. */
async function pollSummary() {
  const meetingId = state.selectedId;
  try {
    const job = await request(`/api/meetings/${meetingId}/summary`);
    if (meetingId !== state.selectedId) {
      return;
    }
    const wasRunning = !elements.summaryProgress.hidden;
    showSummaryState(job);
    if (wasRunning && job.status === "done") {
      showStatus("Die Zusammenfassung ist fertig.");
    }
  } catch (error) {
    stopSummaryPolling();
    showError(error.message);
  }
}

/** Start the summary of the selected meeting. */
async function startSummary() {
  showError("");
  try {
    const job = await request(
      `/api/meetings/${state.selectedId}/summary`, { method: "POST" });
    showStatus("Die Zusammenfassung wurde gestartet.");
    showSummaryState(job);
  } catch (error) {
    showError(error.message);
  }
}

elements.uploadForm.addEventListener("submit", uploadFile);
elements.questionForm.addEventListener("submit", askQuestion);
elements.summaryButton.addEventListener("click", startSummary);
setUpRecorder();
loadMeetings().catch((error) => showError(error.message));
