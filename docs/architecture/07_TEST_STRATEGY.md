# Test Strategy

## Piramide

### Unit
Modelli, chunking, scoring, normalizzazione, policy e parsing di piccoli fixture.

### Integration
Repository SQLite reale temporaneo, provider fake, import documentale completo.

### End-to-end
CLI o service composition completa con documenti fixture e risposta simulata.

## Quality gate

Ogni commit di milestone deve passare:

```bash
uv run pytest -q
uv run mypy src
uv run ruff check .
```

Aggiungere coverage come segnale, non come obiettivo cieco. Target iniziale: 85% sui moduli nuovi e copertura obbligatoria dei rami di errore critici.

## Fixture documentali

Conservare fixture piccole e generate nei test quando possibile:

- PDF 1 pagina;
- PDF multipagina;
- PDF vuoto;
- Markdown con heading;
- DOCX con paragrafi e tabelle;
- file corrotto;
- file duplicato.

## Contract tests

Ogni implementazione di `AIProvider`, `DocumentParser`, `EmbeddingProvider` e repository deve superare una suite di contratto condivisa.

## Benchmark retrieval

Creare un dataset versionato:

```text
question | expected_document | expected_page/chunk
```

Metriche minime:

- Recall@k;
- MRR;
- latency p50/p95;
- grounded answer rate.
