import pytest
from evalgate import evaluate, gate

DATA = [{"question": "refund time?", "source": "refunds.md", "must_contain": "5 working days"},
        {"question": "free shipping?", "source": "shipping.md", "must_contain": "Rs 500"}]

def good(q):
    return {"answer": "Refunds take 5 working days [1]." if "refund" in q else "Free over Rs 500 [1].",
            "sources": ["refunds.md" if "refund" in q else "shipping.md"]}

def regressed(q):
    return {"answer": "About a week.", "sources": ["refunds.md"]}

def test_a_good_system_scores_full_marks_and_passes():
    r = evaluate(good, DATA)
    assert (r.hit_rate, r.correct_rate, r.cited_rate) == (1, 1, 1)
    assert gate(r, {"hit_rate": .9, "correct_rate": .9, "cited_rate": .9}) == (True, [])

def test_a_regression_fails_the_gate_with_reasons():
    r = evaluate(regressed, DATA)
    passed, reasons = gate(r, {"hit_rate": .9, "correct_rate": .9, "cited_rate": .9})
    assert not passed and any("correct_rate" in x for x in reasons) and len(r.failures) == 2

def test_scores_are_measured_separately():
    r = evaluate(regressed, DATA)
    assert r.hit_rate == pytest.approx(0.5) and r.correct_rate == 0
