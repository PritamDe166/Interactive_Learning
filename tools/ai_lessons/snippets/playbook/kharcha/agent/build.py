# agent/build.py: rung 4, a tool-calling agent; delete waits for a person.
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, ModelCallLimitMiddleware
from langgraph.checkpoint.memory import InMemorySaver      # Postgres saver in production
from kharcha.tools.expense_tools import add_expenses, query_spend, delete_expense


def build_agent(model):
    return create_agent(
        model,
        tools=[add_expenses, query_spend, delete_expense],
        system_prompt="You log and query the user's expenses. Today is 2026-12-05. Amounts are INR.",
        middleware=[
            HumanInTheLoopMiddleware(interrupt_on={"delete_expense": True}),   # risk: irreversible
            ModelCallLimitMiddleware(run_limit=6),                             # hard limit on the loop
        ],
        checkpointer=InMemorySaver(),
    )
