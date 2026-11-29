import pytest
from scripted import ScriptedModel
from triage import triage, Ticket

GOOD = '{"category": "billing", "urgency": 4, "summary": "Charged twice for order 1042"}'

def test_valid_json_becomes_a_ticket():
    t = triage("I was charged twice for order 1042!", ScriptedModel(replies=[GOOD]))
    assert isinstance(t, Ticket) and t.category == "billing" and t.urgency == 4

def test_code_fences_are_tolerated():
    t = triage("charged twice", ScriptedModel(replies=["```json\n" + GOOD + "\n```"]))
    assert t.summary.startswith("Charged twice")

def test_invalid_reply_is_retried_with_the_error():
    model = ScriptedModel(replies=['{"category": "refunds", "urgency": 4, "summary": "x"}', GOOD])
    t = triage("charged twice", model)
    assert t.category == "billing"
    second_call = " ".join(str(m) for m in model.seen[1])
    assert "category" in second_call, "the retry must tell the model what was wrong"

def test_gives_up_after_two_bad_replies():
    model = ScriptedModel(replies=['{"urgency": 9}', "not json at all"])
    with pytest.raises(ValueError):
        triage("charged twice", model)
    assert model.i == 2, "exactly two model calls, then stop"
