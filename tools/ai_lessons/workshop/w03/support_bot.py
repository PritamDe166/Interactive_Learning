from dataclasses import dataclass
from langchain.agents import create_agent
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

@dataclass
class Context:
    user_id: str

@tool
def remember(key: str, value: str, runtime: ToolRuntime) -> str:
    """Save a lasting fact about the current user, such as their plan or preferred contact."""
    runtime.store.put(("users", runtime.context.user_id), key, {"value": value})
    return f"saved {key}"

@tool
def recall(key: str, runtime: ToolRuntime) -> str:
    """Read a saved fact about the current user."""
    item = runtime.store.get(("users", runtime.context.user_id), key)
    return item.value["value"] if item else "unknown"

def build_bot(model, store=None):
    return create_agent(model=model, tools=[remember, recall],
                        system_prompt="You are a support assistant. Save lasting facts with remember.",
                        checkpointer=InMemorySaver(), store=store or InMemoryStore(), context_schema=Context)

def chat(bot, text: str, user_id: str, thread_id: str) -> dict:
    return bot.invoke({"messages": [("user", text)]},
                      {"configurable": {"thread_id": thread_id}}, context=Context(user_id=user_id))
