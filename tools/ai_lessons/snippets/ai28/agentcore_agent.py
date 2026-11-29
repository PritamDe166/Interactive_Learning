from bedrock_agentcore.runtime import BedrockAgentCoreApp
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return {"1042": "shipped, arriving Thursday"}.get(order_id, f"error: no order with id {order_id}")

model = init_chat_model("your-model-id", model_provider="bedrock_converse",   # a Bedrock model
                        region_name="us-east-1", temperature=0)
agent = create_agent(model=model, tools=[get_order_status],
                     system_prompt="You answer order questions. Use the tool; never guess a status.")

app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload: dict) -> dict:                 # AgentCore calls this for every request
    result = agent.invoke({"messages": [("user", payload.get("prompt", ""))]})
    return {"answer": result["messages"][-1].content}

if __name__ == "__main__":
    app.run()                                      # http://localhost:8080/invocations, same as in AWS
