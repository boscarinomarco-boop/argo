# ARGO — Roadmap

## Principio guida

La roadmap corrente privilegia la consegna di un assistente utilizzabile rispetto alla costruzione di ulteriore infrastruttura.

Le versioni indicate sono milestone funzionali. Possono essere accorpate quando ciò riduce i tempi senza compromettere la stabilità.

---

## v0.10 — Interactive CLI MVP

Obiettivo: rendere ARGO utilizzabile da terminale.

### Funzioni

- comando principale `argo`;
- comando `argo chat`;
- comando `argo ask`;
- REPL interattivo;
- sessione conversazionale;
- connessione a Ollama;
- selezione del modello;
- cronologia in memoria;
- uscita pulita;
- comandi `/help`, `/exit`, `/clear`, `/status`;
- gestione degli errori;
- bootstrap del kernel con adapter reali.

### Criteri di accettazione

- ARGO si avvia con un singolo comando;
- è possibile sostenere una conversazione multi-turn;
- gli errori di Ollama non causano stack trace incomprensibili;
- i controlli statici e i test restano verdi.

---

## v0.10.1 — Knowledge CLI ✅

Obiettivo: rendere utilizzabile la conoscenza locale.

### Funzioni

- `argo ingest FILE`;
- `argo ingest DIRECTORY`;
- ingestione ricorsiva;
- PDF, TXT e Markdown;
- `argo search QUERY`;
- `argo summarize FILE`;
- progress e report di ingestione;
- risultati con origine e metadati.

### Criteri di accettazione

- una cartella può essere indicizzata con un singolo comando;
- la ricerca restituisce risultati rilevanti;
- i documenti duplicati sono gestiti;
- gli errori di parsing sono riportati senza interrompere l'intero batch.

---

## v0.10.2 — Memory CLI ✅

Obiettivo: rendere visibile e controllabile ciò che ARGO ricorda.

### Funzioni

- `argo remember TEXT`;
- `argo recall QUERY`;
- `argo memories`;
- `argo forget ID`;
- `argo profile`;
- consolidamento al termine della conversazione;
- conferma delle memorie sensibili o ambigue.

### Criteri di accettazione

- l'utente può salvare e richiamare una preferenza;
- la stessa memoria non viene duplicata;
- le memorie possono essere eliminate;
- il profilo è ispezionabile.

---

## v0.11 — Personal Productivity ✅

Obiettivo: usare ARGO per il lavoro quotidiano.

### Funzioni

- task locali;
- agenda semplice;
- note;
- riepilogo giornaliero;
- pianificazione della giornata;
- esportazione Markdown;
- prima esportazione PDF;
- reminder locali, se compatibili con l'architettura scelta.

---

## v0.12 — Agent Execution Loop ✅

Obiettivo: far eseguire ad ARGO attività multi-step.

### Funzioni

- goal decomposition;
- planner guidato dal modello;
- selezione dei tool;
- observe/reflect loop;
- recovery dopo errori;
- limiti di iterazione;
- approvazione per azioni sensibili;
- tracciamento delle esecuzioni.

---

## v0.13 — Tools and Integrations

Obiettivo: collegare strumenti realmente utili.

Possibili integrazioni:

- filesystem;
- shell controllata;
- calendario;
- email;
- web search;
- generazione documenti;
- esportazione dati.

Ogni tool deve avere:

- schema tipizzato;
- permessi;
- timeout;
- gestione degli errori;
- audit;
- test.

---

## v1.0 — Personal AI Assistant

ARGO 1.0 deve fornire un'esperienza unificata:

- chat;
- memoria;
- conoscenza;
- pianificazione;
- strumenti;
- configurazione;
- osservabilità;
- sicurezza;
- documentazione;
- installazione ripetibile.

### Definizione di completamento

ARGO 1.0 non è definito dal numero di moduli, ma dalla possibilità di usarlo ogni giorno per attività reali senza intervenire sul codice.

---

## Dopo v1.0

### v1.1

- Plugin SDK;
- API stabile;
- documentazione per contributori.

### v1.2

- UI desktop o web locale.

### v2.0

- coordinamento multi-agent;
- ruoli specializzati;
- esecuzione parallela;
- memoria e knowledge condivise tra agenti.
