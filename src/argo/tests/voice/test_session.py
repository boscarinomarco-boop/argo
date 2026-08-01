from __future__ import annotations

from argo.voice.session import VoiceConversationSession


def test_session_accepts_followups_and_counts_them() -> None:
    session = VoiceConversationSession(timeout_seconds=20, max_followup_turns=2)
    session.open()

    first = session.accept_followup("continua")
    second = session.accept_followup("spiegamelo meglio")

    assert first.accepted is True
    assert second.accepted is True
    assert session.remaining_followups == 0


def test_session_closes_on_end_phrase() -> None:
    session = VoiceConversationSession(timeout_seconds=20, max_followup_turns=3)
    session.open()

    decision = session.accept_followup("grazie, basta così")

    assert decision.ended is True
    assert decision.accepted is False
    assert session.active is False


def test_session_rejects_when_closed() -> None:
    session = VoiceConversationSession(timeout_seconds=20, max_followup_turns=3)

    decision = session.accept_followup("continua")

    assert decision.accepted is False
    assert decision.ended is False
