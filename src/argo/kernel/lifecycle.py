from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from threading import RLock

from argo.kernel.ports import KernelComponent


class KernelState(StrEnum):
    CREATED = "created"
    RUNNING = "running"
    STOPPED = "stopped"


class KernelLifecycleError(RuntimeError):
    pass


@dataclass(slots=True)
class _RegisteredComponent:
    name: str
    component: KernelComponent


class LifecycleManager:
    def __init__(self) -> None:
        self._state = KernelState.CREATED
        self._components: list[_RegisteredComponent] = []
        self._lock = RLock()

    @property
    def state(self) -> KernelState:
        return self._state

    def register(self, name: str, component: KernelComponent) -> None:
        with self._lock:
            if self._state is not KernelState.CREATED:
                raise KernelLifecycleError(
                    "Components can only be registered before the kernel starts."
                )
            self._components.append(_RegisteredComponent(name, component))

    def start(self) -> None:
        with self._lock:
            if self._state is KernelState.RUNNING:
                return
            if self._state is KernelState.STOPPED:
                raise KernelLifecycleError("A stopped kernel cannot be restarted.")

            started: list[_RegisteredComponent] = []
            try:
                for registered in self._components:
                    registered.component.start()
                    started.append(registered)
            except Exception:  # noqa: BLE001 - rollback all started components
                for registered in reversed(started):
                    registered.component.stop()
                raise

            self._state = KernelState.RUNNING

    def stop(self) -> None:
        with self._lock:
            if self._state is KernelState.STOPPED:
                return
            if self._state is KernelState.CREATED:
                self._state = KernelState.STOPPED
                return

            first_error: Exception | None = None
            for registered in reversed(self._components):
                try:
                    registered.component.stop()
                except Exception as error:  # noqa: BLE001 - stop best effort
                    if first_error is None:
                        first_error = error

            self._state = KernelState.STOPPED
            if first_error is not None:
                raise KernelLifecycleError("A component failed while stopping.") from first_error
