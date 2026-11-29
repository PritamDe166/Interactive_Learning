from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI13, Phase 4: Orchestration with LangGraph, a code guide',
    'summary': 'Build three agent patterns as graphs: a router that delegates, a reflection loop that critiques and revises, and plan-and-execute that recovers from a failed step.',
    'lede': [
        'Most useful agents are one of a few shapes. Learn the shapes, and you can design new agents from parts you already understand.',
        'Each pattern is a graph from AI12 with one job: route the request, improve an answer, or carry out a plan.',
        'You will build all three with stand-in functions, so the control flow runs offline and you can test it, then let a real model route and critique.',
    ],
    'flow_title': 'Three shapes, one graph each',
    'flow': [
        ('Router', 'Classify the request, then send it to one specialist.'),
        ('Reflection', 'Draft, critique, revise, and stop after a fixed number of rounds.'),
        ('Plan and execute', 'Plan steps, run each one, replan when a step fails.'),
    ],
    'concepts': [
        ('When each pattern fits, and what it costs', [
            ('cols', [
                ('Router', [
                    'Use when requests fall into a few clear kinds',
                    'Cost: one classification call, then a specialist',
                    'Fails when a request belongs to two kinds',
                ]),
                ('Reflection', [
                    'Use when quality matters more than speed, and a critique is cheap',
                    'Cost: one extra model call per round',
                    'Fails when the critic is no better than the writer',
                ]),
                ('Plan and execute', [
                    'Use when the task has several dependent steps',
                    'Cost: a plan, plus a call per step, plus replanning',
                    'Fails when the plan is wrong and nothing checks it',
                ]),
            ]),
            ('p', 'Every loop needs a limit. A reflection loop can keep finding faults. A plan can replan forever. Put a counter in the state, as in AI12.'),
        ]),
    ],
    'build_intro': 'Install the package first: `pip install langgraph`. Build `patterns.py` in one file, one step at a time. Steps 1 to 4 run offline, with plain functions standing in for the model; step 5 uses a real model.',
    'steps': [
        {
            'title': 'Step 1: Router with a fallback',
            'do': 'Create `patterns.py`. The router classifies the request into a kind, sends it to one specialist, and sends anything it does not recognise to a fallback, so no request reaches a dead end.',
            'code': '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class RouterState(TypedDict):
    request: str
    kind: str
    answer: str

KINDS = ("billing", "shipping")

def classify(state: RouterState) -> dict:
    text = state["request"].lower()
    for kind in KINDS:
        if kind in text or (kind == "billing" and "refund" in text):
            return {"kind": kind}
    return {"kind": "unknown"}          # the fallback is a kind too

def billing(state: RouterState) -> dict:
    return {"answer": "Billing team: refunds take 5 business days."}

def shipping(state: RouterState) -> dict:
    return {"answer": "Shipping team: orders over 50 dollars ship free."}

def fallback(state: RouterState) -> dict:
    return {"answer": "A person will reply within one working day."}

def route(state: RouterState) -> str:
    return state["kind"] if state["kind"] in KINDS else "unknown"

g = StateGraph(RouterState)
g.add_node("classify", classify)
g.add_node("billing", billing)
g.add_node("shipping", shipping)
g.add_node("unknown", fallback)
g.add_edge(START, "classify")
g.add_conditional_edges("classify", route, {"billing": "billing", "shipping": "shipping", "unknown": "unknown"})
for node in ("billing", "shipping", "unknown"):
    g.add_edge(node, END)
router = g.compile()

for question in ["I need a refund", "Is shipping free?", "My cat is lost"]:
    print(question, "->", router.invoke({"request": question})["answer"])''',
            'expect': 'Three lines: the refund question goes to billing, the shipping question to shipping, and the cat question to the fallback.',
            'checks': [
                'Ask "refund my shipping fee". Two kinds match, and billing wins because it is checked first. Decide whether that is right, and change `classify` if not.',
            ],
        },
        {
            'title': 'Step 2: Reflection with a round limit',
            'do': 'Add a reflection loop: draft, critique, revise. The critic is a plain function here, and it checks a rule: the answer must contain a number. The loop stops when the critic is satisfied or after three rounds.',
            'code': '''class ReflectState(TypedDict):
    draft: str
    critique: str
    rounds: int

MAX_ROUNDS = 3

def write(state: ReflectState) -> dict:
    # the first draft has no number; the revision adds one
    if state.get("critique"):
        return {"draft": "Refunds take 5 business days.", "rounds": state["rounds"] + 1}
    return {"draft": "Refunds take a while.", "rounds": state["rounds"] + 1}

def critique(state: ReflectState) -> dict:
    has_number = any(ch.isdigit() for ch in state["draft"])
    return {"critique": "" if has_number else "Name the number of days."}

def next_step(state: ReflectState) -> str:
    if not state["critique"]:
        return "done"
    if state["rounds"] >= MAX_ROUNDS:
        return "stop"
    return "revise"

r = StateGraph(ReflectState)
r.add_node("write", write)
r.add_node("critique", critique)
r.add_edge(START, "write")
r.add_edge("write", "critique")
r.add_conditional_edges("critique", next_step, {"revise": "write", "done": END, "stop": END})
reflect = r.compile()

final = reflect.invoke({"draft": "", "critique": "", "rounds": 0})
print(final["draft"], "| rounds:", final["rounds"])
assert final["rounds"] == 2 and "5" in final["draft"]''',
            'expect': 'The revised draft with the number, after two rounds. The loop stopped because the critic was satisfied, not because it ran out of rounds.',
            'checks': [
                'Change the revision string in `write` so it has no digit. The critic is then never satisfied. Confirm the loop stops at three rounds.',
                'Explain why the round limit matters more when the critic is a model than when it is a rule.',
            ],
        },
        {
            'title': 'Step 3: Plan and execute, with recovery',
            'do': 'Add a planner, an executor and a recovery step. The planner returns a list of steps. The executor runs them in order. If a step fails, the recovery step replans the remaining work, with a limit on replans.',
            'code': '''class PlanState(TypedDict):
    steps: list
    done: list
    failed: str
    replans: int

MAX_REPLANS = 2

def planner(state: PlanState) -> dict:
    return {"steps": ["find order", "check stock", "send reply"], "replans": state["replans"]}

def executor(state: PlanState) -> dict:
    step = state["steps"][0]
    if step == "check stock" and state["replans"] == 0:
        return {"failed": step}       # the first attempt fails
    return {"done": state["done"] + [step], "steps": state["steps"][1:], "failed": ""}

def recover(state: PlanState) -> dict:
    # retry the failed step, then finish the rest of the plan
    return {"steps": ["check stock again", "send reply"], "failed": "", "replans": state["replans"] + 1}

def after_executor(state: PlanState) -> str:
    if state["failed"]:
        return "recover" if state["replans"] < MAX_REPLANS else "give_up"
    return "finished" if not state["steps"] else "continue"

p = StateGraph(PlanState)
p.add_node("planner", planner)
p.add_node("executor", executor)
p.add_node("recover", recover)
p.add_edge(START, "planner")
p.add_edge("planner", "executor")
p.add_conditional_edges("executor", after_executor,
                        {"recover": "recover", "give_up": END, "finished": END, "continue": "executor"})
p.add_edge("recover", "executor")
plan_run = p.compile()

result = plan_run.invoke({"steps": [], "done": [], "failed": "", "replans": 0})
print("done:", result["done"], "| replans:", result["replans"])
assert result["replans"] == 1 and result["done"][-1] == "send reply"''',
            'expect': 'The done list ends with `send reply`, and replans is 1. The stock check failed once, the recovery replanned, and the run finished.',
            'checks': [
                'Set the replan limit to 0 and run. Confirm the run gives up, and note what the user would see in a real system.',
                'Explain what this recovery step cannot fix: a plan that is wrong from the start. Who should notice that?',
            ],
        },
        {
            'title': 'Step 4: Combine two patterns',
            'do': 'Put the router first, then send refund requests through the reflection loop before they are returned. This is how real agents combine patterns: each pattern handles one concern.',
            'code': '''def billing_with_review(request):
    checked = reflect.invoke({"draft": "", "critique": "", "rounds": 0})
    return checked["draft"]

def billing_reviewed(state: RouterState) -> dict:
    return {"answer": billing_with_review(state["request"])}

combined = StateGraph(RouterState)
combined.add_node("classify", classify)
combined.add_node("billing", billing_reviewed)
combined.add_node("shipping", shipping)
combined.add_node("unknown", fallback)
combined.add_edge(START, "classify")
combined.add_conditional_edges("classify", route, {"billing": "billing", "shipping": "shipping", "unknown": "unknown"})
for node in ("billing", "shipping", "unknown"):
    combined.add_edge(node, END)
combined_app = combined.compile()
print(combined_app.invoke({"request": "I need a refund"})["answer"])''',
            'expect': 'The billing answer, now produced by the reflection loop. The router and the loop are separate graphs, so each can be tested alone.',
            'checks': [
                'Explain why the router and the reflection loop should be tested separately, before they are combined.',
            ],
        },
        {
            'title': 'Step 5: A model as the router and the critic',
            'do': 'Replace the keyword classifier and the rule-based critic with model calls. `with_structured_output` forces the model to answer in your Pydantic shape, so the graph can branch on a field instead of parsing text. Install `langchain` and a provider package (for example `langchain-anthropic`), set your key, and put a model name from your provider’s list in place of `your-model-name`. No key yet? Swap in the workshop’s `ScriptedModel`.',
            'code': snip('ai13/model_patterns.py'),
            'expect': '`billing | rounds: 2 | ...`: the router picked billing, the first draft was sent back with feedback, the rewrite was approved. A request about a lost cat stops at the router with kind `unknown`.',
            'checks': [
                'Set the round limit to 1 and confirm a rejected draft still ends the run.',
                'Print the `Route` and `Critique` objects. Explain why a typed object is safer to branch on than free text.',
            ],
        },
    ],
    'done': [
        'You can name the three patterns, and the situation each one fits.',
        'Each loop has a limit: a round count or a replan count.',
        'Your router sends every request somewhere, including the unknown ones.',
        'You can explain why patterns combine well when each one handles one concern.',
    ],
    'cheat': [
        ('Requests land in the wrong specialist', 'The classifier is too loose. Test it on a list of real requests before you add specialists'),
        ('A reflection loop costs a lot and changes little', 'The critic is too strict, or it checks the wrong thing. Give the critic a concrete rule'),
        ('A plan runs in the wrong order', 'The planner has no check on dependencies. Add the dependency to the plan, or check each step before running it'),
        ('An agent loops between two nodes', 'Add a counter in the state and a limit in the conditional edge (AI12, step 3)'),
        ('The combined agent is hard to debug', 'Test each graph alone, then combine. Name nodes after what they do'),
    ],
    'quiz': [
        ('What is the cost of the reflection pattern, and when is it worth it?', 'One extra model call per round, plus latency. It is worth it when quality matters more than speed and the critique is reliable.'),
        ('Why does a router need a fallback route?', 'A request that matches no specialist would otherwise have no next node. The fallback keeps every request moving to an answer.'),
        ('What does the replan limit protect against?', 'A plan that keeps failing. Without the limit the agent keeps replanning and spending money on the same failure.'),
        ('Why test each pattern alone before combining them?', 'A combined graph fails in more places, and a bug in one pattern is hard to see inside the other. Each graph is small enough to test directly.'),
    ],
    'sources': 'Sources: the agent design patterns described in the LangGraph documentation (routing, reflection and plan-and-execute examples). Every model call in this lesson is a stand-in function, so the graphs run offline.',
}
