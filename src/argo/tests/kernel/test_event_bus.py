from argo.kernel import EventBus, KernelEvent


def test_event_bus_delivers_specific_and_wildcard_handlers() -> None:
    bus = EventBus()
    received: list[str] = []

    bus.subscribe("demo", lambda event: received.append(f"specific:{event.kind}"))
    bus.subscribe_all(lambda event: received.append(f"all:{event.kind}"))

    failures = bus.publish(KernelEvent("demo"))

    assert failures == ()
    assert received == ["specific:demo", "all:demo"]


def test_event_bus_isolates_handler_failures() -> None:
    bus = EventBus()
    received: list[str] = []

    def broken(event: KernelEvent) -> None:
        del event
        raise RuntimeError("boom")

    bus.subscribe("demo", broken)
    bus.subscribe("demo", lambda event: received.append(event.kind))

    failures = bus.publish(KernelEvent("demo"))

    assert received == ["demo"]
    assert len(failures) == 1
    assert str(failures[0].error) == "boom"
