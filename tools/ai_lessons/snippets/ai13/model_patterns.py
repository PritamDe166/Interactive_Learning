from typing import Literal, TypedDict
from pydantic import BaseModel, Field
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, END

model = init_chat_model("anthropic:your-model-name", temperature=0)

class Route(BaseModel):
    """Which team should handle the request."""
    kind: Literal["billing", "shipping", "unknown"] = Field(description="unknown if neither team fits")

class Critique(BaseModel):
    """A reviewer's verdict on a draft reply."""
    approved: bool
    feedback: str = Field(description="what to fix; empty if approved")

router_llm = model.with_structured_output(Route)       # the model must answer in this shape
critic_llm = model.with_structured_output(Critique)

class State(TypedDict):
    request: str
    kind: str
    draft: str
    feedback: str
    rounds: int

def classify(state: State) -> dict:
    return {"kind": router_llm.invoke(f"Classify this support request: {state['request']}").kind}

def write(state: State) -> dict:
    prompt = f"Reply to: {state['request']}\nFix this: {state['feedback']}" if state["feedback"] else f"Reply to: {state['request']}"
    return {"draft": model.invoke(prompt).content, "rounds": state["rounds"] + 1}

def review(state: State) -> dict:
    c = critic_llm.invoke(f"Review this reply to '{state['request']}':\n{state['draft']}")
    return {"feedback": "" if c.approved else c.feedback}

def after_review(state: State) -> str:
    return "done" if not state["feedback"] or state["rounds"] >= 2 else "rewrite"   # round limit

g = StateGraph(State)
g.add_node("classify", classify)
g.add_node("write", write)
g.add_node("review", review)
g.add_edge(START, "classify")
g.add_conditional_edges("classify", lambda s: "write" if s["kind"] != "unknown" else "end",
                        {"write": "write", "end": END})
g.add_edge("write", "review")
g.add_conditional_edges("review", after_review, {"rewrite": "write", "done": END})
app = g.compile()

out = app.invoke({"request": "I was charged twice for order 1042", "kind": "", "draft": "", "feedback": "", "rounds": 0})
print(out["kind"], "| rounds:", out["rounds"], "|", out["draft"])
