# ARGO Cognitive Runtime

This milestone introduces the first executable boundary of ARGO Core 1.0.

## Pipeline

`CognitiveRequest -> IntentClassifier -> ContextProvider -> Planner -> PlanExecutor -> AnswerGenerator`

## Design rules

1. Domain models do not depend on databases, LLM SDKs or UI frameworks.
2. Every replaceable component is accessed through a Protocol.
3. Plans are explicit data, not hidden prompt text.
4. Tool execution supports rollback and deterministic testing.
5. The current chat stack remains operational until an adapter is introduced.

## Next integration milestone

- adapters for MemoryService and KnowledgeService;
- AI-provider-backed intent classification and answer generation;
- conversation persistence for cognitive runs;
- policy layer before tool execution;
- planner-generated tool calls;
- CLI command `argo core run`.
