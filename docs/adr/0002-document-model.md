# ADR 0002 — Canonical Document Model

**Stato:** accepted

## Decisione

I parser restituiscono `ParsedDocument` composto da `DocumentSection`, non testo globale e non pagine come unica astrazione.

## Motivo

La pagina è propria del PDF; TXT, Markdown, HTML e DOCX hanno strutture differenti. Una sezione ordinata può conservare pagina, heading e metadata opzionali senza costringere tutti i formati al modello PDF.

## Conseguenze

- il chunker è indipendente dal formato;
- le citazioni conservano pagine quando esistono;
- nuovi parser non richiedono modifiche all'ingestion service;
- il parser PDF di base verrà adattato nella milestone verticale v0.6.
