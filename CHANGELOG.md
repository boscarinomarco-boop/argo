# Changelog

## 0.24.5

- Bypass `SpeechQueue` for assistant TTS playback and call the configured speaker synchronously.
- Keep one complete assistant response -> one `/v1/tts` WAV -> one `afplay` process.
- Attach keyboard and voice barge-in directly to `VoiceService.stop_speaking()` during playback.
- Reopen the microphone only after direct WAV playback has completed or been interrupted.

## 0.24.4

- Switch Qwen3-TTS playback from raw PCM streaming to one complete WAV request per assistant response.
- Play neural speech with macOS `afplay` for gap-free punctuation and intact first phonemes.
- Strip leading assistant-role and basic Markdown artifacts before TTS synthesis.
- Keep Qwen server lifecycle management and cancellable playback for barge-in.

## 0.24.3

- Generate one Qwen3-TTS utterance per complete assistant response instead of one utterance per sentence.
- Preserve LLM text streaming in the terminal while deferring neural speech until the response is complete.
- Keep one persistent ffplay/CoreAudio output and a one-time audio preroll to avoid clipping the first phoneme.
- Preserve keyboard and voice barge-in cancellation during playback.
- Revert `streaming.py` to the previously validated stable implementation because sentence segmentation is no longer used for neural TTS.

## 0.24.2

- Keep one ffplay process alive across all Qwen TTS segments instead of restarting it at punctuation.
- Prime the persistent audio output once to avoid clipping the first phoneme.
- Aggregate short streamed sentences before TTS while preserving low first-audio latency.
- Drain buffered PCM before reopening the microphone.
- Keep barge-in cancellation compatible with the persistent player.
- Use `-ch_layout mono` for ffplay compatibility.

## 0.24.1

- Fix del lifecycle del server Qwen3-TTS: readiness HTTP reale e warm-up prima del primo TTS.
- Timeout di startup esteso a 120 secondi.
- Log persistente Qwen in `~/.local/share/argo/logs/qwen3-tts.log`.
- Diagnostica ffplay/HTTP esplicita in caso di errore.
- Shutdown pulito del server Qwen avviato da ARGO.

## 0.22.0

- Added optional always-on voice mode gated by a configurable wake word.
- Added text-based WakeWordGate using the existing VAD + Whisper pipeline.
- Commands can be spoken in the same utterance as the wake word (for example, “ARGO, che ore sono?”).
- Saying only the wake word optionally produces a short acknowledgement and opens a second hands-free capture.
- Always-on mode automatically uses VAD/hands-free recording.
- Existing hands-free, keyboard interrupt and voice barge-in modes remain available.

## 0.21.1

- Fix Ruff B023 in voice barge-in by moving queue binding into a dedicated controller.
- Preserve automatic voice interruption behavior without loop closures.

## 0.21.0

- Experimental automatic voice barge-in while ARGO is speaking.
- Configurable microphone threshold, minimum speech duration, and grace period.
- Voice barge-in starts only when TTS actually starts and requires an observed silence boundary before arming.
- Keyboard interruption remains available as a safe fallback.
- Includes the Ruff B023 closure fix from the validated v0.20 working tree.

## 0.18.0

- Warm up the configured Ollama model when the daemon starts.
- Keep the model resident through configurable Ollama `keep_alive`.
- Report native Ollama load, prompt-evaluation and generation durations.
- Report prompt preparation time, message count, character count, memories and knowledge hits.
- Add editable prompt-size limits to `settings.toml`.
- Reduce default prompt history/memory/document limits to improve voice latency.

## 0.17.0

- Stream Ollama responses through the local daemon and CLI.
- Split streamed text into sentence-sized speech segments.
- Speak segments on a background queue while the LLM continues generating.
- Add time-to-first-token, first-sentence and first-audio latency metrics.
- Keep streamed responses persisted as one complete assistant message.
- Use concise voice-mode instructions to reduce unnecessarily long spoken replies.

## 0.14.2

- Prefer the faster local Whisper tiny model when available.
- Add persistent voice device and VAD defaults through ARGO environment settings.
- Report recording, transcription, model-response and speech timings.
- Reduce the default trailing-silence delay from 1.2s to 0.6s.

## 0.14.1

- Add hands-free voice recording with ffmpeg silence detection.
- Keep the daemon single-threaded for SQLite safety.
- Add configurable silence and utterance limits.

# Changelog

## v0.12.0 — Agent Execution Loop

- Added `argo goal plan`, `argo goal run` and `argo goal history`.
- Added model-guided JSON planning with bounded step count.
- Added typed agent tools and registry.
- Added SQLite execution history and failure tracking.
- Added approval enforcement for sensitive steps.
- Registered initial read-only productivity tools.

Tutte le modifiche significative di ARGO vengono documentate in questo file.

Il progetto usa versionamento semantico per le milestone stabili.

---

## [Unreleased]

### Planned

- Agent Execution Loop v0.12.

---

## [0.11.0] — Personal Productivity

### Added

- task locali persistenti con priorità, scadenza e completamento;
- comandi `argo task add`, `list`, `done` e `remove`;
- note locali con comandi `argo note add`, `list`, `show` e `remove`;
- agenda giornaliera con orari opzionali e comandi dedicati;
- riepilogo `argo today` e pianificazione `argo plan-day`;
- esportazione giornaliera o completa in Markdown e PDF;
- tabelle e indici SQLite per task, note e agenda;
- test unitari per repository, riepilogo ed export.

### Changed

- composition root estesa con `ProductivityService`;
- versione del package aggiornata a `0.11.0`.

---

## [0.10.2] — Memory CLI

### Added

- comando `argo remember TEXT` con categoria esplicita;
- comando `argo recall QUERY` con ranking e limite configurabile;
- comando `argo memories` con filtro per categoria;
- comando `argo forget ID` con conferma o opzione `--yes`;
- comando `argo profile` per ispezionare il profilo semantico;
- accesso a `MemoryService` e `MemoryRetriever` dalla composition root;
- estrazione delle memorie senza persistenza per il consolidamento controllato.

### Changed

- la chat consolida le memorie alla chiusura della sessione;
- identità, posizione, relazioni e inferenze a bassa confidenza richiedono conferma;
- `ChatService.send_message()` consente di disattivare l'apprendimento immediato;
- versione del package aggiornata a `0.10.2`.

---

## [0.10.1] — Knowledge CLI

### Added

- comando `argo ingest FILE`;
- comando `argo ingest DIRECTORY` con scansione ricorsiva opzionale;
- report batch con importati, duplicati, errori e file ignorati;
- prosecuzione del batch quando un documento non può essere analizzato;
- comando `argo search QUERY` con origine, pagina e score;
- comando `argo summarize FILE` tramite il modello Ollama configurato;
- accesso al `KnowledgeService` dalla composition root;
- test per ingestione ricorsiva, non ricorsiva e resilienza agli errori.

### Fixed

- controllo stato Ollama compatibile con Ruff e con i fake client dei test;
- test del KnowledgeService resi indipendenti da un server Ollama attivo.

### Changed

- versione del package aggiornata a `0.10.1`;
- suite aggiornata a 182 test.

---

## [0.10.0] — Interactive CLI MVP

### Added

- composition root unica in `argo.application`;
- comando `argo chat`;
- comando `argo ask`;
- sessioni persistenti multi-turn;
- comandi `/help`, `/status`, `/clear` e `/exit`;
- scelta di modello, host Ollama e database da CLI;
- verifica disponibilità di Ollama e del modello selezionato;
- gestione user-friendly degli errori e dell'uscita da terminale.

### Changed

- versione del package aggiornata a `0.10.0`;
- compatibilità Python limitata a `>=3.13,<3.15` per una risoluzione ripetibile.


---

## [0.9.0] — Cognitive Kernel

### Added

- `CognitiveKernel`;
- port e adapter;
- event bus sincrono;
- eventi immutabili e correlati;
- lifecycle dei componenti;
- rollback in caso di errore durante l'avvio;
- metriche di esecuzione;
- pipeline del kernel;
- adapter deterministici;
- documentazione architetturale;
- ADR del Cognitive Kernel;
- test dedicati.

### Fixed

- collisione Pytest tra file test con lo stesso basename;
- installazione dei documenti `docs/architecture`, `docs/adr` e `docs/releases`.

---

## [0.8.0] — Cognitive Memory Engine

### Added

- memoria episodica;
- memoria semantica;
- memoria procedurale;
- profilo utente;
- working memory;
- reflection memory;
- repository SQLite;
- servizio di memoria;
- retrieval pesato;
- consolidamento rule-based;
- adapter per il runtime;
- test dedicati.

### Fixed

- deduplicazione delle memorie globali con scope normalizzato non nullo.

---

## [0.7.0] — Cognitive Runtime Foundation

### Added

- modelli cognitivi;
- intent classifier;
- planner deterministico;
- tool registry;
- plan executor;
- context provider;
- answer generator;
- `CognitiveRuntime`;
- test dedicati;
- documentazione del runtime.

---

## [0.6.1] — Reliable Ingestion

### Added

- report di ingestione;
- helper per ingestione atomica;
- miglioramenti alla CLI;
- test di affidabilità.

### Fixed

- typing del fake embedder nei test;
- test di serializzazione tramite `monkeypatch`.

---

## [0.5.0] — Document Intelligence Foundation

### Added

- parser PDF;
- parser testuale;
- parser registry;
- `ParsedDocument`;
- `DocumentSection`;
- metadati di pagina;
- fondazione dell'ingestione documentale.

---

## Versioni Git note

```text
v0.5-stable
v0.6.1
v0.7.0
v0.8.0
v0.9.0
```

## [0.14.0] - 2026-07-30

### Added
- Local-only ARGO daemon with health, chat and controlled shutdown endpoints.
- `argo daemon start`, `status`, `stop` and foreground `run` commands.
- Optional `argo voice --daemon` mode sharing the resident application runtime.
- Daemon tests and detached-process logging under `~/.local/share/argo/daemon`.

## 0.15.0

- Added persistent user settings at `~/.config/argo/settings.toml`.
- ARGO creates the settings file automatically on first startup.
- Voice input device, VAD timing, language, Ollama and database settings are loaded at startup.
- Added `argo settings path` and `argo settings show` commands.
- CLI options remain the highest-priority overrides.

## 0.24.0

- Prefer Whisper `small` for more accurate Italian speech recognition, with automatic fallback to installed `base`/`tiny` models.
- Add configurable whisper.cpp initial prompt support.
- Add persistent local Qwen3-TTS C neural speech backend with streamed PCM playback.
- Keep macOS `say` as an automatic fallback when the neural backend is unavailable.
- Add TTS/STT settings to `~/.config/argo/settings.toml` and `argo settings show`.
- Preserve the stable v0.23 wake word, conversational session, streaming, and barge-in pipeline.
