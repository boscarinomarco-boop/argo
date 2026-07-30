# ARGO — New Chat Handoff

Usare questo documento per riprendere lo sviluppo in una nuova conversazione.

## Messaggio consigliato

Copia e incolla:

```text
Continuiamo lo sviluppo di ARGO.

Usa come fonte di verità i file:
- docs/PROJECT_STATE.md
- docs/ROADMAP.md
- docs/ARCHITECTURE.md
- docs/VISION.md
- TODO.md
- CHANGELOG.md

Versione corrente: v0.9.0.
La prossima milestone è v0.10 Interactive CLI MVP.

Obiettivo prioritario: rendere ARGO realmente utilizzabile da terminale senza aggiungere nuova architettura non necessaria.

Metodo di lavoro:
- macro-release complete;
- file e patch concrete;
- test, Ruff e MyPy sempre verdi;
- istruzioni di installazione e commit;
- nessuna attesa di conferma per procedere;
- velocità senza sacrificare la stabilità.
```

## Informazioni essenziali

ARGO è un assistente AI personale locale.

Stack e scelte principali:

- Python;
- `uv`;
- Ollama;
- SQLite;
- architettura port/adapter;
- Cognitive Kernel;
- Memory Engine;
- Knowledge Engine;
- Document Intelligence;
- test automatizzati;
- Ruff;
- MyPy.

Release completate:

```text
v0.5-stable — Document Intelligence
v0.6.1      — Reliable Ingestion
v0.7.0      — Cognitive Runtime
v0.8.0      — Memory Engine
v0.9.0      — Cognitive Kernel
```

## Ultimo stato noto

```text
pytest: pass
mypy: pass
ruff: pass
working tree: clean
tag: v0.9.0
```

## Prossima consegna richiesta

Un pacchetto installabile per `v0.10 Interactive CLI MVP` che includa almeno:

- comando `argo`;
- modalità chat;
- connessione a Ollama;
- cronologia multi-turn;
- bootstrap dei servizi;
- gestione errori;
- test;
- documentazione;
- script di installazione;
- comandi di verifica e commit.
