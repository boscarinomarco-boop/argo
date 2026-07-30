# ARGO — Vision

ARGO è un assistente AI personale locale progettato per diventare un'estensione cognitiva dell'utente.

Non deve limitarsi a rispondere a domande.

Deve comprendere il contesto, ricordare ciò che conta, organizzare la conoscenza, pianificare attività e utilizzare strumenti sotto il controllo dell'utente.

## Principi

### Locale prima di tutto

I dati personali, le memorie, i documenti e la cronologia devono poter restare sul dispositivo dell'utente.

Le integrazioni esterne devono essere esplicite e controllabili.

### Memoria controllabile

ARGO deve ricordare, ma l'utente deve poter vedere, correggere ed eliminare ciò che viene memorizzato.

La memoria non deve essere una scatola nera.

### Conoscenza verificabile

Quando ARGO utilizza documenti o fonti locali, deve mantenere riferimenti e metadati sufficienti per mostrare da dove proviene l'informazione.

### Azione sotto controllo

ARGO deve poter eseguire attività, ma non deve agire senza limiti.

Le operazioni sensibili, distruttive o esterne richiedono autorizzazioni chiare.

### Modularità concreta

I componenti devono essere sostituibili, ma l'architettura non deve diventare un fine.

Ogni astrazione deve risolvere un problema reale.

### Utilità quotidiana

Il successo di ARGO non dipende dalla complessità tecnica.

Dipende dalla frequenza con cui l'utente sceglie di usarlo perché gli fa risparmiare tempo, riduce il carico mentale e migliora la qualità delle decisioni.

## Esperienza desiderata

L'utente deve poter dire:

> Organizza il mio lavoro di oggi usando i progetti, le note e le priorità che conosci.

Oppure:

> Cerca nei miei documenti ciò che riguarda questo contratto e fammi un riepilogo con i riferimenti.

Oppure:

> Ricordati che preferisco lavorare per macro-release complete e verifica sempre test, typing e lint prima di propormi un commit.

ARGO deve combinare:

- conversazione;
- memoria;
- conoscenza;
- pianificazione;
- strumenti;
- verifica;
- trasparenza.

## Definizione del prodotto

ARGO non è:

- un semplice chatbot;
- un wrapper di Ollama;
- una collezione di prompt;
- un framework costruito senza casi d'uso.

ARGO è un sistema personale che coordina modelli, memoria, documenti e strumenti per trasformare intenzioni in risultati.

## Direzione

La sequenza di sviluppo deve essere:

```text
Usabilità
  ↓
Affidabilità
  ↓
Integrazione
  ↓
Autonomia controllata
  ↓
Estensibilità
```

L'MVP deve essere utile prima di essere completo.

L'autonomia deve crescere solo dopo aver consolidato controllo, osservabilità e possibilità di correzione.
