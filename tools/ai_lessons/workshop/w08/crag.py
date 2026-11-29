from typing import Literal, TypedDict
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END

class Grade(BaseModel):
    relevant: Literal["yes", "no"]

class State(TypedDict):
    question: str
    query: str
    context: str
    attempts: int
    answer: str

REFUSAL = "I can't find that in the documents."

def build_graph(model, search, max_attempts: int = 3):
    """search(query) -> str of retrieved text ('' when nothing matches)."""
    grader = model.with_structured_output(Grade)

    def retrieve(s): return {"context": search(s["query"]), "attempts": s["attempts"] + 1}
    def route(s):
        if s["context"] and grader.invoke(f"Q: {s['question']}\nText: {s['context']}\nRelevant?").relevant == "yes":
            return "generate"
        return "rewrite" if s["attempts"] < max_attempts else "give_up"
    def rewrite(s):
        return {"query": model.invoke(f"Rewrite as a search query using policy words: {s['question']}").content}
    def generate(s):
        return {"answer": model.invoke(f"Answer only from this text: {s['context']}\nQ: {s['question']}").content}
    def give_up(s): return {"answer": REFUSAL}

    g = StateGraph(State)
    for name, fn in [("retrieve", retrieve), ("rewrite", rewrite), ("generate", generate), ("give_up", give_up)]:
        g.add_node(name, fn)
    g.add_edge(START, "retrieve")
    g.add_conditional_edges("retrieve", route, {"generate": "generate", "rewrite": "rewrite", "give_up": "give_up"})
    g.add_edge("rewrite", "retrieve"); g.add_edge("generate", END); g.add_edge("give_up", END)
    return g.compile()

def ask(graph, question: str) -> dict:
    return graph.invoke({"question": question, "query": question, "context": "", "attempts": 0, "answer": ""})
