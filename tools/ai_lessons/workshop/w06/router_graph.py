from typing import Literal, TypedDict
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END

class Route(BaseModel):
    team: Literal["billing", "technical", "general"]

class Review(BaseModel):
    approved: bool
    feedback: str = ""

class State(TypedDict):
    request: str
    team: str
    draft: str
    feedback: str
    rounds: int

def build_graph(model, max_rounds: int = 2):
    router, critic = model.with_structured_output(Route), model.with_structured_output(Review)

    def classify(s): return {"team": router.invoke(f"Which team handles: {s['request']}").team}
    def write(s):
        extra = f"\nImprove it: {s['feedback']}" if s["feedback"] else ""
        return {"draft": model.invoke(f"As the {s['team']} team, reply to: {s['request']}{extra}").content,
                "rounds": s["rounds"] + 1}
    def review(s):
        r = critic.invoke(f"Review this reply to '{s['request']}': {s['draft']}")
        return {"feedback": "" if r.approved else (r.feedback or "improve it")}
    def after_review(s): return "done" if not s["feedback"] or s["rounds"] >= max_rounds else "again"

    g = StateGraph(State)
    g.add_node("classify", classify); g.add_node("write", write); g.add_node("review", review)
    g.add_edge(START, "classify"); g.add_edge("classify", "write"); g.add_edge("write", "review")
    g.add_conditional_edges("review", after_review, {"again": "write", "done": END})
    return g.compile()

def run(graph, request: str) -> dict:
    return graph.invoke({"request": request, "team": "", "draft": "", "feedback": "", "rounds": 0})
