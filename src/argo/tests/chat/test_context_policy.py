from argo.chat.context_policy import KnowledgeQueryPolicy


def test_conversational_turns_skip_knowledge() -> None:
    policy = KnowledgeQueryPolicy()

    assert not policy.decide("Ciao").enabled
    assert not policy.decide("Come stai?").enabled
    assert not policy.decide("Cosa sai fare?").enabled


def test_factual_turns_keep_knowledge_enabled() -> None:
    policy = KnowledgeQueryPolicy()

    assert policy.decide("Quando si terrà il festival?").enabled
    assert policy.decide("Cosa dice il documento sul budget?").enabled
