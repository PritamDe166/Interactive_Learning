from typing import Literal
from pydantic import BaseModel
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition

DOCS = {"policy.md": "Refunds take 5 business days to reach the original card.",
        "shipping.md": "Shipping is free on orders over 50 dollars."}

@tool
def search_docs(query: str) -> str:
    """Search the help-centre documents. Use for any question about policy."""
    hits = [f"[{name}] {text}" for name, text in DOCS.items()
            if any(w in text.lower() for w in query.lower().split() if len(w) > 3)]
    return "\n".join(hits) or "no matches"

model = init_chat_model("anthropic:your-model-name", temperature=0)

class Grade(BaseModel):
    """Whether the retrieved text answers the question."""
    relevant: Literal["yes", "no"]

def agent(state: MessagesState) -> dict:          # decides: search, or answer directly
    return {"messages": [model.bind_tools([search_docs]).invoke(state["messages"])]}

def grade(state: MessagesState) -> str:            # routes after every search
    question, found = state["messages"][0].content, state["messages"][-1].content
    tries = sum(1 for m in state["messages"] if m.type == "tool")
    verdict = model.with_structured_output(Grade).invoke(
        f"Question: {question}\nRetrieved: {found}\nDoes the text answer the question?")
    if verdict.relevant == "yes":
        return "answer"
    return "rewrite" if tries < 3 else "give_up"   # the retry limit

def rewrite(state: MessagesState) -> dict:
    better = model.invoke(f"Rewrite this as a search query with the words a policy document would use: "
                          f"{state['messages'][0].content}").content
    return {"messages": [HumanMessage(f"Search again with: {better}")]}

def answer(state: MessagesState) -> dict:
    reply = model.invoke(f"Answer from this text only and cite the file in brackets.\n"
                         f"Question: {state['messages'][0].content}\nText: {state['messages'][-1].content}")
    return {"messages": [reply]}

def give_up(state: MessagesState) -> dict:
    return {"messages": [("ai", "I could not find that in the documents.")]}

g = StateGraph(MessagesState)
for name, fn in [("agent", agent), ("rewrite", rewrite), ("answer", answer), ("give_up", give_up)]:
    g.add_node(name, fn)
g.add_node("search", ToolNode([search_docs]))
g.add_edge(START, "agent")
g.add_conditional_edges("agent", tools_condition, {"tools": "search", END: END})
g.add_conditional_edges("search", grade, {"answer": "answer", "rewrite": "rewrite", "give_up": "give_up"})
g.add_edge("rewrite", "agent")
g.add_edge("answer", END)
g.add_edge("give_up", END)
app = g.compile()

out = app.invoke({"messages": [("user", "When do I get my money back?")]})
print(out["messages"][-1].content)
