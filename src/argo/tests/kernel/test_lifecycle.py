import pytest

from argo.kernel import KernelLifecycleError, KernelState, LifecycleManager


class Component:
    def __init__(self, log: list[str], name: str, *, fail_start: bool = False) -> None:
        self.log = log
        self.name = name
        self.fail_start = fail_start

    def start(self) -> None:
        self.log.append(f"start:{self.name}")
        if self.fail_start:
            raise RuntimeError("start failed")

    def stop(self) -> None:
        self.log.append(f"stop:{self.name}")


def test_lifecycle_starts_in_order_and_stops_in_reverse() -> None:
    log: list[str] = []
    lifecycle = LifecycleManager()
    lifecycle.register("one", Component(log, "one"))
    lifecycle.register("two", Component(log, "two"))

    lifecycle.start()
    lifecycle.stop()

    assert lifecycle.state is KernelState.STOPPED
    assert log == ["start:one", "start:two", "stop:two", "stop:one"]


def test_lifecycle_rolls_back_started_components() -> None:
    log: list[str] = []
    lifecycle = LifecycleManager()
    lifecycle.register("one", Component(log, "one"))
    lifecycle.register("two", Component(log, "two", fail_start=True))

    with pytest.raises(RuntimeError, match="start failed"):
        lifecycle.start()

    assert log == ["start:one", "start:two", "stop:one"]


def test_stopped_kernel_cannot_restart() -> None:
    lifecycle = LifecycleManager()
    lifecycle.stop()

    with pytest.raises(KernelLifecycleError):
        lifecycle.start()
