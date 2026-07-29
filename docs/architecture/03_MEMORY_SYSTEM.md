# Memory System

## Separazione fondamentale

- **Conversation history:** cronologia completa dei messaggi.
- **Knowledge:** contenuto di documenti importati.
- **Memory:** informazioni durature sull'utente o sui suoi progetti.

Non mescolare le tre fonti nello stesso repository.

## Pipeline

```text
conversation turn
 -> candidate extraction
 -> normalization
 -> policy filter
 -> similarity/conflict check
 -> create/update/reject
 -> provenance persistence
```

## Politiche

Una memoria deve essere:

- utile in conversazioni future;
- sufficientemente stabile;
- attribuibile a uno o più messaggi;
- modificabile o cancellabile dall'utente;
- classificata per sensibilità.

Non memorizzare automaticamente password, credenziali, dati finanziari completi o segreti.

## Retrieval memoria

Il recupero combina:

- rilevanza semantica;
- tipo di memoria;
- recency;
- confidence;
- stato attivo;
- eventuale scadenza.

Il PromptBuilder riceve un numero ristretto di memorie, separate dalle evidenze documentali.

## Conflitti

Quando due memorie incompatibili riguardano lo stesso soggetto:

- non sovrascrivere silenziosamente;
- creare una relazione di supersessione;
- mantenere provenance;
- preferire la più recente solo se confidence e contesto lo giustificano.

## Controllo utente

CLI target:

```bash
argo memory list
argo memory search "query"
argo memory correct MEMORY_ID --value "..."
argo memory forget MEMORY_ID
argo memory export
```
