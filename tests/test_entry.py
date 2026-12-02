from types import SimpleNamespace

import break_glass
import intake_partition
from session_record import start_session
from shared import IntakePartition, PotentiaResponse


SPLIT = IntakePartition(
    evidence_packet="Episodic vertigo with tinnitus.",
    potestas_formulation="Meniere disease",
)

POTENTIA = PotentiaResponse(
    potentia_formulation="Vestibular migraine",
    rationale="Episodic vertigo with headache.",
    differential=["Benign paroxysmal positional vertigo"],
)


def fake_client(parsed):
    response = SimpleNamespace(parsed=parsed)
    return SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **kwargs: response)
    )


def answer_with(monkeypatch, answers):
    replies = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(replies))
    return replies


def event_names(session):
    return [event["event"] for event in session["events"]]


def test_free_text_partitioned(monkeypatch, tmp_path):
    replies = answer_with(monkeypatch, ["Vertigo and tinnitus; I think Meniere."])
    session = start_session(tmp_path)

    case = intake_partition.run_intake(fake_client(SPLIT), session)

    assert list(replies) == []
    assert case is SPLIT
    assert event_names(session) == [
        "natural_text_entered",
        "intake_partitioned",
    ]


def test_free_text_splitter_unavailable(monkeypatch, tmp_path):
    replies = answer_with(monkeypatch, ["Vertigo and tinnitus; I think Meniere."])
    monkeypatch.setattr(intake_partition.time, "sleep", lambda seconds: None)
    session = start_session(tmp_path)

    case = intake_partition.run_intake(fake_client(None), session)

    assert list(replies) == []
    assert case is None
    assert event_names(session) == [
        "natural_text_entered",
        "intake_attempt_failed",
        "intake_attempt_failed",
        "intake_attempt_failed",
    ]


def test_break_glass_direct_uses_standby(monkeypatch, tmp_path):
    replies = answer_with(monkeypatch, ["Sudden severe headache."])
    calls = []

    def fake_call(func, *args):
        calls.append((func.__name__, args))
        return POTENTIA

    monkeypatch.setattr(break_glass, "call_with_standby", fake_call)
    session = start_session(tmp_path)

    outcome = break_glass.run_break_glass("CLIENT", session)

    assert list(replies) == []
    assert outcome == "break_glass_return"
    assert calls == [("get_potentia_response", ("Sudden severe headache.", "CLIENT"))]
    assert event_names(session) == [
        "break_glass_invoked",
        "evidence_entered",
        "potentia_response_obtained",
        "potentia_formulation_presented",
        "potentia_rationale_presented",
    ]


def test_break_glass_direct_potentia_unavailable(monkeypatch, tmp_path):
    replies = answer_with(monkeypatch, ["Sudden severe headache."])
    monkeypatch.setattr(break_glass, "call_with_standby", lambda func, *args: None)
    session = start_session(tmp_path)

    outcome = break_glass.run_break_glass("CLIENT", session)

    assert list(replies) == []
    assert outcome == "failed"
    assert event_names(session)[-1] == "potentia_response_unavailable"
    assert "potentia_formulation_presented" not in event_names(session)
