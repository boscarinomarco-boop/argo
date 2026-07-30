# ARGO — TODO

## Regole

- Le attività in `High` devono contribuire direttamente all'MVP.
- Nessuna attività `Medium` o `Low` deve bloccare una funzione utilizzabile.
- Ogni task completato deve includere test e documentazione minima.
- Rimuovere o spostare i task completati nel changelog della release.

---

## High — MVP utilizzabile

### CLI

- [x] Creare il comando principale `argo`.
- [x] Creare `argo chat`.
- [x] Creare `argo ask`.
- [x] Implementare il REPL interattivo.
- [x] Aggiungere `/help`.
- [x] Aggiungere `/exit`.
- [x] Aggiungere `/clear`.
- [x] Aggiungere `/status`.
- [x] Gestire `Ctrl+C` e EOF senza stack trace.
- [ ] Salvare la configurazione locale.

### Ollama

- [x] Creare un adapter Ollama unico.
- [x] Verificare disponibilità del server.
- [x] Verificare disponibilità del modello.
- [ ] Aggiungere timeout.
- [x] Mostrare errori user-friendly.
- [x] Supportare scelta del modello.
- [ ] Supportare streaming quando non rallenta l'MVP.

### Application Bootstrap

- [x] Creare una composition root.
- [x] Collegare database.
- [x] Collegare KnowledgeService.
- [x] Collegare CognitiveMemoryService.
- [ ] Collegare CognitiveKernel.
- [x] Collegare LLM adapter.
- [x] Evitare istanziazioni duplicate dei servizi.

### Conversazione

- [x] Gestire cronologia multi-turn.
- [x] Definire il prompt di sistema iniziale.
- [x] Limitare la dimensione del contesto.
- [x] Aggiungere identificatore di sessione.
- [x] Consolidare la memoria a fine sessione.

### Qualità

- [ ] Test end-to-end della CLI.
- [ ] Test per Ollama non disponibile.
- [ ] Test per modello mancante.
- [x] Test per uscita pulita.
- [ ] Mantenere Ruff verde.
- [ ] Mantenere MyPy verde.
- [x] Mantenere Pytest verde.

---

## Medium — Knowledge e Memory UX

### Knowledge

- [x] `argo ingest FILE`.
- [x] `argo ingest DIRECTORY`.
- [x] Ingestione ricorsiva.
- [x] Filtri per estensione.
- [x] Report leggibile.
- [x] `argo search QUERY`.
- [x] `argo summarize FILE`.
- [x] Visualizzare fonte, pagina e score.
- [x] Gestire documenti duplicati.

### Memory

- [x] `argo remember TEXT`.
- [x] `argo recall QUERY`.
- [x] `argo memories`.
- [x] `argo forget ID`.
- [x] `argo profile`.
- [x] Conferma prima di salvare inferenze sensibili.
- [ ] Decadimento della working memory.
- [x] Aggiornamento del profilo.
- [x] Consolidamento automatico.

### Export

- [x] Export Markdown.
- [x] Export PDF.
- [ ] Esportazione delle conversazioni.
- [ ] Esportazione delle memorie.

### Personal Productivity

- [x] Task locali persistenti.
- [x] Agenda semplice.
- [x] Note locali.
- [x] Riepilogo giornaliero.
- [x] Pianificazione della giornata.
- [x] Export Markdown e PDF.
- [ ] Reminder locali multipiattaforma.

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
