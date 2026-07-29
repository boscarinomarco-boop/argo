# ADR 0003 — Local-first Data Ownership

**Stato:** accepted

## Decisione

Conversazioni, memorie, documenti, embedding e audit log sono locali per default. Provider remoti sono opzionali e devono essere esplicitamente configurati.

## Motivo

ARGO tratta dati personali e documenti potenzialmente sensibili. Il controllo dell'utente è parte del prodotto, non una configurazione secondaria.

## Conseguenze

- SQLite e filesystem locale come default;
- nessuna telemetria remota automatica;
- esportazione, backup e cancellazione devono essere funzionalità di prima classe;
- ogni integrazione remota documenta quali dati lascia il dispositivo.
