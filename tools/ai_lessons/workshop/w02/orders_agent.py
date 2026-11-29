from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_core.tools import tool

ORDERS = {"1042": "shipped", "1043": "processing"}

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its numeric order ID."""
    if order_id not in ORDERS:
        return f"error: no order with id {order_id}"
    return ORDERS[order_id]

@tool
def cancel_order(order_id: str) -> str:
    """Cancel an order that has not shipped yet. Only when the customer asks to cancel."""
    status = ORDERS.get(order_id)
    if status is None:
        return f"error: no order with id {order_id}"
    if status == "shipped":
        return "error: order already shipped, cannot cancel"
    ORDERS[order_id] = "cancelled"
    return f"order {order_id} cancelled"

def build_agent(model, max_model_calls: int = 6):
    return create_agent(
        model=model,
        tools=[get_order_status, cancel_order],
        system_prompt="You handle order questions. Always use the tools; never guess a status.",
        middleware=[ModelCallLimitMiddleware(run_limit=max_model_calls, exit_behavior="end")],
    )

def ask(agent, question: str) -> str:
    return agent.invoke({"messages": [("user", question)]})["messages"][-1].content
