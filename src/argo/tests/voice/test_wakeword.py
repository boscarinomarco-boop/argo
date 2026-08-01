import pytest

from argo.voice.wakeword import WakeWordGate


def test_wake_word_gate_ignores_unrelated_speech() -> None:
    gate = WakeWordGate("argo")

    result = gate.match("che tempo fa oggi")

    assert result.matched is False
    assert result.command == ""


def test_wake_word_gate_extracts_command_after_wake_word() -> None:
    gate = WakeWordGate("argo")

    result = gate.match("Ehi ARGO, che ore sono?")

    assert result.matched is True
    assert result.command == "che ore sono"


def test_wake_word_gate_accepts_wake_word_only() -> None:
    gate = WakeWordGate("argo")

    result = gate.match("Argo!")

    assert result.matched is True
    assert result.command == ""


def test_wake_word_gate_does_not_match_inside_another_word() -> None:
    gate = WakeWordGate("argo")

    result = gate.match("un largo margine")

    assert result.matched is False


def test_wake_word_gate_rejects_empty_wake_word() -> None:
    with pytest.raises(ValueError, match="wake word"):
        WakeWordGate("   ")
