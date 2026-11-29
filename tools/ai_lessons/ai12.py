from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI12, Phase 4: Orchestration with LangGraph, a code guide',
    'summary': 'Model an agent as a graph: state flows through nodes, edges decide the next node, and conditional routing and loops make the control flow visible and testable.',
    'lede': [
        'A plain agent loop hides its decisions inside a model call. A LangGraph graph writes them down: each step is a node, each decision is an edge.',
        'You get state you can inspect, branches you can test without a model, and a place to pause and resume (AI14).',
        'You will build a two-branch router, add a retry loop with a limit, and turn on checkpointing. The steps run offline.',
    ],
    'flow_title': 'A LangGraph graph, in four parts',
    'flow': [
        ('State', 'One typed dictionary that every node reads and updates.'),
        ('Nodes', 'Plain Python functions. Each returns only the fields it changes.'),
        ('Edges', 'Fixed arrows from one node to the next.'),
        ('Conditional edges', 'A function that reads the state and names the next node.'),
    ],
    'concepts': [
        ('State, nodes and edges, and why a graph over a loop', [
            ('cols', [
                ('State', [
                    'A TypedDict: the shared memory of one run',
                    'Each node returns a partial update, and LangGraph merges it',
                ]),
                ('Nodes and edges', [
                    'A node is a function from state to a partial update',
                    'An edge says which node runs next; START and END mark the ends',
                ]),
            ]),
            ('p', 'Because state is explicit, you can test any node by calling it with a dictionary. No model is needed for the routing logic.'),
            ('ul', [
                'Branches are visible: you can point to the node that answered, and why.',
                'Loops have a shape you can read: a retry edge with a counter in the state.',
                'Checkpoints can save state between steps, so a run can pause and resume (AI14).',
                'Cost: more code than a loop for a simple task. Use a graph when the flow has real decisions.',
            ]),
        ]),
    ],
    'build_intro': 'Install the package first: `pip install langgraph`. Build `graph_basics.py` in one file, one step at a time. Steps 1 to 6 run offline with plain Python functions as nodes; step 7 puts a real model in the graph.',
    'steps': [
        {
            'title': 'Step 1: A two-branch router',
            'do': 'Create `graph_basics.py`. The classifier writes a route into the state. A conditional edge reads the route and picks the next node.',
            'code': '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    question: str
    route: str
    answer: str

def classify(state: State) -> dict:
    return {"route": "refund" if "refund" in state["question"].lower() else "other"}

def refund_answer(state: State) -> dict:
    return {"answer": "Refunds take 5 business days."}

def other_answer(state: State) -> dict:
    return {"answer": "Let me look into that for you."}

def pick_route(state: State) -> str:
    return state["route"]

graph = StateGraph(State)
graph.add_node("classify", classify)
graph.add_node("refund", refund_answer)
graph.add_node("other", other_answer)
graph.add_edge(START, "classify")
graph.add_conditional_edges("classify", pick_route, {"refund": "refund", "other": "other"})
graph.add_edge("refund", END)
graph.add_edge("other", END)
app = graph.compile()

print(app.invoke({"question": "How do refunds work?"}))
print(app.invoke({"question": "Where is my cat?"}))''',
            'expect': 'Two dictionaries. The first has route `refund` and the refund answer. The second has route `other` and the fallback answer.',
            'checks': [
                'Call `classify` on its own with a dictionary, and check its output without running the graph. Explain why that is useful in a test.',
                'Rename the route `refund` to `refunds` in the classifier but not in the mapping. The error is a KeyError naming refunds, raised by the routing function, not by LangGraph.',
            ],
        },
        {
            'title': 'Step 2: State that accumulates',
            'do': 'Add a `log` field whose updates are appended, not replaced. Each node adds one line to it. The `Annotated` type tells LangGraph how to merge.',
            'code': '''import operator
from typing import Annotated

class LoggedState(TypedDict):
    question: str
    log: Annotated[list, operator.add]   # node updates are appended to this list

def start_log(state: LoggedState) -> dict:
    return {"log": ["classified"]}

def answer_log(state: LoggedState) -> dict:
    return {"log": ["answered"]}

g2 = StateGraph(LoggedState)
g2.add_node("start", start_log)
g2.add_node("answer", answer_log)
g2.add_edge(START, "start")
g2.add_edge("start", "answer")
g2.add_edge("answer", END)
result = g2.compile().invoke({"question": "hi", "log": []})
print(result["log"])
assert result["log"] == ["classified", "answered"]
print("log check passed")''',
            'expect': '`[\'classified\', \'answered\']` and then `log check passed`. Without the `Annotated` line the second node would overwrite the first.',
            'checks': [
                'Remove `Annotated[list, operator.add]` and use a plain `list`. Run it, and explain what the log contains now.',
            ],
        },
        {
            'title': 'Step 3: A retry loop with a limit',
            'do': 'Add a loop: a node that tries an operation, and an edge that goes back to it until it succeeds or the attempt count reaches a limit. The limit lives in the state, so the loop cannot run forever.',
            'code': '''class RetryState(TypedDict):
    attempts: int
    done: bool

MAX_ATTEMPTS = 3

def try_lookup(state: RetryState) -> dict:
    attempts = state["attempts"] + 1
    # pretend the lookup succeeds on the second attempt
    return {"attempts": attempts, "done": attempts >= 2}

def after_try(state: RetryState) -> str:
    if state["done"]:
        return "finish"
    if state["attempts"] >= MAX_ATTEMPTS:
        return "give_up"
    return "retry"

def finish(state: RetryState) -> dict:
    return {}

def give_up(state: RetryState) -> dict:
    return {"done": False}

g3 = StateGraph(RetryState)
g3.add_node("try", try_lookup)
g3.add_node("finish", finish)
g3.add_node("give_up", give_up)
g3.add_edge(START, "try")
g3.add_conditional_edges("try", after_try, {"retry": "try", "finish": "finish", "give_up": "give_up"})
g3.add_edge("finish", END)
g3.add_edge("give_up", END)
print(g3.compile().invoke({"attempts": 0, "done": False}))''',
            'expect': 'The result shows `attempts: 2` and `done: True`. The loop ran twice and stopped.',
            'checks': [
                'Make the lookup never succeed by changing `attempts >= 2` to `attempts >= 99`. Confirm the run stops at MAX_ATTEMPTS, with `done: False`.',
                'Explain what would happen to the loop if `after_try` had no limit check, and what would stop it.',
            ],
        },
        {
            'title': 'Step 4: Checkpoints remember a run',
            'do': 'Compile the router with an in-memory checkpointer and a thread ID. Run it once, then read the saved state back. A real system uses a database checkpointer, but the interface is the same.',
            'code': '''from langgraph.checkpoint.memory import InMemorySaver

app_saved = graph.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "customer-7"}}
app_saved.invoke({"question": "How do refunds work?"}, config)
saved = app_saved.get_state(config)
print("saved answer:", saved.values["answer"])
print("next nodes:", saved.next)''',
            'expect': 'The saved answer is the refund answer. `next nodes` is empty, because the run has finished.',
            'checks': [
                'Run again with a different `thread_id`, and confirm the first thread’s state is unchanged.',
                'Explain why the thread ID, not the question, identifies a conversation or a run.',
            ],
        },
        {
            'title': 'Step 5: Break it: a node with no way out',
            'do': 'Point one edge at a node name that does not exist, a typo. Compile the graph and read the error. Then fix the typo. A node with no outgoing edge compiles without error and simply ends its branch, so check the edges by eye as well.',
            'code': '''broken = StateGraph(State)
broken.add_node("classify", classify)
broken.add_node("refund", refund_answer)
broken.add_edge(START, "classify")
broken.add_edge("classify", "refnd")   # typo: no node called "refnd"
try:
    broken.compile()
    print("compiled: this should not happen")
except ValueError as e:
    print("caught at compile time:", str(e)[:60])''',
            'expect': 'The error is raised when the graph is compiled, not when it runs. The line prints the error text, which names the unknown node.',
            'checks': [
                'Fix the typo and confirm it compiles.',
                'Explain why an agent with no path to the end is a bug you want caught before any model call.',
            ],
        },
        {
            'title': 'Step 6: Test a node without the graph',
            'do': 'Write three tests for `classify` and `after_try`. Each test calls a function with a dictionary. No graph and no model are needed.',
            'code': '''assert classify({"question": "refund please", "route": "", "answer": ""})["route"] == "refund"
assert classify({"question": "hello", "route": "", "answer": ""})["route"] == "other"
assert after_try({"attempts": 1, "done": False}) == "retry"
assert after_try({"attempts": 3, "done": False}) == "give_up"
print("node tests passed")''',
            'expect': '`node tests passed`.',
            'checks': [
                'Add a test for the edge case: a question in capital letters, such as "REFUND". Does it route correctly?',
            ],
        },
        {
            'title': 'Step 7: Put a model in the graph',
            'do': 'Everything so far used plain functions as nodes. A real agent graph has a **model node** that may ask for tools, a **tool node** that runs them, and a conditional edge between them. `MessagesState` holds the conversation and appends each node’s messages. Install `langchain` and a provider package (for example `langchain-anthropic`), set your key, and put a model name from your provider’s list in place of `your-model-name`. No key yet? Swap in the workshop’s `ScriptedModel`.',
            'code': snip('ai12/model_graph.py'),
            'expect': 'Three updates, one per node that ran: `model -> [the tool call]`, `tools -> shipped, arriving Thursday`, `model -> the final answer`. This is the loop from AI5, now as a graph you can extend.',
            'checks': [
                'Draw the graph: START, model, tools, and the edge back. Mark where `tools_condition` decides.',
                'Add a node between `tools` and `model` that logs every tool result. What changed in the wiring, and what did not?',
                'Compare with `create_agent` (AI5). It builds this same graph for you; build it yourself when you need nodes it does not have.',
            ],
        },
    ],
    'done': [
        'You can draw your graph as nodes and edges, and name the state each node reads and writes.',
        'Your router, your loop and your checkpoint all run offline.',
        'You can point to the compile-time error in step 5, and say why it matters.',
        'Your node functions can be tested without the graph.',
    ],
    'cheat': [
        ('InvalidUpdateError at run time', 'Two nodes wrote the same key in one step, and that key has no reducer. Add an Annotated reducer to the key'),
        ('A returned field does not appear in the state', 'LangGraph drops keys the state type does not declare. Check the spelling against the TypedDict'),
        ('The loop never ends', 'Add a counter in the state and a limit check in the conditional edge'),
        ('A list in the state keeps only the last value', 'Use an `Annotated` reducer such as `operator.add`'),
        ('Two runs share data', 'Give each run its own thread ID when you use a checkpointer'),
        ('The graph is hard to follow', 'Name nodes after what they do, and keep each node to one decision or one action'),
    ],
    'quiz': [
        ('What does a node return, and what does LangGraph do with it?', 'A dictionary with only the fields it changes. LangGraph merges it into the state, using the reducer for each field.'),
        ('Why must a conditional edge return a name from its mapping?', 'The mapping says which node each name refers to. An unknown name has no node to run, so the graph cannot continue.'),
        ('What stops an infinite retry loop?', 'A counter in the state, checked by the conditional edge. LangGraph also has a recursion limit, which raises GraphRecursionError. Its default depends on the version: 10,007 in the 1.2 package tested here, while older docs say 25. Set it with recursion_limit. It is a backstop, not the design.'),
        ('Why is a checkpointer keyed by thread ID?', 'So each run or conversation has its own saved state. Two users must never share a thread ID.'),
    ],
    'sources': 'Sources: the LangGraph documentation for StateGraph, add_conditional_edges, reducers with Annotated, and checkpointers. The code was run with LangGraph 1.2 on Python.',
}
