# ARGO — Project State

Ultimo aggiornamento documentale: **30 luglio 2026**

Versione corrente: **v0.11.0**

## 1. Stato generale

ARGO è attualmente nella fase di **MVP Development**.

Le fondamenta architetturali principali sono presenti. La priorità non è aggiungere ulteriori astrazioni, ma collegare i moduli già sviluppati in un'esperienza utilizzabile quotidianamente.

### Obiettivo immediato

Consolidare la v0.11 Personal Productivity e preparare l’Agent Execution Loop v0.12. ARGO ora include:

- chat interattiva;
- accesso al modello locale tramite Ollama;
- cronologia della conversazione;
- memoria personale;
- ricerca nella conoscenza;
- ingestione di documenti;
- comandi operativi semplici;
- gestione comprensibile degli errori.

### Vincolo operativo

La velocità di consegna ha priorità sulle ottimizzazioni non necessarie.

Ogni nuova modifica deve contribuire direttamente a una funzione utilizzabile oppure risolvere una regressione concreta.

## 2. Release completate

### v0.5 — Document Intelligence Foundation

Capacità introdotte:

- parser PDF;
- parser registry;
- struttura `ParsedDocument`;
- sezioni documentali;
- metadati di pagina;
- fondazione dell'ingestione documentale.

### v0.6.1 — Reliable Ingestion

Capacità introdotte:

- report di ingestione;
- ingestione atomica;
- gestione degli errori;
- CLI di ingestione migliorata;
- test dedicati.

### v0.7.0 — Cognitive Runtime Foundation

Capacità introdotte:

- `CognitiveRequest`;
- intent classifier;
- context provider;
- planner deterministico;
- execution plan;
- plan executor;
- tool registry;
- answer generator;
- `CognitiveRuntime`.

### v0.8.0 — Cognitive Memory Engine

Capacità introdotte:

- memoria episodica;
- memoria semantica;
- memoria procedurale;
- profilo utente;
- working memory;
- reflection memory;
- persistenza SQLite;
- deduplicazione;
- upsert;
- retrieval pesato;
- consolidamento rule-based;
- adapter per il runtime cognitivo.

### v0.11.0 — Personal Productivity

Capacità introdotte:

- task locali con priorità, scadenza e completamento;
- note persistenti;
- agenda giornaliera;
- riepilogo e pianificazione della giornata;
- export Markdown e PDF.

### v0.10.2 — Memory CLI

Capacità introdotte:

- memorizzazione manuale categorizzata;
- richiamo con ranking;
- elenco, filtro ed eliminazione delle memorie;
- profilo semantico ispezionabile;
- consolidamento a fine chat;
- conferma per memorie sensibili o ambigue.

### v0.9.0 — Cognitive Kernel

Capacità introdotte:

- `CognitiveKernel`;
- port e adapter;
- event bus sincrono;
- eventi correlati;
- lifecycle dei componenti;
- rollback durante l'avvio;
- isolamento degli errori degli event handler;
- metriche;
- pipeline kernel;
- documentazione architetturale e ADR.

## 3. Componenti esistenti

### Knowledge

Stato: **funzionante a livello di motore**

Presente:

- embedding;
- integrazione Ollama per gli embedding;
- retrieval semantico;
- ranking;
- repository della conoscenza;
- integrazione del contesto documentale nel prompt;
- parser documentali;
- ingestione affidabile.

Disponibile:

- comandi CLI unificati `ingest`, `search` e `summarize`;
- ingestione ricorsiva di cartelle;
- report batch user-friendly;
- ricerca con origine, pagina e score;
- gestione dei duplicati e degli errori per singolo file.

### Memory

Stato: **CLI e lifecycle di base disponibili**

Presente:

- modelli di memoria;
- repository SQLite;
- servizio di scrittura e richiamo;
- deduplicazione;
- consolidamento rule-based;
- adapter per il runtime.

Da completare:

- regole di decadimento;
- promozione avanzata dalla working memory alla memoria persistente.

### Cognition

Stato: **fondazione presente**

Presente:

- classificazione degli intenti;
- contesto;
- planner deterministico;
- executor;
- risposta deterministica;
- runtime cognitivo.

Da completare:

- planner guidato dal modello;
- loop di osservazione e correzione;
- selezione dinamica degli strumenti;
- verifica dei risultati;
- gestione dei fallimenti.

### Kernel

Stato: **presente e stabile**

Presente:

- request pipeline;
- event bus;
- port e adapter;
- lifecycle;
- metriche;
- gestione degli errori;
- rollback.

Da completare:

- adapter reali per knowledge, memory, LLM e tool registry;
- composizione unica dell'applicazione;
- bootstrap del processo;
- configurazione runtime.

### CLI

Stato: **Interactive CLI MVP disponibile**

Presente:

- comando `argo`;
- `argo chat`;
- `argo ask`;
- cronologia persistente multi-turn;
- comandi `/help`, `/status`, `/clear`, `/exit`;
- selezione di modello e host Ollama;
- gestione pulita di EOF, Ctrl+C ed errori applicativi;
- composition root unica in `argo.application`.

## 4. Qualità del repository

Ultimo stato noto:

- Pytest: verde;
- MyPy: verde;
- Ruff: verde;
- working tree: pulito;
- tag `v0.9.0`: presente.

Prima di ogni commit eseguire:

```bash
uv run ruff format .
uv run ruff check .
uv run mypy src
uv run pytest -q
```

## 5. Principi di sviluppo correnti

1. Il repository è la fonte di verità.
2. Ogni release deve essere installabile e verificabile.
3. Ogni nuova funzione deve avere test.
4. Non aggiungere nuovi layer senza un problema concreto.
5. Favorire integrazione e usabilità rispetto a ulteriore infrastruttura.
6. Conservare la compatibilità con i moduli già presenti.
7. Usare commit e tag per ogni milestone stabile.
8. Non nascondere errori: renderli osservabili e comprensibili.
9. Preferire pacchetti completi a modifiche frammentarie.
10. Consegnare sempre comandi di verifica e commit.

## 6. Priorità attuale

La prossima milestone è:

# v0.12 — Agent Execution Loop

Criteri minimi di accettazione:

- decomposizione di un obiettivo in passi verificabili;
- limite esplicito delle iterazioni;
- osservazione dell’esito dei tool;
- recovery controllato dopo errori;
- approvazione prima delle azioni sensibili;
- tracciamento dell’esecuzione.
- gli errori di connessione a Ollama sono leggibili;
- test, lint e type checking restano verdi.

## 7. Funzioni sospese fino al completamento dell'MVP

Non prioritarie:

- multi-agent;
- plugin SDK;
- UI desktop;
- benchmark avanzati;
- event sourcing;
- orchestrazione distribuita;
- tool marketplace;
- ottimizzazioni premature del kernel.
