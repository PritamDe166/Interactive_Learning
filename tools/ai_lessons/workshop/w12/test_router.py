import pytest
from scripted import ScriptedModel
from router import CostRouter, BudgetExceeded

class Down:
    def invoke(self, q): raise ConnectionError("provider down")

PRICES = {"small": 0.001, "large": 0.01, "fallback": 0.012}

def make(large=None, budget=1.0):
    return CostRouter(ScriptedModel(replies=["small answer"] * 5), large or ScriptedModel(replies=["large answer"] * 5),
                      ScriptedModel(replies=["fallback answer"] * 5), PRICES, budget)

def test_easy_questions_go_to_the_small_model():
    r = make(); assert r.ask("Refund time?") == "small answer" and r.log == ["small"]

def test_hard_questions_go_to_the_large_model():
    r = make(); r.ask("Compare the refund and return policies for damaged items")
    assert r.log == ["large"] and r.spent == pytest.approx(0.01)

def test_a_failed_provider_falls_back():
    r = make(large=Down()); assert r.ask("Why was I charged twice?") == "fallback answer"
    assert r.log == ["fallback"], "a failed call costs nothing and is not logged"

def test_the_budget_is_never_exceeded():
    r = make(budget=0.015)
    r.ask("Why was I charged twice?")
    with pytest.raises(BudgetExceeded):
        r.ask("Compare plans for me")
    assert r.spent <= 0.015
