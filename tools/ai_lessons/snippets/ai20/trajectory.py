from langchain.agents import create_agent
from langchain_core.tools import tool

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return {"1042": "shipped", "1043": "processing"}.get(order_id, "error: not found")

@tool
def cancel_order(order_id: str) -> str:
    """Cancel an order that has not shipped yet."""
    return f"order {order_id} cancelled"

agent = create_agent(model="anthropic:your-model-name", tools=[get_order_status, cancel_order],
                     system_prompt="Check an order's status before you cancel it.")

CASES = [  # question, the tool calls a correct agent makes, in order
    ("Cancel order 1043", [("get_order_status", {"order_id": "1043"}), ("cancel_order", {"order_id": "1043"})]),
    ("Where is 1042?",    [("get_order_status", {"order_id": "1042"})]),
]

def trajectory(messages) -> list[tuple[str, dict]]:
    return [(c["name"], c["args"]) for m in messages if m.type == "ai" for c in m.tool_calls]

exact = tool_hits = tool_total = 0
for question, expected in CASES:
    got = trajectory(agent.invoke({"messages": [("user", question)]})["messages"])
    exact += got == expected                                   # the whole path matches
    tool_hits += sum(1 for step in got if step in expected)    # right tool with right arguments
    tool_total += len(got)
    print(f"{question!r}: {'ok' if got == expected else 'DIFFERENT'} {got}")
print(f"trajectory match {exact}/{len(CASES)}, tool accuracy {tool_hits}/{tool_total}")
