from app.graph.memory import SessionMemory


def test_append_and_get_history_round_trip():
    memory = SessionMemory()
    memory.append("s1", "q1", "a1")
    memory.append("s1", "q2", "a2")

    history = memory.get_history("s1")
    assert [(t.question, t.answer) for t in history] == [("q1", "a1"), ("q2", "a2")]


def test_sessions_are_isolated():
    memory = SessionMemory()
    memory.append("s1", "q1", "a1")
    memory.append("s2", "q2", "a2")

    assert [t.question for t in memory.get_history("s1")] == ["q1"]
    assert [t.question for t in memory.get_history("s2")] == ["q2"]


def test_none_session_id_is_a_no_op():
    memory = SessionMemory()
    memory.append(None, "q1", "a1")
    assert memory.get_history(None) == []


def test_history_is_capped_at_max_turns():
    memory = SessionMemory(max_turns=2)
    memory.append("s1", "q1", "a1")
    memory.append("s1", "q2", "a2")
    memory.append("s1", "q3", "a3")

    history = memory.get_history("s1")
    assert [t.question for t in history] == ["q2", "q3"]
