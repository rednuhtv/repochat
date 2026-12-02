from app.graph.workflow import _route_after_classify, _route_after_grade


def test_route_after_classify_sends_code_questions_to_rewrite():
    assert _route_after_classify({"classification": "code_question"}) == "code"


def test_route_after_classify_sends_chitchat_to_generate():
    assert _route_after_classify({"classification": "greeting_or_offtopic"}) == "offtopic"


def test_route_after_grade_requeries_once_when_weak():
    assert _route_after_grade({"relevance": "weak", "requeried": False}) == "requery"


def test_route_after_grade_does_not_requery_twice():
    assert _route_after_grade({"relevance": "weak", "requeried": True}) == "generate"


def test_route_after_grade_generates_when_relevant():
    assert _route_after_grade({"relevance": "relevant", "requeried": False}) == "generate"
