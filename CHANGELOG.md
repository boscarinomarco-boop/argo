# Changelog

Tutte le modifiche significative di ARGO vengono documentate in questo file.

Il progetto usa versionamento semantico per le milestone stabili.

---

## [Unreleased]

### Planned

- Knowledge CLI v0.10.1.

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
