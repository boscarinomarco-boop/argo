# ARGO Architecture Constitution

**Versione:** 1.0
**Stato:** Attiva
**Progetto:** ARGO — Personal AI Operating System

---

## 1. Scopo

ARGO è un sistema operativo personale basato sull’intelligenza artificiale.

Non è progettato come un semplice chatbot, ma come una piattaforma locale, modulare ed estendibile capace di:

* conversare con l’utente;
* ricordare informazioni nel tempo;
* recuperare conoscenza pertinente;
* interagire con servizi e applicazioni;
* eseguire procedure;
* supportare differenti modelli di intelligenza artificiale;
* mantenere separati dati, logica applicativa e interfacce.

L’architettura deve permettere ad ARGO di crescere senza trasformarsi in un’applicazione monolitica difficile da mantenere.

---

# 2. Principi fondamentali

## 2.1 Responsabilità singola

Ogni componente deve avere una responsabilità chiaramente definita.

Esempi:

* un extractor estrae memorie;
* un normalizer normalizza dati;
* un repository salva e recupera dati;
* un service coordina un caso d’uso;
* un provider comunica con un modello AI;
* la CLI gestisce esclusivamente l’interazione da terminale.

Un componente non deve assumere responsabilità appartenenti a un altro layer.

---

## 2.2 Separazione tra logica e infrastruttura

La logica applicativa non deve dipendere direttamente da:

* SQLite;
* Ollama;
* OpenAI;
* filesystem;
* terminale;
* API esterne;
* framework specifici.

Le dipendenze infrastrutturali devono essere isolate dietro componenti dedicati.

Per esempio, un servizio di memoria deve usare un repository, senza conoscere direttamente query SQL o connessioni SQLite.

---

## 2.3 Dipendenze orientate verso l’interno

I layer esterni possono dipendere dai layer interni.

I layer interni non devono dipendere dai layer esterni.

Flusso consentito:

```text
CLI
 ↓
Application Services
 ↓
Domain / Core
 ↓
Repository Interfaces
```

Le implementazioni infrastrutturali vengono fornite ai componenti applicativi tramite composizione.

Flusso vietato:

```text
MemoryEngine
 ↓
CLI
```

oppure:

```text
Domain Model
 ↓
SQLite
```

---

## 2.4 Componenti sostituibili

Ogni componente infrastrutturale deve poter essere sostituito senza riscrivere la logica applicativa.

Esempi:

```text
OllamaProvider
        ↓
OpenAIProvider
```

```text
SQLiteSemanticRepository
        ↓
PostgreSQLSemanticRepository
```

```text
RuleBasedMemoryEngine
        ↓
LLMMemoryEngine
```

Il resto dell’applicazione deve continuare a usare lo stesso contratto.

---

## 2.5 Semplicità prima della scalabilità prematura

ARGO deve essere progettato per crescere, ma non deve implementare in anticipo complessità non ancora necessarie.

Non vengono introdotti senza un caso d’uso concreto:

* framework agentici;
* database vettoriali;
* code di messaggi;
* microservizi;
* sistemi distribuiti;
* plugin dinamici;
* orchestratori complessi;
* dependency injection framework;
* astrazioni speculative.

La scalabilità architetturale non deve diventare complessità prematura.

---

# 3. Architettura generale

ARGO segue un’architettura a layer.

```text
┌─────────────────────────────────────┐
│             Interfaces              │
│                                     │
│       CLI / API / Future GUI        │
└──────────────────┬──────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│        Application Services         │
│                                     │
│ ConversationService                 │
│ MemoryService                       │
│ KnowledgeService                    │
│ SkillService                        │
└──────────────────┬──────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│           Domain / Core             │
│                                     │
│ Models                              │
│ Engines                             │
│ Normalizers                         │
│ Policies                            │
│ Interfaces                          │
└──────────────────┬──────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│            Persistence              │
│                                     │
│ ConversationRepository              │
│ SemanticRepository                  │
│ Database                            │
└─────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│           Infrastructure            │
│                                     │
│ SQLite                              │
│ Ollama                              │
│ OpenAI                              │
│ Gmail                               │
│ Calendar                            │
│ Filesystem                          │
└─────────────────────────────────────┘
```

---

# 4. Struttura dei moduli

La struttura prevista per la prima versione stabile è:

```text
src/argo/
├── __init__.py
├── __main__.py
│
├── cli/
│   ├── __init__.py
│   └── main.py
│
├── core/
│   ├── __init__.py
│   ├── config.py
│   └── conversation.py
│
├── ai/
│   ├── __init__.py
│   ├── provider.py
│   └── prompt_builder.py
│
├── memory/
│   ├── __init__.py
│   ├── models.py
│   ├── engine.py
│   ├── normalizer.py
│   ├── retriever.py
│   ├── semantic_repository.py
│   └── extractors/
│       ├── __init__.py
│       ├── base.py
│       ├── identity.py
│       ├── location.py
│       ├── profession.py
│       └── software.py
│
├── repositories/
│   ├── __init__.py
│   └── conversation_repository.py
│
├── services/
│   ├── __init__.py
│   ├── conversation_service.py
│   └── memory_service.py
│
├── infrastructure/
│   ├── __init__.py
│   ├── database.py
│   └── providers/
│       ├── __init__.py
│       └── ollama.py
│
└── skills/
    ├── __init__.py
    └── base.py
```

Questa struttura rappresenta una direzione evolutiva. Non è necessario spostare immediatamente tutti i file esistenti.

Le migrazioni strutturali devono essere effettuate solo quando il relativo componente viene modificato per una necessità concreta.

---

# 5. Responsabilità dei layer

## 5.1 Interfaces

Le interfacce sono i punti di ingresso dell’applicazione.

Esempi:

* CLI;
* API HTTP;
* applicazione desktop;
* applicazione mobile;
* interfaccia vocale.

Le interfacce possono:

* ricevere input;
* validare parametri superficiali;
* chiamare application service;
* mostrare risultati;
* gestire errori orientati all’utente.

Le interfacce non devono:

* eseguire query SQL;
* costruire direttamente prompt complessi;
* estrarre memorie;
* decidere politiche di persistenza;
* comunicare direttamente con provider AI;
* contenere logica di dominio.

La CLI deve essere sottile.

Esempio corretto:

```python
response = conversation_service.chat(message)
```

Esempio scorretto:

```python
memories = engine.extract(message)
repository.save(memories)
prompt = build_prompt(memories, history, message)
response = ollama.chat(prompt)
database.save(response)
```

---

## 5.2 Application Services

Gli application service implementano i casi d’uso di ARGO.

Esempi:

* avviare una conversazione;
* elaborare un messaggio;
* memorizzare informazioni;
* recuperare memorie rilevanti;
* importare un documento;
* eseguire una skill.

Un service può coordinare più componenti.

Esempio:

```text
ConversationService.chat()
    │
    ├── recupera la conversazione
    ├── recupera memorie pertinenti
    ├── costruisce il prompt
    ├── chiama il provider AI
    ├── salva i messaggi
    └── estrae nuove memorie
```

Il service coordina il flusso, ma non implementa direttamente i dettagli interni dei componenti coinvolti.

---

## 5.3 Domain e Core

Il dominio contiene le regole centrali di ARGO.

Comprende:

* modelli;
* value object;
* engine;
* normalizzatori;
* contratti;
* politiche;
* logica deterministica.

Il dominio deve essere il layer più indipendente.

Non deve importare:

* Typer;
* Rich;
* SQLite;
* Ollama;
* librerie HTTP;
* API Google;
* implementazioni esterne.

Il dominio deve essere facilmente testabile senza database, rete o modello AI.

---

## 5.4 Repositories

I repository rappresentano collezioni persistenti di oggetti.

Esempi:

* conversazioni;
* messaggi;
* memorie;
* documenti;
* procedure.

Un repository espone operazioni orientate al dominio.

Esempi:

```python
repository.get(conversation_id)
repository.list_recent()
repository.upsert(memory)
repository.delete(memory_id)
```

Un repository non deve esporre dettagli SQL al chiamante.

Non deve restituire cursori SQLite o righe grezze quando è disponibile un modello di dominio appropriato.

---

## 5.5 Infrastructure

L’infrastruttura contiene implementazioni concrete legate a tecnologie esterne.

Esempi:

* SQLite;
* Ollama;
* OpenAI;
* Google Calendar;
* Gmail;
* filesystem;
* API REST;
* modelli embedding.

Questo layer può dipendere da librerie e servizi esterni.

Gli altri layer devono dipendere da contratti, non dalle implementazioni concrete.

---

# 6. Sistema di memoria

La memoria di ARGO è suddivisa in livelli distinti.

## 6.1 Conversation memory

Contiene la cronologia delle conversazioni.

Esempi:

* messaggi utente;
* risposte dell’assistente;
* messaggi di sistema;
* titolo;
* data di creazione;
* data di aggiornamento.

Non equivale alla memoria semantica.

La cronologia conserva ciò che è stato detto; la memoria semantica conserva ciò che ARGO ha appreso.

---

## 6.2 Semantic memory

Contiene informazioni relativamente stabili relative all’utente, ai suoi progetti e al suo contesto.

Esempi:

```text
identity: Marco
location: Brescia
profession: produttore musicale
software: Ableton Live 12
project: ARGO
```

Una memoria semantica è rappresentata dal modello:

```python
Memory(
    category=MemoryCategory.SOFTWARE,
    value="Ableton Live 12",
    source="rule",
    confidence=1.0,
)
```

Il modello non deve contenere dettagli di persistenza come:

* ID del database;
* timestamp SQL;
* vettori embedding;
* connessioni;
* cursori.

---

## 6.3 Working memory

La working memory conterrà informazioni temporanee utili per il compito corrente.

Esempi:

* obiettivo attuale;
* file su cui si sta lavorando;
* decisioni prese durante una sessione;
* risultati intermedi;
* attività ancora aperte.

La working memory non viene implementata finché la memoria semantica non è stabile.

---

## 6.4 Procedural memory

La procedural memory conterrà procedure riutilizzabili.

Esempi:

* come preparare un report;
* come pubblicare un contenuto;
* come organizzare un progetto musicale;
* preferenze operative ricorrenti;
* sequenze di azioni.

La procedural memory verrà progettata solo dopo l’introduzione del sistema di skill.

---

# 7. Pipeline della memoria semantica

Il flusso di estrazione deve essere:

```text
Testo
  │
  ▼
MemoryEngine
  │
  ▼
Extractors
  │
  ▼
MemoryNormalizer
  │
  ▼
list[Memory]
```

La persistenza deve essere separata:

```text
list[Memory]
  │
  ▼
MemoryService
  │
  ▼
SemanticRepository
  │
  ▼
Database
```

`MemoryEngine` non deve:

* aprire connessioni;
* eseguire query;
* conoscere conversation ID;
* salvare direttamente dati;
* conoscere la CLI.

---

# 8. Normalizzazione e deduplicazione

La normalizzazione serve a rendere confrontabili memorie semanticamente equivalenti.

Esempi equivalenti:

```text
Ableton Live 12
ableton live 12
  Ableton   Live 12
```

Il sistema conserva un valore leggibile:

```text
Ableton Live 12
```

e produce un valore normalizzato:

```text
ableton live 12
```

La deduplicazione deve essere applicata in due livelli.

## Primo livello: applicazione

Il motore o il service elimina duplicati presenti nello stesso gruppo di estrazione.

## Secondo livello: database

Il database applica un vincolo univoco su:

```text
category + normalized_value
```

Il database rappresenta l’ultima linea di difesa contro duplicati.

---

# 9. Provider AI

Il provider AI rappresenta l’interfaccia tra ARGO e un modello linguistico.

La logica applicativa non deve conoscere direttamente Ollama o un modello specifico.

Contratto concettuale:

```python
class AIProvider(Protocol):
    def generate(
        self,
        messages: list[Message],
    ) -> str:
        ...
```

Implementazioni possibili:

```text
OllamaProvider
OpenAIProvider
AnthropicProvider
MockAIProvider
```

Un provider deve occuparsi di:

* trasformare input nel formato richiesto dal modello;
* effettuare la chiamata;
* restituire una risposta uniforme;
* convertire errori esterni in errori applicativi comprensibili.

Un provider non deve:

* salvare conversazioni;
* estrarre memorie;
* recuperare documenti;
* gestire la CLI;
* scegliere autonomamente il caso d’uso.

---

# 10. Prompt Builder

La costruzione del prompt deve essere centralizzata.

Il componente previsto è:

```text
src/argo/ai/prompt_builder.py
```

Il `PromptBuilder` riceve dati strutturati e produce l’input per il provider.

Struttura concettuale:

```text
System instructions
        +
Relevant memories
        +
Relevant knowledge
        +
Conversation history
        +
Current user message
```

La CLI non deve costruire prompt.

Il repository non deve costruire prompt.

Il provider non deve decidere quali memorie inserire.

---

# 11. Retrieval

Il recupero delle memorie deve essere delegato a un componente dedicato:

```text
MemoryRetriever
```

Contratto concettuale:

```python
retriever.retrieve(
    query=user_message,
    limit=10,
)
```

La prima implementazione può usare:

* categoria;
* data di aggiornamento;
* ricerca testuale;
* priorità;
* confidence.

In futuro potrà usare:

* embedding;
* similarità vettoriale;
* ranking ibrido;
* recency;
* frequenza;
* rilevanza contestuale.

L’interfaccia pubblica non deve cambiare quando cambia il meccanismo interno.

---

# 12. Skills

Una skill permette ad ARGO di interagire con un dominio esterno.

Esempi:

```text
CalendarSkill
GmailSkill
SpotifySkill
YouTubeSkill
FilesystemSkill
BrowserSkill
```

Una skill deve:

* avere un nome stabile;
* dichiarare chiaramente gli input;
* restituire dati strutturati;
* gestire errori prevedibili;
* non contenere logica di interfaccia;
* non comunicare direttamente con la CLI.

Una skill non deve essere introdotta prima che esista un caso d’uso reale.

---

# 13. Naming convention

## 13.1 Classi

Le classi usano `PascalCase`.

Esempi:

```python
MemoryEngine
MemoryNormalizer
SemanticMemoryRepository
ConversationService
OllamaProvider
```

---

## 13.2 Funzioni e metodi

Funzioni e metodi usano `snake_case`.

Esempi:

```python
extract()
normalize()
upsert()
upsert_many()
list_memories()
retrieve()
```

---

## 13.3 File e moduli

I file usano `snake_case`.

Esempi:

```text
semantic_repository.py
conversation_service.py
prompt_builder.py
```

---

## 13.4 Repository

Il nome deve identificare chiaramente l’entità gestita.

Esempi:

```text
ConversationRepository
SemanticMemoryRepository
DocumentRepository
```

Evitare nomi generici quando nel progetto sono presenti più repository.

---

## 13.5 Service

Il nome deve terminare con `Service`.

Esempi:

```text
ConversationService
MemoryService
KnowledgeService
```

---

## 13.6 Engine

Il termine `Engine` viene usato per componenti che trasformano input attraverso un insieme di regole o strategie.

Esempi:

```text
MemoryEngine
RetrievalEngine
PlanningEngine
```

Non deve essere usato come nome generico per qualsiasi classe.

---

# 14. Gestione delle dipendenze

Le dipendenze devono essere preferibilmente passate al costruttore.

Esempio:

```python
class MemoryService:
    def __init__(
        self,
        engine: MemoryEngine,
        repository: SemanticMemoryRepository,
    ) -> None:
        self._engine = engine
        self._repository = repository
```

Questo facilita:

* test;
* sostituzione delle implementazioni;
* configurazione;
* isolamento delle responsabilità.

Evitare di creare dipendenze infrastrutturali dentro i componenti di dominio.

Esempio da evitare:

```python
class MemoryEngine:
    def __init__(self) -> None:
        self.database = Database(Path("data/argo.db"))
```

---

# 15. Gestione degli errori

Gli errori devono essere gestiti al livello appropriato.

## Dominio

Genera errori relativi alle regole del sistema.

Esempi:

```text
InvalidMemoryError
UnsupportedMemoryCategoryError
```

## Repository

Genera errori di persistenza comprensibili all’applicazione.

Esempi:

```text
MemoryNotFoundError
PersistenceError
```

## Provider

Converte errori esterni in errori del provider.

Esempi:

```text
ProviderUnavailableError
ModelNotFoundError
ProviderTimeoutError
```

## CLI

Mostra gli errori in modo leggibile per l’utente.

La CLI non deve stampare stack trace per errori operativi prevedibili, salvo modalità debug.

---

# 16. Test

Ogni nuovo componente deve essere accompagnato da test automatici.

Struttura consigliata:

```text
tests/
├── ai/
│   ├── test_provider.py
│   └── test_prompt_builder.py
│
├── memory/
│   ├── test_engine.py
│   ├── test_normalizer.py
│   ├── test_retriever.py
│   └── test_semantic_repository.py
│
├── services/
│   ├── test_conversation_service.py
│   └── test_memory_service.py
│
└── infrastructure/
    └── test_database.py
```

I test devono essere:

* deterministici;
* indipendenti;
* leggibili;
* veloci;
* eseguibili senza connessione internet quando possibile.

Comando standard:

```bash
uv run pytest
```

---

## 16.1 Unit test

Testano un singolo componente isolato.

Esempi:

* normalizzazione;
* estrazione;
* deduplicazione;
* costruzione prompt;
* comportamento di un service con repository finto.

---

## 16.2 Integration test

Testano l’interazione tra componenti reali.

Esempi:

* repository con database SQLite temporaneo;
* migrazione schema;
* salvataggio e recupero conversazioni;
* UPSERT delle memorie.

---

## 16.3 End-to-end test

Testano un flusso completo.

Esempio:

```text
messaggio utente
    ↓
ConversationService
    ↓
provider finto
    ↓
salvataggio conversazione
    ↓
estrazione memoria
```

I test end-to-end devono usare provider finti o locali per evitare dipendenze instabili.

---

# 17. Database e migrazioni

Il database deve essere inizializzato e migrato automaticamente.

Ogni modifica allo schema deve:

1. rilevare lo schema esistente;
2. preservare i dati compatibili;
3. trasformare i dati quando necessario;
4. applicare il nuovo schema;
5. creare gli indici;
6. essere coperta da test.

Non è consentito assumere che il database sia sempre vuoto.

Non è consentito richiedere la cancellazione manuale del database come procedura normale di aggiornamento.

Le migrazioni devono essere idempotenti.

Eseguire due volte:

```python
database.initialize()
```

non deve produrre errori o modifiche indesiderate.

---

# 18. Compatibilità

Le modifiche devono preservare la compatibilità quando il costo è ragionevole.

Quando una rottura è necessaria:

* deve essere esplicita;
* deve essere documentata;
* deve essere accompagnata da una migrazione;
* deve eliminare un problema reale;
* non deve essere introdotta per semplice preferenza estetica.

Durante una rinomina, può essere mantenuto temporaneamente un alias compatibile.

Esempio:

```python
def add_memory(...):
    return self.upsert(...)
```

L’alias può essere rimosso dopo che tutti i chiamanti sono stati aggiornati e i test confermano l’assenza di regressioni.

---

# 19. Regole di sviluppo

## 19.1 Un solo cambiamento concettuale per step

Ogni step deve avere un obiettivo preciso.

Esempio corretto:

```text
Aggiungere normalized_value al database.
```

Esempio scorretto:

```text
Rinominare repository, aggiungere retrieval, spostare moduli e cambiare provider.
```

---

## 19.2 Ogni step termina con una verifica

Ogni modifica deve terminare con almeno uno dei seguenti:

```bash
uv run pytest
```

oppure:

```bash
uv run pytest tests/memory/test_engine.py -v
```

oppure un comando manuale chiaramente definito.

---

## 19.3 File completi

Quando un file viene modificato durante lo sviluppo guidato, deve essere fornito interamente.

Formato:

```text
FILE DA CREARE INTERAMENTE
percorso/file.py
```

oppure:

```text
FILE DA SOSTITUIRE INTERAMENTE
percorso/file.py
```

oppure:

```text
FILE DA ELIMINARE
percorso/file.py
```

Non vengono fornite patch parziali o istruzioni come:

```text
aggiungi queste righe
sostituisci il metodo
modifica l’import
```

---

## 19.4 Repository reale come fonte di verità

Prima di modificare un componente che dipende da file non verificati, è necessario controllare il contenuto reale del repository.

Non devono essere inventati:

* nomi di classi;
* firme di metodi;
* percorsi;
* enum;
* costruttori;
* dipendenze.

Il codice esistente è la fonte di verità.

---

## 19.5 Nessuna duplicazione strutturale

Non devono esistere due implementazioni attive dello stesso punto di ingresso o dello stesso componente.

Esempi da evitare:

```text
due comandi chat differenti
due repository semantici
due MemoryEngine
due sistemi di configurazione
```

Durante una migrazione, la duplicazione può esistere solo temporaneamente e deve avere un piano esplicito di rimozione.

---

# 20. Decisioni differite

Le seguenti tecnologie non vengono introdotte nella prima versione stabile:

* LangChain;
* LlamaIndex;
* ChromaDB;
* FAISS;
* database vettoriali esterni;
* sistemi multi-agent;
* tool calling autonomo;
* message broker;
* microservizi;
* plugin loader dinamico;
* Kubernetes;
* Docker come requisito operativo;
* servizi cloud obbligatori.

Potranno essere valutate solo quando esisterà un requisito concreto non risolvibile in modo semplice con l’architettura attuale.

---

# 21. Roadmap architetturale

## Fase 1 — Fondamenta

* configurazione;
* CLI;
* provider AI;
* conversazioni;
* SQLite;
* repository;
* test iniziali.

## Fase 2 — Memoria semantica

* modello `Memory`;
* extractor deterministici;
* `MemoryEngine`;
* `MemoryNormalizer`;
* `normalized_value`;
* UPSERT;
* test repository;
* `MemoryService`.

## Fase 3 — Conversazione orchestrata

* `PromptBuilder`;
* `ConversationService`;
* recupero cronologia;
* recupero memorie;
* salvataggio automatico;
* test end-to-end con provider finto.

## Fase 4 — Retrieval

* `MemoryRetriever`;
* ricerca testuale;
* ranking;
* limite di contesto;
* rilevanza;
* test.

## Fase 5 — Knowledge

* importazione documenti;
* parsing;
* chunking;
* indicizzazione;
* ricerca;
* citazioni delle fonti.

## Fase 6 — Skills

* contratto comune;
* filesystem;
* calendario;
* Gmail;
* browser;
* Spotify;
* YouTube.

## Fase 7 — Evoluzione AI

* provider multipli;
* embedding;
* retrieval ibrido;
* estrazione LLM;
* procedure;
* pianificazione;
* esecuzione controllata di azioni.

---

# 22. Criteri per una nuova dipendenza

Una nuova libreria può essere aggiunta solo quando:

1. risolve un problema reale;
2. il problema non è già risolto in modo adeguato;
3. il beneficio supera il costo di manutenzione;
4. è compatibile con macOS e Python supportato dal progetto;
5. non obbliga l’intero dominio a dipendere dal framework;
6. è mantenuta e documentata;
7. può essere sostituita con un costo ragionevole.

Ogni dipendenza deve essere aggiunta attraverso `uv`.

---

# 23. Criteri per una nuova astrazione

Una nuova interfaccia, classe base o protocollo deve essere introdotta quando esistono almeno:

* due implementazioni reali;
* oppure una sostituzione prevista e concreta;
* oppure una dipendenza infrastrutturale che deve essere isolata per testabilità.

Non si introducono interfacce esclusivamente per rendere il progetto apparentemente più sofisticato.

---

# 24. Definizione di completamento

Un componente è considerato completato quando:

* ha una responsabilità chiara;
* ha un nome coerente;
* usa dipendenze esplicite;
* non contiene logica appartenente ad altri layer;
* ha type hints;
* gestisce gli errori prevedibili;
* ha test automatici;
* i test passano;
* non lascia implementazioni obsolete attive;
* è integrato senza rompere i componenti esistenti.

---

# 25. Regola finale

Ogni scelta architetturale deve rispondere a questa domanda:

> Questa soluzione rende ARGO più semplice da comprendere, testare, sostituire ed estendere?

Se la risposta è no, la soluzione deve essere semplificata.

ARGO deve crescere per composizione di componenti piccoli e affidabili, non per accumulo di complessità.
