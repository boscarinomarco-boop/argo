import pytest

from argo.kernel import KernelEvent, KernelRequest, PlannedAction


def test_mapping_inputs_are_immutable_copies() -> None:
    metadata = {"channel": "cli"}
    request = KernelRequest("hello", metadata=metadata)
    metadata["channel"] = "changed"

    assert request.metadata["channel"] == "cli"
    with pytest.raises(TypeError):
        request.metadata["channel"] = "other"  # type: ignore[index]


def test_event_and_action_payloads_are_immutable() -> None:
    event = KernelEvent("demo", {"value": 1})
    action = PlannedAction("one", "demo", arguments={"value": 2})

    with pytest.raises(TypeError):
        event.payload["value"] = 3  # type: ignore[index]
    with pytest.raises(TypeError):
        action.arguments["value"] = 4  # type: ignore[index]
