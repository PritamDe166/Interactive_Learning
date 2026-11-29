from langchain.chat_models import init_chat_model
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from orders import get_order_status as lookup

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return lookup(order_id)

TOOLS = {"get_order_status": get_order_status}
model = init_chat_model("anthropic:your-model-name", temperature=0).bind_tools([get_order_status])

question = ("user", "Where are orders 1042 and 1043?")
reply = model.invoke([question])
print(len(reply.tool_calls), "tool calls")                  # often 2: one per order, in one reply

results = [ToolMessage(content=TOOLS[call["name"]].invoke(call["args"]), tool_call_id=call["id"])
           for call in reply.tool_calls]                    # one result per call, matched by id
final = model.invoke([question, reply, *results])
print(final.content)
