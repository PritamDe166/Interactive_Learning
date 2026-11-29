from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

REFUNDS: list[tuple[str, int]] = []          # what actually got paid

@tool
def issue_refund(order_id: str, amount: int) -> str:
    """Refund a customer order. Amount in rupees."""
    REFUNDS.append((order_id, amount))
    return f"refunded Rs {amount} for order {order_id}"

def build_agent(model):
    return create_agent(model=model, tools=[issue_refund],
                        system_prompt="You process refunds for damaged orders.",
                        checkpointer=InMemorySaver(),
                        middleware=[HumanInTheLoopMiddleware(
                            interrupt_on={"issue_refund": {"allowed_decisions": ["approve", "edit", "reject"]}})])

def request(agent, text: str, thread_id: str) -> dict:
    """Start a run; returns the pending refund for review, or None if nothing needs approval."""
    r = agent.invoke({"messages": [("user", text)]}, {"configurable": {"thread_id": thread_id}})
    return r["__interrupt__"][0].value["action_requests"][0] if "__interrupt__" in r else None

def decide(agent, thread_id: str, decision: str, amount: int | None = None, reason: str = "") -> str:
    if decision == "edit":
        d = {"type": "edit", "edited_action": {"name": "issue_refund",
             "args": {**pending_args(agent, thread_id), "amount": amount}}}
    elif decision == "reject":
        d = {"type": "reject", "message": reason or "Refund rejected by reviewer"}
    else:
        d = {"type": "approve"}
    r = agent.invoke(Command(resume={"decisions": [d]}), {"configurable": {"thread_id": thread_id}})
    return r["messages"][-1].content

def pending_args(agent, thread_id: str) -> dict:
    state = agent.get_state({"configurable": {"thread_id": thread_id}})
    return state.interrupts[0].value["action_requests"][0]["args"]
