# ARGO 0.8 — Memory Engine

ARGO separates memory by cognitive purpose rather than storing every fact in one table.

## Layers

- episodic: events and conversation experiences;
- semantic: durable factual knowledge not represented as a source document;
- procedural: routines, workflows and ways of working;
- profile: user identity, preferences, goals and stable constraints;
- working: temporary context with an intentionally short lifecycle;
- reflection: lessons extracted from outcomes and failures.

## Runtime path

`Conversation -> Consolidator -> CognitiveMemoryService -> Repository`

`CognitiveRequest -> MemoryContextProvider -> ContextItem[] -> CognitiveRuntime`

## Design decisions

1. SQLite remains the source of truth.
2. Memory identity uses kind, normalized content and conversation scope.
3. Retrieval scoring is deliberately deterministic in 0.8; embeddings can be added behind the service without changing consumers.
4. Consolidation is explicit and testable. It does not silently rewrite conversation history.
5. The existing semantic-memory subsystem remains available during migration.
