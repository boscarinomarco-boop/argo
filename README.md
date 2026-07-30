# ARGO

ARGO è un assistente AI personale locale progettato per integrare conversazione, memoria, conoscenza, pianificazione e strumenti in un unico sistema controllato dall'utente.

## Stato del progetto

Versione corrente: **v0.10.0**

Fase corrente: **MVP Development**

Priorità: rendere ARGO realmente utilizzabile da terminale attraverso una CLI interattiva, collegando i componenti già presenti nel repository.

Consulta:

- `docs/PROJECT_STATE.md` per lo stato tecnico corrente;
- `docs/ROADMAP.md` per le prossime release;
- `docs/ARCHITECTURE.md` per la mappa dei componenti;
- `TODO.md` per le attività operative;
- `CHANGELOG.md` per la cronologia delle release;
- `docs/VISION.md` per la visione del prodotto;
- `docs/NEW_CHAT_HANDOFF.md` per riprendere il lavoro in una nuova conversazione.

## Requisiti principali

- Python
- `uv`
- Ollama
- SQLite
- Git

## Verifica del repository

```bash
uv run ruff format .
uv run ruff check .
uv run mypy src
uv run pytest -q
```

## Stato atteso

```text
ruff: all checks passed
mypy: success
pytest: pass
working tree: clean
```

## Branch e release

Le milestone completate sono marcate tramite tag Git:

```text
v0.5-stable
v0.6.1
v0.7.0
v0.8.0
v0.9.0
```

Il nome del branch può variare. I tag Git e `docs/PROJECT_STATE.md` sono le fonti principali per ricostruire lo stato del progetto.

## Avvio rapido

```bash
uv sync
ollama serve
ollama pull llama3.2:3b
uv run argo chat
```

Domanda singola:

```bash
uv run argo ask "Ciao ARGO"
```

Modello alternativo:

```bash
uv run argo chat --model qwen3:8b
```


## Knowledge CLI

Indicizza un singolo documento:

```bash
uv run argo ingest ./documento.pdf
```

Indicizza ricorsivamente una cartella contenente PDF, TXT e Markdown:

```bash
uv run argo ingest ./documenti
```

Limita l'importazione ai file presenti nella cartella principale:

```bash
uv run argo ingest ./documenti --no-recursive
```

Cerca nella conoscenza locale:

```bash
uv run argo search "decisioni architetturali del kernel"
```

Riassumi un documento senza indicizzarlo:

```bash
uv run argo summarize ./documento.pdf
```

L'ingestione e la ricerca richiedono il modello di embedding Ollama configurato,
per impostazione predefinita `nomic-embed-text`:

```bash
ollama pull nomic-embed-text
```


## Memory CLI

```bash
uv run argo remember "Preferisco risposte precise" --category preference
uv run argo recall "Come preferisco le risposte?"
uv run argo memories
uv run argo profile
uv run argo forget 1
```

La chat consolida le memorie alla chiusura della sessione. Identità, posizione,
relazioni e inferenze ambigue vengono salvate solo dopo conferma esplicita.
