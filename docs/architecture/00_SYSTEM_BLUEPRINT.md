# ARGO System Blueprint

## 1. Visione

ARGO è un assistente personale AI locale che combina conversazione, memoria, conoscenza documentale e strumenti. Il modello linguistico non è il sistema: è un componente sostituibile dentro un'applicazione deterministica, osservabile e testabile.

## 2. Stile architetturale

ARGO resta un **modular monolith**. Un solo processo e un solo repository, ma moduli con confini chiari. Nessun microservizio finché non esiste un vincolo operativo reale.

```text
Interfaces: CLI / API / GUI
              |
Application: use cases and orchestration
              |
Domain: models, policies, ports
              |
Infrastructure: SQLite, Ollama, filesystem, external APIs
```

Le dipendenze puntano verso il dominio. Le implementazioni infrastrutturali vengono iniettate al composition root.

## 3. Sottosistemi

### Conversation
Gestisce sessioni, messaggi, contesto e risposta.

### Knowledge
Importa documenti, crea chunk, calcola embedding, recupera fonti e genera citazioni.

### Memory
Estrae informazioni personali dalle conversazioni, le consolida e recupera solo quelle pertinenti.

### AI
Espone contratti neutrali per chat, embedding ed eventuale reranking.

### Tools
Espone azioni tipizzate, autorizzate e registrate.

### Agent Runtime
Orchestra task multi-step con limiti espliciti e approvazione umana.

### Interfaces
CLI oggi; API e GUI in seguito. Nessuna logica di dominio nelle interfacce.

## 4. Flusso chat canonico

```text
User input
  -> ConversationService
  -> retrieve conversation history
  -> retrieve relevant memories
  -> retrieve knowledge evidence
  -> PromptBuilder
  -> AIProvider
  -> validate response/citations
  -> persist user + assistant messages
  -> extract candidate memories asynchronously in-process
  -> return response
```

Nel primo periodo l'estrazione memoria può avvenire dopo la risposta nello stesso processo. Non serve una coda.

## 5. Composition root

La costruzione delle dipendenze deve essere centralizzata in un solo modulo, idealmente `argo/bootstrap.py`:

```text
Config
Database
Repositories
Providers
Services
CLI/API
```

Nessun service deve creare autonomamente database, provider o client esterni.

## 6. Vincoli non negoziabili

- local-first e dati dell'utente sotto il suo controllo;
- nessun side effect nascosto;
- ogni azione esterna sensibile richiede autorizzazione;
- tutte le informazioni recuperate conservano provenance;
- contratti tipizzati con `Protocol` o ABC solo dove esiste sostituibilità reale;
- errori di dominio separati dagli errori infrastrutturali;
- migrazioni DB versionate;
- test end-to-end per ogni milestone.

## 7. Cosa non implementare ora

- microservizi;
- message broker;
- vector database remoto;
- framework agentico general purpose;
- plugin dinamici non firmati;
- memoria completamente autonoma;
- sincronizzazione cloud obbligatoria.
