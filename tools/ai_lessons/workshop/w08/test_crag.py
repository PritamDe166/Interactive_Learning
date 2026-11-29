from scripted import ScriptedModel, tool_call
from crag import build_graph, ask, REFUSAL

DOCS = {"refunds": "Refunds take 5 working days."}
def search(q): return " ".join(t for k, t in DOCS.items() if k in q.lower())

def test_answers_directly_when_the_first_search_is_relevant():
    m = ScriptedModel(replies=[tool_call("Grade", relevant="yes"), "5 working days."])
    out = ask(build_graph(m, search), "How long do refunds take?")
    assert out["attempts"] == 1 and out["answer"] == "5 working days."

def test_rewrites_when_the_user_uses_other_words():
    m = ScriptedModel(replies=["refunds processing time", tool_call("Grade", relevant="yes"), "5 working days."])
    out = ask(build_graph(m, search), "When do I get my money back?")
    assert out["attempts"] == 2 and out["query"] == "refunds processing time"

def test_gives_up_after_the_limit_without_answering():
    m = ScriptedModel(replies=["shipping abroad", "international delivery"])
    out = ask(build_graph(m, search, max_attempts=3), "Do you ship abroad?")
    assert out["answer"] == REFUSAL and out["attempts"] == 3
