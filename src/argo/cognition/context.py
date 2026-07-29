from __future__ import annotations

from argo.cognition.contracts import ContextProvider
from argo.cognition.models import CognitiveRequest, ContextItem, UserIntent


class CompositeContextProvider:
    def __init__(self, providers: list[ContextProvider] | None = None) -> None:
        self._providers = providers or []

    def retrieve(self, request: CognitiveRequest, intent: UserIntent) -> list[ContextItem]:
        items: list[ContextItem] = []
        for provider in self._providers:
            items.extend(provider.retrieve(request, intent))
        return sorted(items, key=lambda item: item.score, reverse=True)


class EmptyContextProvider:
    def retrieve(self, request: CognitiveRequest, intent: UserIntent) -> list[ContextItem]:
        del request, intent
        return []
