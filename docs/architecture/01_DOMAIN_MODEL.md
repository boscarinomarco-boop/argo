# Domain Model

## Principio

Il modello canonico deve descrivere il dominio, non il formato di SQLite o la risposta di Ollama.

## Document intelligence

```python
DocumentId = str
ChunkId = str

@dataclass(frozen=True, slots=True)
class Document:
    id: DocumentId
    title: str
    source_uri: str
    media_type: str
    checksum: str
    created_at: datetime
    imported_at: datetime
    metadata: Mapping[str, JsonValue]

@dataclass(frozen=True, slots=True)
class DocumentSection:
    document_id: DocumentId
    ordinal: int
    text: str
    page_number: int | None
    heading: str | None
    metadata: Mapping[str, JsonValue]

@dataclass(frozen=True, slots=True)
class DocumentChunk:
    id: ChunkId
    document_id: DocumentId
    ordinal: int
    text: str
    page_start: int | None
    page_end: int | None
    char_start: int | None
    char_end: int | None
    token_count: int | None
    embedding: tuple[float, ...] | None
    metadata: Mapping[str, JsonValue]
```

`DocumentSection` è l'output dei parser. `DocumentChunk` è l'unità indicizzata. Non usare `DocumentPage` come astrazione universale: PDF ha pagine, Markdown e TXT no.

## Retrieval

```python
@dataclass(frozen=True, slots=True)
class RetrievalQuery:
    text: str
    limit: int = 6
    minimum_score: float = 0.0
    document_ids: tuple[DocumentId, ...] = ()

@dataclass(frozen=True, slots=True)
class Evidence:
    chunk: DocumentChunk
    semantic_score: float | None
    lexical_score: float | None
    final_score: float
    citation_label: str

@dataclass(frozen=True, slots=True)
class Citation:
    label: str
    document_id: DocumentId
    title: str
    source_uri: str
    page_start: int | None
    page_end: int | None
    quote: str | None
```

## Conversation

```python
@dataclass(frozen=True, slots=True)
class Message:
    id: str
    conversation_id: str
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    created_at: datetime
    metadata: Mapping[str, JsonValue]
```

Le citazioni della risposta vanno salvate come dati strutturati nei metadata, non ricostruite dal testo.

## Memory

```python
@dataclass(frozen=True, slots=True)
class MemoryRecord:
    id: str
    kind: MemoryKind
    subject: str
    value: str
    confidence: float
    source_message_ids: tuple[str, ...]
    status: MemoryStatus
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None
```

Tipi iniziali: `identity`, `preference`, `relationship`, `project`, `commitment`, `event`, `health_sensitive`.

## Tools

```python
class Tool(Protocol):
    name: str
    description: str
    input_schema: type[BaseModel]

    def execute(self, arguments: BaseModel, context: ToolContext) -> ToolResult: ...
```

Ogni risultato contiene `status`, `output`, `artifacts`, `audit_data` ed eventuale errore tipizzato.

## Identificatori

Usare UUID stringificati o ULID, scelti una sola volta. Non usare ID autoincrementali come identità pubblica del dominio.
