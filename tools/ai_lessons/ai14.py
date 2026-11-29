from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI14, Phase 4: Orchestration with LangGraph, a code guide',
    'summary': 'Pause an agent before an action that matters, show a person what it is about to do, and resume with approve, reject or edit. Each pause is saved, so it can wait for hours.',
    'lede': [
        'Some actions should not happen without a person: a refund, an email to a customer, a database change.',
        'LangGraph can pause a run at a node, save its state, and resume it later, possibly from a different process.',
        'You will build an approval gate, test all three answers, and check that a paused run survives a restart.',
    ],
    'flow_title': 'One approval, from draft to send',
    'flow': [
        ('Draft', 'The agent writes the action it wants to take.'),
        ('Pause', 'The gate interrupts. The run is saved with its state.'),
        ('Person decides', 'Approve, reject, or edit the draft.'),
        ('Resume', 'The same run continues with the decision.'),
        ('Act or stop', 'Only an approved or edited action is sent.'),
    ],
    'concepts': [
        ('Pause, save, resume', [
            ('cols', [
                ('Interrupt', [
                    'A node calls `interrupt(payload)` and the run stops there',
                    'The payload is what the reviewer sees',
                    'The run is saved by the checkpointer, keyed by thread ID',
                ]),
                ('Resume', [
                    'The reviewer resumes with `Command(resume=value)`',
                    'The value becomes the return value of `interrupt`',
                    'On resume the node runs again from its first line, and `interrupt` returns the resume value',
                ]),
            ]),
            ('ul', [
                'Pausing is cheap: nothing runs while the run is waiting.',
                'A checkpointer is required, or there is nothing to resume from.',
                'Nothing before the `interrupt` call may send or write, because the node runs twice. Put the side effect after the gate.',
            ]),
        ]),
    ('Durable execution', [('ul', ['A checkpointer saves the state after every step, so a run can resume after a crash or a redeploy, not only after an interrupt. In production use a database checkpointer (SQLite or Postgres) instead of `InMemorySaver`.', 'The `durability` argument of `invoke` and `stream` sets when state is written: `"sync"` before the next step starts (safest), `"async"` in the background (faster), `"exit"` only when the run ends (fastest, but a crash loses the progress).', 'Keep side effects such as payments or emails in their own nodes, after the approval, so a resumed run does not repeat them.'])]),
    ],
    'build_intro': 'Install the package first: `pip install langgraph`. Build `approval.py` in one file, one step at a time. Every step runs offline. The "send" is a print, so you can see what would have happened.',
    'steps': [
        {
            'title': 'Step 1: A gate that pauses',
            'do': 'Create `approval.py`. The draft node writes a reply. The gate node interrupts before anything is sent. The compiled graph needs a checkpointer, and the thread ID names the run.',
            'code': '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver

class ReplyState(TypedDict):
    draft: str
    decision: dict
    sent: str

def write_draft(state: ReplyState) -> dict:
    return {"draft": "Your refund of 40 dollars is approved."}

def gate(state: ReplyState) -> dict:
    decision = interrupt({"question": "Send this reply?", "draft": state["draft"]})
    return {"decision": decision}

def send(state: ReplyState) -> dict:
    text = state["draft"] if state["decision"]["action"] == "approve" else state["decision"]["text"]
    print("SENT:", text)
    return {"sent": text}

def route(state: ReplyState) -> str:
    return "stop" if state["decision"]["action"] == "reject" else "send"

g = StateGraph(ReplyState)
g.add_node("write_draft", write_draft)
g.add_node("gate", gate)
g.add_node("send", send)
g.add_edge(START, "write_draft")
g.add_edge("write_draft", "gate")
g.add_conditional_edges("gate", route, {"send": "send", "stop": END})
g.add_edge("send", END)
app = g.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "refund-1042"}}
paused = app.invoke({"draft": "", "decision": {}, "sent": ""}, config)
print("paused with:", paused["__interrupt__"][0].value)
print("waiting at:", app.get_state(config).next)''',
            'expect': 'The question and the draft, printed as the pause payload, and `waiting at: (\'gate\',)`. Nothing has been sent.',
            'checks': [
                'Confirm that `SENT:` does not appear. Explain why the send must come after the gate, not before it.',
            ],
        },
        {
            'title': 'Step 2: Approve, reject, or edit',
            'do': 'Resume the paused run three times, each in its own thread. Approve sends the draft. Reject stops. Edit sends the reviewer’s text instead.',
            'code': '''def run_decision(thread, decision):
    cfg = {"configurable": {"thread_id": thread}}
    app.invoke({"draft": "", "decision": {}, "sent": ""}, cfg)
    return app.invoke(Command(resume=decision), cfg)

print("approve:", run_decision("t-approve", {"action": "approve"})["sent"])
print("reject:", repr(run_decision("t-reject", {"action": "reject"})["sent"]))
print("edit:", run_decision("t-edit", {"action": "edit", "text": "Your refund of 40 dollars is on its way."})["sent"])''',
            'expect': 'Three results. Approve prints the draft as SENT. Reject sends nothing, so the sent value is an empty string. Edit prints the reviewer’s text.',
            'checks': [
                'Make a fourth decision with an action the gate does not know, such as `"maybe"`. Run it first: you get `KeyError: \'text\'`. Then change `route` so any action other than approve or edit goes to `stop`.',
            ],
        },
        {
            'title': 'Step 3: Resume from a new app object',
            'do': 'Pause a run, then build a new compiled app that uses the same checkpointer, and resume it from the new app. In production you would use a database checkpointer, so the run survives a process restart. The pattern is the same.',
            'code': '''shared_saver = InMemorySaver()

def build_app(saver):
    return g.compile(checkpointer=saver)

first = build_app(shared_saver)
cfg = {"configurable": {"thread_id": "refund-2001"}}
first.invoke({"draft": "", "decision": {}, "sent": ""}, cfg)

# pretend the process restarted: a new app object, the same saved state
second = build_app(shared_saver)
print("still waiting at:", second.get_state(cfg).next)
print("resumed:", second.invoke(Command(resume={"action": "approve"}), cfg)["sent"])''',
            'expect': 'The waiting node is still `(\'gate\',)` in the new app, and the resumed run sends the draft.',
            'checks': [
                'Read the `langgraph` checkpointer documentation and find the database-backed saver. Write down its package name. Do not install it yet.',
            ],
        },
        {
            'title': 'Step 4: Break it: resume the wrong thread',
            'do': 'Resume a thread ID that was never paused. LangGraph does not raise an error: it starts that thread from the beginning and pauses at the gate again. Observe that, and decide what your code should do when a reviewer sends a stale or mistyped ID.',
            'code': '''fresh = build_app(InMemorySaver())
try:
    result = fresh.invoke(Command(resume={"action": "approve"}), {"configurable": {"thread_id": "typo-1"}})
    print("result:", result["__interrupt__"][0].value, "| sent:", repr(result.get("sent", "")))
except Exception as e:
    print("error:", type(e).__name__, str(e)[:80])''',
            'expect': 'No error. The unknown thread starts from the beginning, drafts again, and pauses at the gate with an empty sent value. The approval you sent was not applied to any real pause, and nothing is sent to a customer.',
            'checks': [
                'Decide what your application shows the reviewer for a stale ID. Write it as one sentence.',
            ],
        },
        {
            'title': 'Step 5: Gate by a rule, not only a reply',
            'do': 'The gate can also decide by a rule. This node sets `approved` from the amount: small refunds are approved at once, large ones wait for a person. A next step would run the refund tool only when `approved` is true.',
            'code': '''def refund_gate(state: dict) -> dict:
    if state["amount"] <= 50:
        return {"approved": True}
    decision = interrupt({"question": "Approve refund?", "amount": state["amount"]})
    return {"approved": decision["action"] == "approve"}

class RefundState(TypedDict):
    amount: float
    approved: bool

rg = StateGraph(RefundState)
rg.add_node("gate", refund_gate)
rg.add_edge(START, "gate")
rg.add_edge("gate", END)
refund_app = rg.compile(checkpointer=InMemorySaver())

small = refund_app.invoke({"amount": 20.0}, {"configurable": {"thread_id": "r-small"}})
print("small refund approved automatically:", small["approved"])
big_cfg = {"configurable": {"thread_id": "r-big"}}
refund_app.invoke({"amount": 400.0}, big_cfg)
print("big refund waiting:", refund_app.get_state(big_cfg).next)''',
            'expect': 'The small refund is approved with no pause. The big one stops at the gate, waiting for a person.',
            'checks': [
                'Explain why the threshold belongs in code, not only in the prompt.',
            ],
        },
        {
            'title': 'Step 6: The same gate as middleware',
            'do': 'For a `create_agent` agent you do not write the gate node yourself: `HumanInTheLoopMiddleware` pauses before the tools you name. The reviewer answers with a list of decisions (approve, edit or reject), resumed on the same `thread_id`.',
            'code': snip('ai14/step6_middleware.py'),
            'expect': '`waiting for approval: issue_refund {\'order_id\': \'1042\', \'amount\': 2000}`. After the edit, the tool result says the reviewer replaced the call and that Rs 1500 was refunded, so the model does not retry the original amount.',
            'checks': [
                'Resume with `{"type": "reject", "message": "Refunds over Rs 1,000 need a photo"}` and read how the model passes it on.',
                'Remove the checkpointer and run it again. Explain the error with what you learned in step 4.',
            ],
        },
    ],
    'done': [
        'Your gate pauses before the send, and the send runs only after a decision.',
        'You have tested approve, reject and edit, each in its own thread.',
        'You can explain why a pause needs a checkpointer and a thread ID.',
        'You have gated a tool call by a rule, not only a reply.',
    ],
    'cheat': [
        ('The side effect ran before the reviewer decided', 'Move the action after the gate, so the gate is the only way to reach it'),
        ('A resume seems to do nothing', 'The thread ID does not match the paused run, so a new run started and paused again. Check the ID the pause used'),
        ('The pause is lost when the app restarts', 'Use a database checkpointer, not the in-memory one'),
        ('The reviewer waits forever', 'Add a timeout that routes to a default, such as reject, and log it'),
        ('Reviewers approve everything without reading', 'Show the reason and the amount in the payload, and keep the gate for cases that need a person'),
    ],
    'quiz': [
        ('What happens to a graph when it calls `interrupt`?', 'It stops at that node and saves its state. Nothing after the node runs until the run is resumed.'),
        ('What does the value passed to `Command(resume=…)` become?', 'The return value of the `interrupt` call inside the paused node. The node then continues with it.'),
        ('Why must the side effect come after the gate?', 'If it runs before, the action happens before a person decides. The gate can only protect what comes after it.'),
        ('Why is a thread ID needed?', 'It names one run, so the checkpointer knows which saved state to load when the reviewer resumes. Two runs must not share an ID.'),
    ],
    'sources': 'Sources: the LangGraph documentation on interrupts, Command resume and checkpointers. The code was run with LangGraph 1.2; check the current docs for database checkpointers before you use them in production. Step 6 (HumanInTheLoopMiddleware) was run with langchain 1.5 and langgraph 1.2, using a scripted model.',
}
