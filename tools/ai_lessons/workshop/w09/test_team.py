from langchain_core.tools import tool
from scripted import ScriptedModel, tool_call
from team import build_team

@tool
def search_policy(topic: str) -> str:
    """Search the support policy."""
    return "Refunds take 5 working days." if "refund" in topic else "nothing found"

def test_supervisor_uses_both_workers_in_order():
    sup = ScriptedModel(replies=[tool_call("research", question="refund time"),
                                 tool_call("write_reply", question="refund time", facts="5 working days"),
                                 "Your refund arrives within 5 working days."])
    res = ScriptedModel(replies=[tool_call("search_policy", topic="refunds"), "Refunds take 5 working days."])
    wri = ScriptedModel(replies=["Your refund arrives within 5 working days."])
    out = build_team(sup, res, wri, search_policy).invoke({"messages": [("user", "How long do refunds take?")]})
    names = [c["name"] for m in out["messages"] if m.type == "ai" for c in m.tool_calls]
    assert names == ["research", "write_reply"] and res.i == 2 and wri.i == 1

def test_a_looping_supervisor_is_capped():
    sup = ScriptedModel(replies=[tool_call("research", call_id=f"r{i}", question="x") for i in range(20)])
    res = ScriptedModel(replies=["nothing"] * 20)
    build_team(sup, res, ScriptedModel(replies=[]), search_policy, max_calls=4).invoke({"messages": [("user", "?")]})
    assert sup.i == 4
