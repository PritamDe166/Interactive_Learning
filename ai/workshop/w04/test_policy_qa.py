from scripted import ScriptedModel
from policy_qa import answer, retrieve, REFUSAL

DOCS = {"refunds.md": "Refunds take 5 working days to reach the original card.",
        "shipping.md": "Shipping is free on orders over Rs 500.",
        "account.md": "Reset your password from the login page."}

def test_retrieve_finds_the_refund_policy_first():
    assert retrieve("How long do refunds take?", DOCS)[0][0] == "refunds.md"

def test_answer_keeps_valid_citations_and_names_the_source():
    r = answer("How long do refunds take?", DOCS, ScriptedModel(replies=["Refunds take 5 working days [1]."]))
    assert r["sources"] == ["refunds.md"] and "[1]" in r["answer"]

def test_an_invented_citation_is_rejected():
    r = answer("How long do refunds take?", DOCS, ScriptedModel(replies=["Refunds take 2 days [7]."]))
    assert r["answer"] == REFUSAL

def test_an_uncited_answer_is_rejected():
    r = answer("How long do refunds take?", DOCS, ScriptedModel(replies=["About a week."]))
    assert r["answer"] == REFUSAL

def test_no_match_means_no_model_call():
    m = ScriptedModel(replies=[])
    assert answer("Do you sell gift cards?", DOCS, m)["answer"] == REFUSAL
    assert m.i == 0
