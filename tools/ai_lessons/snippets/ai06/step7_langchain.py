from dataclasses import dataclass
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()                        # long-term: facts by key, shared by every conversation
store.put(("users", "u-17"), "plan", {"value": "Gold"})

@dataclass
class Context:
    user_id: str                               # who is asking; passed in on every call

@tool
def get_user_fact(key: str, runtime: ToolRuntime) -> str:
    """Read a saved fact about the current user, such as their plan."""
    item = runtime.store.get(("users", runtime.context.user_id), key)
    return item.value["value"] if item else "unknown"

agent = create_agent(
    model="anthropic:your-model-name",
    tools=[get_user_fact],
    system_prompt="You are a support assistant.",
    checkpointer=InMemorySaver(),              # short-term: the conversation, saved per thread_id
    store=store,
    context_schema=Context,
    middleware=[SummarizationMiddleware(
        model="anthropic:your-small-model",    # a cheap model writes the summaries
        trigger=("messages", 8),               # summarise once 8 messages pile up
        keep=("messages", 4),                  # keep the newest 4 word for word
    )],
)

config = {"configurable": {"thread_id": "chat-1"}}       # one thread per conversation
reply = agent.invoke({"messages": [{"role": "user", "content": "Which plan am I on?"}]},
                     config, context=Context(user_id="u-17"))
print(reply["messages"][-1].content)
