# Package Structure

## Struttura target incrementale

```text
src/argo/
├── bootstrap.py
├── config.py
├── ai/
│   ├── models.py
│   ├── ports.py
│   └── providers/
├── conversation/
│   ├── models.py
│   ├── repository.py
│   └── service.py
├── knowledge/
│   ├── models.py
│   ├── ports.py
│   ├── service.py
│   ├── ingestion.py
│   ├── chunking.py
│   ├── retrieval.py
│   ├── citations.py
│   ├── parsers/
│   └── persistence/
├── memory/
│   ├── models.py
│   ├── policies.py
│   ├── service.py
│   ├── extraction.py
│   └── persistence/
├── tools/
│   ├── models.py
│   ├── registry.py
│   ├── permissions.py
│   └── builtins/
├── agents/
│   ├── models.py
│   ├── planner.py
│   └── runtime.py
├── cli/
├── api/
└── gui/
```

## Migrazione, non riscrittura

La struttura attuale va evoluta per milestone. Non spostare decine di file solo per estetica. Ogni spostamento deve accompagnare una feature o eliminare una duplicazione concreta.

## Debito già visibile da rimuovere gradualmente

- provider Ollama duplicati;
- PromptBuilder in percorsi differenti;
- test sotto `src/argo/tests` e `tests/`;
- moduli con nomi anomali o copie storiche;
- database sotto `src/argo/data`;
- script di prova dentro il package applicativo.

Questi elementi vanno sistemati in una milestone dedicata dopo v0.6, evitando una grande riscrittura simultanea.
