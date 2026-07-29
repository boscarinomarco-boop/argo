# ARGO Roadmap

**Prodotto:** Personal AI Operating System locale  
**Strategia:** modular monolith, local-first, contratti tipizzati, milestone verticali  
**Stato iniziale stimato:** 25%

## Regole della roadmap

Una milestone è conclusa solo quando:

1. il caso d'uso funziona end-to-end;
2. i dati persistono correttamente;
3. sono presenti test unitari e almeno un test di integrazione;
4. `pytest`, `mypy` e `ruff` sono verdi;
5. CLI e documentazione sono aggiornate;
6. esiste una strategia di errore e rollback.

## Stato attuale

### Completato

- [x] struttura Python con `uv`;
- [x] provider Ollama;
- [x] conversazioni persistenti;
- [x] memoria personale di base;
- [x] knowledge repository;
- [x] chunking ed embedding;
- [x] ricerca semantica;
- [x] integrazione RAG nella chat;
- [x] test automatici, Ruff e MyPy;
- [x] parser PDF di base.

### v0.6 — Document Intelligence

- [ ] modello canonico `Document`, `DocumentSection`, `DocumentChunk`;
- [ ] parser PDF strutturato con pagina e metadati;
- [ ] parser TXT e Markdown;
- [ ] parser DOCX;
- [ ] import idempotente con hash SHA-256;
- [ ] cancellazione e reindicizzazione documento;
- [ ] citazioni strutturate;
- [ ] CLI completa `knowledge import/list/show/delete/reindex`;
- [ ] migrazione database documentale.

**Uscita:** ARGO importa documenti, li interroga e mostra fonti verificabili.

### v0.7 — Retrieval Quality

- [ ] ricerca ibrida semantica + lessicale;
- [ ] filtri metadata;
- [ ] diversificazione risultati;
- [ ] reranking opzionale;
- [ ] diagnostica retrieval;
- [ ] benchmark locale con dataset di domande.

**Uscita:** retrieval misurabile e affidabile.

### v0.8 — Memory 2

- [ ] tipi di memoria: profilo, preferenze, eventi, impegni, relazioni;
- [ ] confidence e provenance;
- [ ] deduplicazione e conflitti;
- [ ] decay e consolidamento;
- [ ] correzione/cancellazione da CLI;
- [ ] privacy policy per categorie sensibili.

**Uscita:** memoria modificabile, tracciabile e non invasiva.

### v0.9 — Tools

- [ ] protocollo `Tool` tipizzato;
- [ ] registry e autorizzazioni;
- [ ] filesystem sandboxed;
- [ ] calendario;
- [ ] email in modalità bozza;
- [ ] HTTP allowlist;
- [ ] audit log.

**Uscita:** ARGO esegue azioni controllate e reversibili.

### v0.10 — Agent Runtime

- [ ] planner leggero;
- [ ] loop plan/act/observe;
- [ ] limiti di passi, tempo e costo;
- [ ] human approval per azioni sensibili;
- [ ] task persistenti e riprendibili;
- [ ] recovery dagli errori.

**Uscita:** ARGO completa task multi-step senza framework agentici pesanti.

### v0.11 — API e GUI

- [ ] application API stabile;
- [ ] streaming;
- [ ] GUI desktop/web locale;
- [ ] gestione conversazioni, documenti e memorie;
- [ ] impostazioni provider e privacy;
- [ ] osservabilità locale.

### v1.0 — Stable Personal Assistant

- [ ] installer e onboarding;
- [ ] backup/restore;
- [ ] migrazioni affidabili;
- [ ] security review;
- [ ] documentazione utente;
- [ ] release riproducibile.
