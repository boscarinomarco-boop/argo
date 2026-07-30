from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from threading import RLock
from typing import Protocol

from argo.kernel.events import EventDeliveryFailure, KernelEvent


class EventHandler(Protocol):
    def __call__(self, event: KernelEvent) -> None: ...


class EventBus:
    """Synchronous in-process event bus with explicit error isolation."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._wildcard_handlers: list[EventHandler] = []
        self._lock = RLock()

    def subscribe(self, kind: str, handler: EventHandler) -> Callable[[], None]:
        with self._lock:
            self._handlers[kind].append(handler)

        def unsubscribe() -> None:
            with self._lock:
                handlers = self._handlers.get(kind, [])
                if handler in handlers:
                    handlers.remove(handler)

        return unsubscribe

    def subscribe_all(self, handler: EventHandler) -> Callable[[], None]:
        with self._lock:
            self._wildcard_handlers.append(handler)

        def unsubscribe() -> None:
            with self._lock:
                if handler in self._wildcard_handlers:
                    self._wildcard_handlers.remove(handler)

        return unsubscribe

    def publish(self, event: KernelEvent) -> tuple[EventDeliveryFailure, ...]:
        with self._lock:
            handlers = tuple(self._handlers.get(event.kind, ()))
            wildcard = tuple(self._wildcard_handlers)

        failures: list[EventDeliveryFailure] = []
        for handler in (*handlers, *wildcard):
            try:
                handler(event)
            except Exception as error:  # noqa: BLE001 - handlers are isolation boundaries
                failures.append(
                    EventDeliveryFailure(
                        event=event,
                        handler_name=self._handler_name(handler),
                        error=error,
                    )
                )
        return tuple(failures)

    def publish_many(
        self,
        events: Iterable[KernelEvent],
    ) -> tuple[EventDeliveryFailure, ...]:
        failures: list[EventDeliveryFailure] = []
        for event in events:
            failures.extend(self.publish(event))
        return tuple(failures)

    @staticmethod
    def _handler_name(handler: EventHandler) -> str:
        return getattr(handler, "__qualname__", handler.__class__.__qualname__)
