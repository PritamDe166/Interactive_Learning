from scripted import ScriptedModel, tool_call
import orders_agent as oa

def setup_function():
    oa.ORDERS.update({"1042": "shipped", "1043": "processing"})

def tool_results(agent_messages):
    return [m.content for m in agent_messages if m.type == "tool"]

def test_answers_from_the_tool():
    m = ScriptedModel(replies=[tool_call("get_order_status", order_id="1042"), "Order 1042 has shipped."])
    r = oa.build_agent(m).invoke({"messages": [("user", "Where is 1042?")]})
    assert tool_results(r["messages"]) == ["shipped"]

def test_cannot_cancel_a_shipped_order():
    m = ScriptedModel(replies=[tool_call("cancel_order", order_id="1042"), "Sorry, it has shipped."])
    r = oa.build_agent(m).invoke({"messages": [("user", "Cancel 1042")]})
    assert "already shipped" in tool_results(r["messages"])[0]
    assert oa.ORDERS["1042"] == "shipped"

def test_cancels_a_processing_order():
    m = ScriptedModel(replies=[tool_call("cancel_order", order_id="1043"), "Done."])
    oa.build_agent(m).invoke({"messages": [("user", "Cancel 1043")]})
    assert oa.ORDERS["1043"] == "cancelled"

def test_unknown_order_is_an_error_message_not_an_exception():
    m = ScriptedModel(replies=[tool_call("get_order_status", order_id="9999"), "I can't find it."])
    r = oa.build_agent(m).invoke({"messages": [("user", "Where is 9999?")]})
    assert tool_results(r["messages"])[0].startswith("error:")

def test_a_stuck_model_is_stopped():
    m = ScriptedModel(replies=[tool_call("get_order_status", call_id=f"c{i}", order_id="1042") for i in range(20)])
    oa.build_agent(m, max_model_calls=6).invoke({"messages": [("user", "Where is 1042?")]})
    assert m.i == 6, f"expected 6 model calls, got {m.i}"
