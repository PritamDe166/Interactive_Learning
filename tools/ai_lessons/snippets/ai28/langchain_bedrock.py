from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return {"1042": "shipped, arriving Thursday"}.get(order_id, f"error: no order with id {order_id}")

model = init_chat_model("your-model-id", model_provider="bedrock_converse",   # uses your AWS credentials
                        region_name="us-east-1", temperature=0)
agent = create_agent(model=model, tools=[get_order_status],
                     system_prompt="You answer order questions. Use the tool; never guess a status.")

result = agent.invoke({"messages": [("user", "Where is order 1042?")]})
print(result["messages"][-1].content)
