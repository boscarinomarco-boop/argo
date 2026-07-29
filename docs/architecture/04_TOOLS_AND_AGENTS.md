# Tools and Agent Runtime

## Tools prima degli agenti

Un agente affidabile richiede strumenti deterministici. La sequenza è:

1. tool contracts;
2. registry;
3. permissions;
4. audit log;
5. tool execution;
6. solo dopo, planner multi-step.

## Categorie di rischio

- `read_only`: ricerca file, lettura calendario;
- `reversible_write`: creare una bozza, aggiungere un evento non inviato;
- `external_write`: inviare email, modificare dati remoti;
- `destructive`: cancellare file o eventi;
- `sensitive`: accesso a dati sanitari, finanziari o credenziali.

Le ultime tre categorie richiedono approvazione esplicita, almeno nella prima versione.

## Agent loop

```text
Goal
 -> Plan
 -> Select tool
 -> Validate permission
 -> Execute
 -> Observe
 -> Update plan
 -> Finish / request approval / fail safely
```

Limiti obbligatori:

- massimo numero di passi;
- timeout;
- budget token/costo;
- lista tool consentiti;
- cancellazione utente;
- checkpoint persistente;
- nessun retry infinito.

## Planner

Implementare inizialmente un planner JSON semplice, validato con un modello tipizzato. Evitare framework agentici finché il loop interno non è compreso e testato.

## Audit

Ogni chiamata tool registra:

- chi l'ha richiesta;
- argomenti redatti quando sensibili;
- timestamp;
- esito;
- artefatti creati;
- approvazione associata;
- errore.
