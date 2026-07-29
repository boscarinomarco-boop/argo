# Data, Privacy and Security

## Persistenza

SQLite resta il database principale fino a prova contraria. Tabelle separate per:

- conversations/messages;
- memories/memory_sources;
- documents/document_sections/document_chunks;
- embeddings;
- tool_runs/approvals;
- schema_migrations.

## Migrazioni

Ogni modifica di schema ha:

- numero progressivo;
- operazione `up`;
- test su database vuoto;
- test da versione precedente;
- backup prima di migrazioni distruttive.

## Embedding

Separare contenuto chunk e embedding. Registrare:

- provider;
- model name;
- dimensione;
- data di creazione;
- versione di normalizzazione.

Un cambio modello richiede reindicizzazione controllata.

## Configurazione

Ordine di precedenza:

```text
CLI flags > environment > config file > defaults
```

Segreti fuori dal repository e mai nei log.

## File system

- directory dati utente configurabile;
- import non modifica il file originale;
- path normalizzati e validati;
- tool filesystem limitato a root autorizzate;
- backup esportabile in formato documentato.

## Telemetria

Nessuna telemetria remota di default. Logging locale con redazione dei dati sensibili.

## Threat model minimo

Proteggere da:

- prompt injection nei documenti;
- tool invocation non autorizzata;
- path traversal;
- file malevoli o enormi;
- SQL injection;
- segreti nei log;
- output del modello trattato come comando senza validazione.
