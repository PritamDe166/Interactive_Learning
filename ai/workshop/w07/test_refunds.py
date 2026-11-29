from scripted import ScriptedModel, tool_call
import refunds as rf

def setup_function():
    rf.REFUNDS.clear()

def script():
    return ScriptedModel(replies=[tool_call("issue_refund", order_id="1042", amount=2000), "Done."])

def test_a_refund_waits_for_approval():
    agent = rf.build_agent(script())
    pending = rf.request(agent, "Order 1042 arrived broken", "t1")
    assert pending["name"] == "issue_refund" and pending["args"]["amount"] == 2000
    assert rf.REFUNDS == [], "nothing may be paid before approval"

def test_approve_pays_the_requested_amount():
    agent = rf.build_agent(script()); rf.request(agent, "broken", "t2")
    rf.decide(agent, "t2", "approve")
    assert rf.REFUNDS == [("1042", 2000)]

def test_edit_pays_the_edited_amount():
    agent = rf.build_agent(script()); rf.request(agent, "broken", "t3")
    rf.decide(agent, "t3", "edit", amount=1500)
    assert rf.REFUNDS == [("1042", 1500)]

def test_reject_pays_nothing():
    agent = rf.build_agent(script()); rf.request(agent, "broken", "t4")
    rf.decide(agent, "t4", "reject", reason="Needs a photo")
    assert rf.REFUNDS == []
