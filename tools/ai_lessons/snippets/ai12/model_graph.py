from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return {"1042": "shipped, arriving Thursday"}.get(order_id, f"error: no order with id {order_id}")

tools = [get_order_status]
model = init_chat_model("anthropic:your-model-name", temperature=0).bind_tools(tools)

def call_model(state: MessagesState) -> dict:
    return {"messages": [model.invoke(state["messages"])]}     # appended, thanks to the reducer

g = StateGraph(MessagesState)                                  # state = {"messages": [...]}
g.add_node("model", call_model)
g.add_node("tools", ToolNode(tools))                           # runs every tool call in the last message
g.add_edge(START, "model")
g.add_conditional_edges("model", tools_condition)              # tool calls -> "tools", none -> END
g.add_edge("tools", "model")                                   # results go back to the model
agent = g.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "t-1"}}
for update in agent.stream({"messages": [("user", "Where is order 1042?")]}, config, stream_mode="updates"):
    for node, out in update.items():
        print(node, "->", out["messages"][-1].content or out["messages"][-1].tool_calls)
