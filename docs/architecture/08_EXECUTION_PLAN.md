# Execution Plan

Questo è l'ordine più rapido e con minor rischio. Non implementare più componenti isolati senza chiudere il relativo slice verticale.

## Milestone A — Baseline e documentazione

1. aggiungere questo masterplan;
2. creare tag Git della base stabile;
3. verificare suite completa.

Comandi:

```bash
git tag -a v0.5-stable -m "Stable memory and semantic RAG baseline"
git push origin v0.5-stable
```

## Milestone B — Document model + PDF verticale

Un solo pacchetto deve includere:

- modelli `Document`, `DocumentSection`, `DocumentChunk`;
- migrazione database;
- `DocumentParser` protocol;
- parser PDF strutturato;
- ingestion service idempotente;
- adattamento chunker;
- persistence di pagina e source URI;
- CLI `knowledge import/list/show/delete`;
- test unitari, integrazione ed end-to-end.

Non modificare ora il parser per restituire semplicemente `list[DocumentPage]`: introdurre direttamente `ParsedDocument` e `DocumentSection`, perché funzionano anche per DOCX, Markdown e TXT.

## Milestone C — Citazioni complete

- evidence labels;
- prompt grounding;
- citation parser/validator;
- metadata strutturati nella risposta;
- rendering CLI delle fonti;
- test contro citazioni inesistenti.

## Milestone D — Altri formati

Aggiungere parser tramite registry, senza cambiare ingestion:

- TXT;
- Markdown;
- DOCX.

## Milestone E — Retrieval ibrido

- SQLite FTS5;
- fusione ranking;
- filtri;
- debug retrieval;
- benchmark.

## Milestone F — Consolidamento package

Solo dopo v0.6:

- unificare provider duplicati;
- unificare PromptBuilder;
- spostare test nella directory canonica;
- spostare dati runtime fuori da `src`;
- rimuovere file storici.

## Branch workflow

```bash
git checkout main
git pull
git checkout -b feature/v0.6-document-intelligence
```

Durante la milestone, commit logici ma niente merge parziale non funzionante. Merge solo con quality gate verde.

## Definition of Done v0.6

Esempio utente:

```bash
argo knowledge import ~/Documents/manuale.pdf
argo chat
```

Domanda: una risposta usa il manuale, mostra titolo e pagina, e il documento può essere elencato, cancellato e reimportato senza duplicati.
