from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI15, Phase 4: Orchestration with LangGraph, a code guide',
    'summary': 'Split work across agents with a supervisor that hands tasks to workers, using explicit handoffs and a turn limit. Then compare it with one agent, because most tasks do not need several.',
    'lede': [
        'A multi-agent system is a graph where some nodes are agents with their own job, and a supervisor decides who works next.',
        'The benefit is separation: each worker has fewer tools and a narrower prompt, so it is easier to test and to trust.',
        'The cost is coordination. You will build a supervisor with two workers, add handoffs and limits, then decide when one agent is enough.',
    ],
    'flow_title': 'Supervisor and workers',
    'flow': [
        ('Supervisor', 'Reads the state, picks the next worker, or finishes.'),
        ('Research worker', 'Gathers facts into the shared state.'),
        ('Writer worker', 'Turns the facts into the answer.'),
        ('Handoff', 'A worker returns control to the supervisor with an update.'),
        ('Turn limit', 'A counter stops the loop if the supervisor cannot decide.'),
    ],
    'concepts': [
        ('Supervisor, workers and handoffs', [
            ('cols', [
                ('Supervisor', [
                    'Decides the next worker from the state, or finishes',
                    'Holds no task itself, so it stays simple',
                ]),
                ('Workers', [
                    'Each does one job, with its own tools and prompt',
                    'Return an update and a handoff to the supervisor',
                ]),
            ]),
            ('ul', [
                'A handoff is an explicit edge: the worker names where control goes next.',
                'The shared state is the only way workers talk. Nothing is passed around in hidden variables.',
                'Every loop back to the supervisor needs a turn limit (AI12).',
            ]),
        ]),
        ('When not to go multi-agent', [
            ('ul', [
                'One agent with a few tools is easier to build, cheaper to run and easier to debug.',
                'Split only when a part needs different tools, different rules, or a different model.',
                'Each extra agent adds a handoff that can fail, and a prompt that can disagree with the others.',
            ]),
        ]),
    ],
    'build_intro': 'Install the package first: `pip install langgraph`. Build `team.py` in one file, one step at a time. Steps 1 to 4 run offline with plain functions as workers; step 5 makes them real agents.',
    'steps': [
        {
            'title': 'Step 1: A supervisor that routes to workers',
            'do': 'Create `team.py`. The supervisor reads what is missing from the state and names the next worker. Each worker sets one field, and the supervisor sends control back. The loop ends when the answer is written.',
            'code': '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class TeamState(TypedDict):
    question: str
    facts: list
    answer: str
    turns: int

def supervisor(state: TeamState) -> dict:
    return {"turns": state["turns"] + 1}

def research(state: TeamState) -> dict:
    return {"facts": ["Refunds take 5 business days."]}

def writer(state: TeamState) -> dict:
    return {"answer": f"{state['facts'][0]} (for: {state['question']})"}

def next_worker(state: TeamState) -> str:
    if not state["facts"]:
        return "research"
    if not state["answer"]:
        return "writer"
    return "finish"

g = StateGraph(TeamState)
g.add_node("supervisor", supervisor)
g.add_node("research", research)
g.add_node("writer", writer)
g.add_edge(START, "supervisor")
g.add_conditional_edges("supervisor", next_worker,
                        {"research": "research", "writer": "writer", "finish": END})
g.add_edge("research", "supervisor")
g.add_edge("writer", "supervisor")
team = g.compile()

result = team.invoke({"question": "How long do refunds take?", "facts": [], "answer": "", "turns": 0})
print(result["answer"], "| turns:", result["turns"])''',
            'expect': 'The answer built from the research fact, and the turn count. The supervisor ran three times: once to send work to research, once to the writer, and once to finish.',
            'checks': [
                'Predict the turn count before you run it, then compare. Explain where the extra turn comes from.',
            ],
        },
        {
            'title': 'Step 2: Handoffs with Command',
            'do': 'Replace the fixed edges from workers with a handoff. The worker returns a `Command` that sets the next node and its update in one value. The graph reads the handoff, not a separate edge.',
            'code': '''from langgraph.types import Command

def research_handoff(state: TeamState) -> Command:
    return Command(update={"facts": ["Refunds take 5 business days."]}, goto="supervisor")

def writer_handoff(state: TeamState) -> Command:
    text = f"{state['facts'][0]} (for: {state['question']})"
    return Command(update={"answer": text}, goto="supervisor")

h = StateGraph(TeamState)
h.add_node("supervisor", supervisor)
h.add_node("research", research_handoff)
h.add_node("writer", writer_handoff)
h.add_edge(START, "supervisor")
h.add_conditional_edges("supervisor", next_worker,
                        {"research": "research", "writer": "writer", "finish": END})
handoff_team = h.compile()

out = handoff_team.invoke({"question": "How long do refunds take?", "facts": [], "answer": "", "turns": 0})
print(out["answer"], "| turns:", out["turns"])
assert out["answer"] == result["answer"]''',
            'expect': 'The same answer and the same turn count as step 1, with the handoff now written inside each worker.',
            'checks': [
                'Explain why a handoff is easier to read than a separate edge, when a worker has more than one possible next step.',
            ],
        },
        {
            'title': 'Step 3: A turn limit on the supervisor',
            'do': 'Break the supervisor on purpose: make it always choose research. Without a limit, LangGraph stops the run with a `GraphRecursionError`, after a long run of worker calls. Add a turn limit that ends the run cleanly, and record that it was cut short.',
            'code': '''MAX_TURNS = 6

def stuck_next(state: TeamState) -> str:
    if state["turns"] >= MAX_TURNS:
        return "finish"
    return "research"            # the supervisor never decides to write

stuck = StateGraph(TeamState)
stuck.add_node("supervisor", supervisor)
stuck.add_node("research", research_handoff)
stuck.add_edge(START, "supervisor")
stuck.add_conditional_edges("supervisor", stuck_next, {"research": "research", "finish": END})
stuck.add_edge("research", "supervisor")
stuck_team = stuck.compile()

capped = stuck_team.invoke({"question": "q", "facts": [], "answer": "", "turns": 0})
print("turns:", capped["turns"], "| answer written:", bool(capped["answer"]))
assert capped["turns"] == MAX_TURNS and not capped["answer"]''',
            'expect': '`turns: 6 | answer written: False`. The run stopped at the limit, and the missing answer is the signal to report.',
            'checks': [
                'Add a field `stopped_early` set by the limit path, and print it. Decide who should be told when it is true.',
            ],
        },
        {
            'title': 'Step 4: Compare with one agent',
            'do': 'Write the same job as a single function with no handoffs. Count the lines, the moving parts and the places where state can go wrong. This comparison is the reason to choose one design or the other.',
            'code': '''def single_agent(question: str) -> str:
    facts = ["Refunds take 5 business days."]
    return f"{facts[0]} (for: {question})"

print(single_agent("How long do refunds take?"))
assert single_agent("How long do refunds take?") == result["answer"]''',
            'expect': 'The same answer, from one function. For this task the single agent is simpler, and that is the point of the comparison.',
            'checks': [
                'Write one sentence that names a task where the multi-agent version would be the better choice.',
                'Count the handoffs in step 2. Each one is a place a bug can hide.',
            ],
        },
        {
            'title': 'Step 5: Workers as real agents',
            'do': 'Make each worker a full agent with its own tools and instructions, then give them to a supervisor agent **as tools**. The supervisor decides who works next by calling them; a call limit stands in for the turn limit from step 3. Install `langchain` and a provider package (for example `langchain-anthropic`), set your key, and put a model name from your provider’s list in place of `your-model-name`. No key yet? Swap in the workshop’s `ScriptedModel`.',
            'code': snip('ai15/agents_as_tools.py'),
            'expect': 'The supervisor calls `research`, which runs the research agent and its `search_policy` tool, then calls `write_reply`, then returns the writer’s reply about 5 working days.',
            'checks': [
                'Print the supervisor’s messages and find the two tool calls. Each one hides a whole agent run.',
                'Give the researcher a tool the writer must never have (for example `issue_refund`). Explain why separate agents make that easy.',
                'Step 4 asked when one agent is enough. Answer it again now that you have seen the cost: count the model calls in one question.',
            ],
        },
    ],
    'done': [
        'You can draw a supervisor with two workers, and say what each one reads and writes.',
        'Your handoffs are explicit, and your loops have a turn limit.',
        'You can explain when one agent is the better design.',
        'You have seen a capped run report that it stopped early.',
    ],
    'cheat': [
        ('The supervisor loops between two workers', 'Add a turn limit, and check the routing rule for a state that never changes'),
        ('Workers repeat each other’s work', 'Give each worker a clear output field, and have the supervisor check the field before sending work'),
        ('The answer is right, but many calls were made', 'The task did not need several agents. Compare with one agent, and count the handoffs'),
        ('A worker’s update is lost', 'Check that the update names a field in the state type, and that the reducer for it is what you expect'),
        ('The system is hard to explain to the team', 'Draw the graph, name each node after its job, and keep the number of workers small'),
    ],
    'quiz': [
        ('What does a supervisor decide, and what does it not do?', 'It decides which worker runs next, or that the task is finished. It does not do the work itself.'),
        ('Why is a handoff better than a fixed edge when a worker has more than one next step?', 'The worker names its next step with the update, so the choice is visible in one place, next to the work that led to it.'),
        ('Why must every supervisor loop have a limit?', 'If the supervisor never chooses to finish, the loop keeps calling workers until LangGraph’s recursion limit stops it with an error. A turn limit ends the run cleanly, with a result you can report.'),
        ('When is one agent the better choice?', 'When the task is a single sequence with a few tools. Splitting adds handoffs and prompts that can disagree, so it needs a real reason.'),
    ],
    'sources': 'Sources: the LangGraph documentation on multi-agent systems and Command-based handoffs. The supervisor pattern is also published as a separate library, langgraph-supervisor. The workers are plain functions, so the control flow runs offline.',
}
