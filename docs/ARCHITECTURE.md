# ARGO — Architecture Index

Questo documento è una mappa sintetica dell'architettura. Le specifiche dettagliate restano nei documenti dedicati e negli ADR.

## 1. Vista generale

```text
User
  │
  ▼
CLI / Future UI
  │
  ▼
Application Bootstrap
  │
  ▼
Cognitive Kernel
  │
  ├── Context Port
  │     ├── Memory Engine
  │     └── Knowledge Engine
  │
  ├── Planner Port
  │     └── Cognitive Planner
  │
  ├── Tool Port
  │     └── Tool Registry
  │
  ├── Response Port
  │     └── LLM / Ollama
  │
  └── Memory Write Port
        └── Memory Consolidation
```

## 2. Componenti

### CLI

Responsabilità:

- parsing dei comandi;
- sessione interattiva;
- output;
- configurazione;
- gestione degli errori;
- chiamata al kernel.

La CLI non deve contenere logica cognitiva.

### Cognitive Kernel

Responsabilità:

- orchestrare la richiesta;
- emettere eventi;
- misurare la pipeline;
- coordinare i port;
- mantenere indipendenti gli adapter;
- gestire lifecycle ed errori.

### Cognitive Runtime

Responsabilità:

- intent classification;
- costruzione del contesto;
- pianificazione;
- esecuzione;
- generazione della risposta.

Il runtime esistente può essere adattato al kernel senza duplicarne la logica.

### Memory Engine

Responsabilità:

- memorie episodiche;
- memorie semantiche;
- procedure;
- profilo;
- working memory;
- reflection memory;
- deduplicazione;
- retrieval;
- consolidamento;
- cancellazione e correzione.

### Knowledge Engine

Responsabilità:

- parsing;
- chunking;
- embedding;
- persistenza;
- ranking;
- retrieval;
- contesto documentale;
- metadati e citazioni.

### Planner

Responsabilità:

- trasformare un obiettivo in azioni;
- definire dipendenze;
- aggiornare lo stato;
- decidere quando il piano è completato;
- supportare in futuro la ripianificazione.

### Tool Registry

Responsabilità:

- registrare strumenti;
- validare input;
- invocare lo strumento corretto;
- applicare timeout e permessi;
- restituire risultati strutturati.

### LLM Adapter

Responsabilità:

- comunicare con Ollama;
- selezionare modello e parametri;
- produrre output;
- gestire timeout;
- trasformare gli errori tecnici in errori applicativi.

### Storage

Tecnologia corrente:

- SQLite per persistenza locale;
- filesystem per documenti e configurazione.

## 3. Flusso di una richiesta

```text
1. La CLI riceve il messaggio.
2. Il bootstrap crea KernelRequest.
3. Il kernel emette request.received.
4. Il ContextPort recupera memoria e conoscenza.
5. Il PlannerPort crea o aggiorna il piano.
6. Il ToolPort esegue eventuali azioni.
7. Il ResponsePort genera la risposta.
8. Il MemoryWritePort salva gli elementi rilevanti.
9. Il kernel restituisce KernelResponse.
10. La CLI mostra la risposta.
```

## 4. Regole di dipendenza

- La CLI dipende dai contratti applicativi, non dai repository SQLite.
- Il kernel dipende da port astratti.
- Gli adapter dipendono dai servizi concreti.
- I domini non dipendono dalla CLI.
- I repository non contengono logica di presentazione.
- Il modello LLM non deve essere invocato direttamente da più livelli.
- Gli eventi non sostituiscono le chiamate necessarie al flusso principale.
- Gli errori dei subscriber non devono interrompere la pipeline.

## 5. Persistenza

### Database

Il database contiene, in base alle release installate:

- documenti;
- chunk;
- embedding o riferimenti agli embedding;
- memorie;
- metadati;
- eventuale cronologia futura.

### Migrazioni

Ogni nuova tabella o modifica allo schema deve essere:

- idempotente;
- testata;
- compatibile con database esistenti;
- documentata.

## 6. Osservabilità

Il kernel espone eventi e metriche.

Eventi principali:

```text
request.received
context.retrieved
plan.created
tool.started
tool.completed
tool.failed
response.created
kernel.error
```

Le metriche minime devono includere:

- richieste;
- errori;
- durata;
- tool invocati;
- operazioni di memoria;
- operazioni di retrieval.

## 7. Sicurezza futura

Prima di abilitare azioni esterne:

- classificare i tool per rischio;
- richiedere conferma per operazioni distruttive;
- limitare filesystem e shell;
- registrare le azioni;
- impedire esecuzioni arbitrarie non autorizzate;
- separare lettura e scrittura.

## 8. Documenti architetturali esistenti

Nel repository dovrebbero essere presenti documenti dedicati a:

- cognitive runtime;
- memory engine;
- cognitive kernel;
- RAG;
- document intelligence;
- tool architecture;
- testing strategy;
- ADR.

Quando un file cambia nome, aggiornare questo indice senza duplicarne il contenuto.

## Personal Productivity

La v0.11 aggiunge un modulo locale e deterministico in `argo.productivity`:

- `ProductivityRepository` persiste task, note e appuntamenti nello stesso database SQLite;
- `ProductivityService` costruisce viste giornaliere ed esportazioni;
- la CLI resta il livello di presentazione e non contiene query SQL;
- l'export PDF usa un writer testuale minimale senza nuove dipendenze runtime.

Il modulo non dipende da Ollama. Task, agenda, note e export restano disponibili anche
quando il modello locale non è in esecuzione.
