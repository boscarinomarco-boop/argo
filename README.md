# ARGO

ARGO è un assistente AI personale locale progettato per integrare conversazione, memoria, conoscenza, pianificazione e strumenti in un unico sistema controllato dall'utente.

## Stato del progetto

Versione corrente: **v0.11.0**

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


## Personal Productivity

```bash
uv run argo task add "Inviare il preventivo" --due 2026-08-01 --priority high
uv run argo task list
uv run argo task done 1

uv run argo note add "Idea format" "Puntata settimanale con ospite"
uv run argo note list

uv run argo agenda add "Riunione" --date 2026-08-01 --start 10:00 --end 11:00
uv run argo agenda list --date 2026-08-01

uv run argo today --date 2026-08-01
uv run argo plan-day --date 2026-08-01
uv run argo export day giornata.md --date 2026-08-01
uv run argo export all archivio.pdf
```

I reminder locali non sono inclusi nella v0.11: richiedono uno scheduler affidabile e
multipiattaforma, previsto in una release successiva.


## Voice Core (v0.14.2)

Prerequisiti macOS:

```bash
brew install ffmpeg whisper-cpp
mkdir -p ~/.local/share/argo/models
# Copia ggml-tiny.bin (preferito) o ggml-base.bin nella cartella sopra.
```

Avvio:

```bash
uv run argo voice --daemon --hands-free
```

Configurazione persistente consigliata in `.env`:

```env
ARGO_VOICE_INPUT_DEVICE=:1
ARGO_VOICE_SILENCE_DURATION=0.6
ARGO_VOICE_MAX_UTTERANCE=30
```

Test senza microfono/STT:

```bash
uv run argo voice --text "Cosa devo fare oggi?" --once
```
