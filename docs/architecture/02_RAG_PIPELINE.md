# RAG Pipeline

## Obiettivo

Produrre risposte supportate da evidenze, con citazioni stabili e diagnostica del retrieval.

## Ingestion

```text
Path/URI
 -> media-type detection
 -> parser registry
 -> Document + DocumentSection[]
 -> normalization
 -> chunking
 -> embedding
 -> atomic persistence
```

### Parser contract

```python
class DocumentParser(Protocol):
    supported_media_types: frozenset[str]

    def parse(self, source: DocumentSource) -> ParsedDocument: ...
```

`ParsedDocument` contiene metadata del documento e sezioni ordinate. Il parser non scrive nel database e non calcola embedding.

### Idempotenza

Il checksum SHA-256 del file identifica contenuto identico. Politica:

- stesso checksum e stessa fonte: no-op;
- stessa fonte, checksum diverso: nuova revisione o sostituzione esplicita;
- checksum uguale, fonte diversa: documento distinto con contenuto riutilizzabile in futuro.

## Chunking

Prima versione:

- chunk per paragrafi/frasi;
- dimensione target configurabile;
- overlap limitato;
- mai perdere `page_start`, `page_end` e heading;
- chunk vuoti scartati;
- offset calcolati quando disponibili.

Il chunker riceve sezioni, non una stringa globale.

## Retrieval

### v0.6

Cosine similarity sugli embedding con filtri metadata.

### v0.7

```text
semantic candidates
       +
lexical candidates (FTS5/BM25)
       -> score normalization
       -> reciprocal rank fusion
       -> deduplication/diversification
       -> optional reranker
       -> Evidence[]
```

SQLite FTS5 è sufficiente. Non introdurre un database vettoriale esterno prima che il volume lo richieda.

## Prompt grounding

Ogni evidenza viene serializzata in un blocco delimitato:

```text
[K1]
source: Manuale.pdf
page: 12
content: ...
```

Regole al modello:

- usare solo evidenze rilevanti;
- citare `[Kx]` vicino alle affermazioni;
- dichiarare quando le fonti non bastano;
- non inventare numeri di pagina o fonti.

## Citation validation

Dopo la risposta:

1. estrarre etichette citate;
2. verificare che appartengano alle evidenze fornite;
3. scartare citazioni inesistenti;
4. salvare l'elenco strutturato nei metadata;
5. opzionalmente segnalare risposta non grounded.

## Diagnostica

Ogni query deve poter produrre, in modalità debug:

- query originale e normalizzata;
- candidati con score;
- filtri applicati;
- evidenze finali;
- token stimati;
- latenza per fase.

## CLI target

```bash
argo knowledge import FILE
argo knowledge list
argo knowledge show DOCUMENT_ID
argo knowledge delete DOCUMENT_ID
argo knowledge reindex DOCUMENT_ID
argo knowledge search "query" --debug
```
