from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_core.tools import tool

@tool
def search_policy(topic: str) -> str:
    """Search the support policy for a topic such as refunds or shipping."""
    return {"refunds": "Refunds take 5 working days.", "shipping": "Free shipping over Rs 500."}.get(topic, "nothing found")

researcher = create_agent(
    model="anthropic:your-model-name", tools=[search_policy],
    system_prompt="Find the facts needed to answer. Reply with the facts only, with no greeting.")
writer = create_agent(
    model="anthropic:your-model-name", tools=[],
    system_prompt="Write a short, friendly reply to the customer from the facts you are given.")

@tool
def research(question: str) -> str:
    """Ask the research agent to find policy facts for a question."""
    return researcher.invoke({"messages": [("user", question)]})["messages"][-1].content

@tool
def write_reply(question: str, facts: str) -> str:
    """Ask the writer agent to draft the customer reply from facts."""
    return writer.invoke({"messages": [("user", f"Question: {question}\nFacts: {facts}")]})["messages"][-1].content

supervisor = create_agent(
    model="anthropic:your-model-name",
    tools=[research, write_reply],                         # the workers, as tools
    system_prompt="Answer customer questions. Research first, then have the writer draft the reply, then return it.",
    middleware=[ModelCallLimitMiddleware(run_limit=6, exit_behavior="end")],   # the turn limit from step 3
)

result = supervisor.invoke({"messages": [("user", "How long do refunds take?")]})
print(result["messages"][-1].content)
