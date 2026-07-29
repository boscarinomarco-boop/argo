# ARGO Masterplan

Questo pacchetto definisce l'architettura target e l'ordine di esecuzione di ARGO.
Non sostituisce il codice esistente: aggiunge documentazione operativa alla root e in `docs/`.

## File inclusi

- `ROADMAP.md`: stato, milestone, criteri di completamento.
- `docs/architecture/00_SYSTEM_BLUEPRINT.md`: architettura end-to-end.
- `docs/architecture/01_DOMAIN_MODEL.md`: entità e contratti stabili.
- `docs/architecture/02_RAG_PIPELINE.md`: ingestione, retrieval, citazioni.
- `docs/architecture/03_MEMORY_SYSTEM.md`: memoria personale e consolidamento.
- `docs/architecture/04_TOOLS_AND_AGENTS.md`: tool calling e agent runtime.
- `docs/architecture/05_DATA_AND_SECURITY.md`: persistenza, privacy, backup.
- `docs/architecture/06_PACKAGE_STRUCTURE.md`: struttura target del repository.
- `docs/architecture/07_TEST_STRATEGY.md`: livelli e quality gate.
- `docs/architecture/08_EXECUTION_PLAN.md`: ordine concreto dei prossimi lavori.
- `docs/adr/0001-architecture-style.md`: decisione sul modular monolith.
- `docs/adr/0002-document-model.md`: modello documentale canonico.
- `docs/adr/0003-local-first.md`: principio local-first.

## Applicazione

Copia il contenuto di questa cartella nella root del repository ARGO, poi esegui:

```bash
uv run pytest -q
uv run mypy src
uv run ruff check .
git add ROADMAP.md docs README_MASTERPLAN.md
git commit -m "Add ARGO architecture masterplan"
git push
```
