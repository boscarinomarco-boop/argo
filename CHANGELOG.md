# Changelog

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
