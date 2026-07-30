# ARGO 0.9 — Cognitive Kernel

## Purpose

The Cognitive Kernel is the stable execution boundary between ARGO interfaces and its cognitive capabilities. It coordinates context retrieval, planning, tool execution, response generation, memory writes, events, lifecycle and metrics through explicit ports.

## Request pipeline

```text
KernelRequest
    │
    ├── Event: request.received
    ▼
ContextPort
    │
    ├── Event: context.retrieved
    ▼
PlannerPort
    │
    ├── Event: plan.created
    ▼
ToolPort
    │
    ├── Events: tool.started / completed / failed
    ▼
ResponsePort
    ▼
MemoryWritePort
    │
    └── Event: response.created
```

## Architectural rules

1. The kernel depends only on port protocols and immutable kernel models.
2. Existing services are connected through adapters; they are not imported by the kernel.
3. Events are observational. Event-handler failures do not abort a request.
4. Core execution errors remain visible and increment failure metrics.
5. Components are started in registration order and stopped in reverse order.
6. A partially started lifecycle is rolled back.
7. The in-process event bus is synchronous by design. A durable or asynchronous bus can later implement the same boundary.

## Migration path

- **0.9.0:** introduce the kernel behind stable APIs.
- **0.9.1:** adapters for KnowledgeService and CognitiveMemoryService.
- **0.9.2:** adapter for CognitiveRuntime and CLI command `argo core run`.
- **0.9.5:** policy-aware Tool Bus and auditable permissions.
- **1.0.0:** route the default conversation flow through the kernel.

## Non-goals in 0.9.0

- replacing ChatService;
- asynchronous execution;
- durable event storage;
- autonomous background tasks;
- direct dependency on Ollama, SQLite or a particular UI.
