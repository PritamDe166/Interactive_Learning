from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_core.tools import tool

def build_team(supervisor_model, researcher_model, writer_model, search_policy, max_calls: int = 6):
    researcher = create_agent(model=researcher_model, tools=[search_policy],
                              system_prompt="Find the facts. Reply with facts only.")
    writer = create_agent(model=writer_model, tools=[],
                          system_prompt="Write a short, friendly customer reply from the facts.")

    @tool
    def research(question: str) -> str:
        """Ask the research agent for policy facts."""
        return researcher.invoke({"messages": [("user", question)]})["messages"][-1].content

    @tool
    def write_reply(question: str, facts: str) -> str:
        """Ask the writer agent to draft the reply from facts."""
        return writer.invoke({"messages": [("user", f"Q: {question}\nFacts: {facts}")]})["messages"][-1].content

    return create_agent(model=supervisor_model, tools=[research, write_reply],
                        system_prompt="Research first, then have the writer draft, then return the draft.",
                        middleware=[ModelCallLimitMiddleware(run_limit=max_calls, exit_behavior="end")])
