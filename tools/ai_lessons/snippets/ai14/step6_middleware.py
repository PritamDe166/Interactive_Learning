from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

@tool
def issue_refund(order_id: str, amount: int) -> str:
    """Refund a customer order. Amount in rupees."""
    return f"refunded Rs {amount} for order {order_id}"

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return "delivered, damaged in transit"

agent = create_agent(
    model="anthropic:your-model-name",
    tools=[get_order_status, issue_refund],
    system_prompt="You handle refunds for damaged orders.",
    checkpointer=InMemorySaver(),                  # needed: a paused run must be saved somewhere
    middleware=[HumanInTheLoopMiddleware(interrupt_on={
        "issue_refund": {"allowed_decisions": ["approve", "edit", "reject"]},   # pause before refunds
        "get_order_status": False,                                              # look-ups run freely
    })],
)

config = {"configurable": {"thread_id": "ticket-88"}}
result = agent.invoke({"messages": [{"role": "user", "content": "Order 1042 arrived broken. Refund it."}]}, config)

request = result["__interrupt__"][0].value["action_requests"][0]
print("waiting for approval:", request["name"], request["args"])

# later, perhaps from another process: the reviewer lowers the amount
result = agent.invoke(Command(resume={"decisions": [
    {"type": "edit", "edited_action": {"name": "issue_refund", "args": {"order_id": "1042", "amount": 1500}}},
]}), config)
print(result["messages"][-2].content)   # the tool result
print(result["messages"][-1].content)   # the model's reply
