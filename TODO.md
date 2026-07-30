# ARGO — TODO

## Regole

- Le attività in `High` devono contribuire direttamente all'MVP.
- Nessuna attività `Medium` o `Low` deve bloccare una funzione utilizzabile.
- Ogni task completato deve includere test e documentazione minima.
- Rimuovere o spostare i task completati nel changelog della release.

---

## High — MVP utilizzabile

### CLI

- [ ] Creare il comando principale `argo`.
- [ ] Creare `argo chat`.
- [ ] Creare `argo ask`.
- [ ] Implementare il REPL interattivo.
- [ ] Aggiungere `/help`.
- [ ] Aggiungere `/exit`.
- [ ] Aggiungere `/clear`.
- [ ] Aggiungere `/status`.
- [ ] Gestire `Ctrl+C` e EOF senza stack trace.
- [ ] Salvare la configurazione locale.

### Ollama

- [ ] Creare un adapter Ollama unico.
- [ ] Verificare disponibilità del server.
- [ ] Verificare disponibilità del modello.
- [ ] Aggiungere timeout.
- [ ] Mostrare errori user-friendly.
- [ ] Supportare scelta del modello.
- [ ] Supportare streaming quando non rallenta l'MVP.

### Application Bootstrap

- [ ] Creare una composition root.
- [ ] Collegare database.
- [ ] Collegare KnowledgeService.
- [ ] Collegare CognitiveMemoryService.
- [ ] Collegare CognitiveKernel.
- [ ] Collegare LLM adapter.
- [ ] Evitare istanziazioni duplicate dei servizi.

### Conversazione

- [ ] Gestire cronologia multi-turn.
- [ ] Definire il prompt di sistema iniziale.
- [ ] Limitare la dimensione del contesto.
- [ ] Aggiungere identificatore di sessione.
- [ ] Consolidare la memoria a fine sessione.

### Qualità

- [ ] Test end-to-end della CLI.
- [ ] Test per Ollama non disponibile.
- [ ] Test per modello mancante.
- [ ] Test per uscita pulita.
- [ ] Mantenere Ruff verde.
- [ ] Mantenere MyPy verde.
- [ ] Mantenere Pytest verde.

---

## Medium — Knowledge e Memory UX

### Knowledge

- [ ] `argo ingest FILE`.
- [ ] `argo ingest DIRECTORY`.
- [ ] Ingestione ricorsiva.
- [ ] Filtri per estensione.
- [ ] Report leggibile.
- [ ] `argo search QUERY`.
- [ ] `argo summarize FILE`.
- [ ] Visualizzare fonte, pagina e score.
- [ ] Gestire documenti duplicati.

### Memory

- [ ] `argo remember TEXT`.
- [ ] `argo recall QUERY`.
- [ ] `argo memories`.
- [ ] `argo forget ID`.
- [ ] `argo profile`.
- [ ] Conferma prima di salvare inferenze sensibili.
- [ ] Decadimento della working memory.
- [ ] Aggiornamento del profilo.
- [ ] Consolidamento automatico.

### Export

- [ ] Export Markdown.
- [ ] Export PDF.
- [ ] Esportazione delle conversazioni.
- [ ] Esportazione delle memorie.

---

## Low — Dopo l'MVP

- [ ] Agent execution loop.
- [ ] Dynamic planning.
- [ ] Reflection automatica.
- [ ] Tool recovery.
- [ ] Plugin SDK.
- [ ] UI desktop.
- [ ] UI web locale.
- [ ] Multi-agent.
- [ ] Benchmark automatici.
- [ ] Dataset di regressione.
- [ ] Coverage reporting.
- [ ] CI completa.
- [ ] Packaging multipiattaforma.
