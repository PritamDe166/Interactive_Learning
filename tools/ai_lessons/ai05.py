LESSON = {
    'crumb': 'AI5, Phase 2: Agents with LangChain, a code guide',
    'summary': 'Build the agent loop by hand: ask the model, run any tool it requests, feed the result back, and stop on a clear condition. Then use LangChain’s create_agent for the same loop.',
    'lede': [
        'An agent is a loop: ask the model, run the tool it asks for, add the result to the conversation, and ask again.',
        'The loop must know when to stop. A missing stop condition is one of the most common agent bugs, and it can cost money.',
        'You will write the loop once with a fake model (offline), then with a real one, then with `create_agent`.',
    ],
    'flow_title': 'The loop, one turn at a time',
    'flow': [
        ('1. Ask the model', 'Send the whole conversation so far, plus the tool list.'),
        ('2. Check the reply', 'Is it a final answer, or a request to run a tool?'),
        ('3. Run the tool', 'Your code runs it, with a step limit and a repeat check.'),
        ('4. Append the result', 'The result joins the conversation, so the next turn can use it.'),
        ('5. Stop', 'A final answer, a step limit, or a repeated call ends the loop.'),
    ],
    'concepts': [
        ('The loop is the agent', [
            ('p', 'Everything else in this roadmap, from memory to graphs to multi-agent systems, is built on this loop. Learn it by writing it.'),
            ('ul', [
                'Each turn adds to a message list. The model reads the whole list every time.',
                'A tool result is just another message. The model decides what to do with it.',
                'Nothing runs unless your loop runs it.',
            ]),
        ]),
        ('Four ways a loop ends', [
            ('ul', [
                '**Final answer**: the model replied with text and asked for no tool.',
                '**Step limit**: you stop after N turns, no matter what. This is the safety net.',
                '**Repeated call**: the same tool with the same arguments again and again. The model is stuck.',
                '**Budget or timeout**: you stop when tokens, money or time run out.',
            ]),
        ]),
        ('Where agents go wrong', [
            ('ul', [
                'The loop never stops, because nothing counts the steps.',
                'A tool error is raised as an exception, so the model never sees it and repeats the same call.',
                'The message list grows every turn until it no longer fits the context window (AI7 is about this).',
            ]),
        ]),
        ('Hand-rolled or create_agent', [
            ('cols', [
                ('Hand-rolled loop', [
                    'You see every message, every decision and every stop check',
                    'The right choice for learning, debugging and small tools',
                    'You maintain the loop yourself',
                ]),
                ('create_agent', [
                    'The same loop, written and tested for you',
                    'You still choose the tools, the model and the system prompt',
                    'Harder to see inside: print the messages to understand a run',
                ]),
            ]),
        ]),
    ('ReAct, and the agent lifecycle', [('ul', ['The loop in this lesson is called **ReAct** (reason, then act): the model reasons, calls a tool, reads the result (the observation), and repeats until it can answer.', 'Around the loop sits the lifecycle: load instructions, tools and memory; optionally plan; run the loop; save state; stop on an answer, a limit or a request for a person; then log and evaluate the run (AI20, AI21).'])]),
    ],
    'build_intro': 'Steps 1 and 2 run offline with a scripted fake model. Steps 3 and 4 need an API key. Create one folder, and reuse `orders.py` from AI4.',
    'steps': [
        {
            'title': 'Step 1: The loop with a fake model',
            'do': 'Create `loop.py`. The fake model asks for a tool once, then answers. The loop is the real thing: it appends each result and stops on a final answer or a step limit.',
            'code': '''from orders import get_order_status

TOOLS = {"get_order_status": get_order_status}

def fake_model(messages):
    # Scripted stand-in for a model: asks for a tool once, then answers.
    if not any(m["role"] == "tool" for m in messages):
        return {"tool": "get_order_status", "args": {"order_id": "1042"}}
    return {"text": "Order 1042 is shipped and arrives Thursday."}

def run_agent(question, model=fake_model, max_steps=5):
    messages = [{"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        decision = model(messages)
        if "text" in decision:
            return decision["text"]
        result = TOOLS[decision["tool"]](**decision["args"])
        messages.append({"role": "tool", "content": result})
        print(f"step {step}: {decision['tool']} -> {result}")
    raise RuntimeError("stopped: max_steps reached")

if __name__ == "__main__":
    print(run_agent("Where is order 1042?"))''',
            'expect': 'One line showing the tool run, then the final answer. Two turns in total: one tool call, one answer.',
            'checks': [
                'Run `python loop.py`. You see the step line, then the answer.',
                'Change the fake model to answer on its first turn. The loop should finish after one step, with no tool run.',
            ],
        },
        {
            'title': 'Step 2: Break it: a model that never stops',
            'do': 'Add a model that asks for the same tool every turn. Run it with the loop from step 1 and watch the step limit save you. Then add a repeated-call check, so the loop stops on the third identical request instead of running five steps.',
            'code': '''def stuck_model(messages):
    return {"tool": "get_order_status", "args": {"order_id": "1042"}}

def run_agent_guarded(question, model, max_steps=5):
    messages = [{"role": "user", "content": question}]
    seen = []
    for step in range(1, max_steps + 1):
        decision = model(messages)
        if "text" in decision:
            return decision["text"]
        call = (decision["tool"], tuple(sorted(decision["args"].items())))
        if seen.count(call) >= 2:
            raise RuntimeError(f"stopped: same call repeated {call}")
        seen.append(call)
        result = TOOLS[decision["tool"]](**decision["args"])
        messages.append({"role": "tool", "content": result})
    raise RuntimeError("stopped: max_steps reached")

# self-check: the guard stops the stuck model early
try:
    run_agent_guarded("Where is order 1042?", stuck_model)
    raise SystemExit("FAIL: the loop should have stopped")
except RuntimeError as e:
    assert "repeated" in str(e), e
    print("guard check passed:", e)''',
            'expect': '`guard check passed` with the repeated call named. The stuck model never reaches the step limit.',
            'checks': [
                'Remove the `seen` check and run again. The error changes from "repeated" to "max_steps reached". Know which one you want in production.',
                'Explain why the guard compares the tool name and the arguments, not just the tool name.',
            ],
        },
        {
            'title': 'Step 3: The same loop with a real model',
            'do': 'Create `real_loop.py`. The shape is the same as step 1, with two rules the API enforces: keep the model’s turn exactly as it came back, and answer **every** tool call it made. A reply can ask for several tools at once, so loop over all `tool_use` blocks and send every result back in one message, each with its own id.',
            'code': """from anthropic import Anthropic
from orders import get_order_status

client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
TOOLS = {"get_order_status": get_order_status}
TOOLS_SPEC = [{
    "name": "get_order_status",
    "description": "Look up the shipping status of a customer order by its order ID.",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
    },
}]

def run_agent_real(question, max_steps=5):
    messages = [{"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        reply = client.messages.create(
            model="your-model-name", max_tokens=500, tools=TOOLS_SPEC, messages=messages,
        )
        messages.append({"role": "assistant", "content": reply.content})   # keep the model's turn as-is
        if reply.stop_reason != "tool_use":
            return "".join(b.text for b in reply.content if b.type == "text")
        results = []
        for block in reply.content:            # a reply can ask for several tools at once
            if block.type == "tool_use":
                output = TOOLS[block.name](**block.input)
                print(f"step {step}: {block.name}({block.input}) -> {output}")
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
        messages.append({"role": "user", "content": results})               # every result, in one message
    raise RuntimeError("stopped: max_steps reached")

if __name__ == "__main__":
    print(run_agent_real("Where are orders 1042 and 1043?"))
""",
            'expect': 'Usually one line per order (the model often asks for both in the same turn), then one sentence about both orders. Two model calls in total.',
            'checks': [
                'Print `len(messages)` before returning. Count: question, the model’s turn, the results, the final answer.',
                'Remove the `for` loop and handle only the first `tool_use` block. Ask about two orders and read the error the API returns about a missing `tool_result`.',
            ],
        },
        {
            'title': 'Step 4: The same agent with create_agent',
            'do': 'Create `lc_agent.py`. LangChain runs the loop for you. You provide the model, the tools and a system prompt. Install the packages with `pip install -U langchain langchain-anthropic`, then set your API key. This needs LangChain version 1 or later (check with `pip show langchain`).',
            'code': '''from langchain.agents import create_agent
from langchain_core.tools import tool
from orders import get_order_status as lookup

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return lookup(order_id)

agent = create_agent(
    model="anthropic:your-model-name",
    tools=[get_order_status],
    system_prompt="You answer order questions. Use the tool. Never guess a status.",
)

result = agent.invoke(
    {"messages": [{"role": "user", "content": "Where is order 1042?"}]},
    config={"recursion_limit": 10},   # the step limit: LangGraph stops after 10 graph steps
)
print(result["messages"][-1].content)''',
            'expect': 'The final answer, with the status from the tool. `recursion_limit` is LangGraph’s cap on graph steps, the same kind of safety net as `max_steps`. Each model call and each tool run is a graph step, so 10 allows only a few tool rounds.',
            'checks': [
                'Print every message type: `for m in result["messages"]: print(type(m).__name__, str(m.content)[:60])`. You can point to the tool call and the tool result.',
                'Set `recursion_limit` to 2 and ask a question that needs a tool. Read the error: it is a GraphRecursionError raised at your `agent.invoke` line. Note which config key it names.',
            ],
        },
        {
            'title': 'Step 5: Limits as middleware',
            'do': 'In LangChain 1.x, limits, retries, summaries and approvals plug into `create_agent` as **middleware**: hooks that run around each model and tool call. Add two limits to the agent from step 4, so a stuck model cannot run up a bill.',
            'code': """from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware

agent = create_agent(
    model="anthropic:your-model-name",
    tools=[get_order_status],
    system_prompt="You answer order questions. Use the tool. Never guess a status.",
    middleware=[
        ModelCallLimitMiddleware(run_limit=4, exit_behavior="end"),   # at most 4 model calls per question
        ToolCallLimitMiddleware(tool_name="get_order_status", run_limit=3),
    ],
)""",
            'expect': 'Normal questions behave exactly as in step 4. With a model that keeps calling the tool, the fourth tool call gets the message `Tool call limit exceeded`, and the run ends with `Model call limits exceeded: run limit (4/4)` instead of looping.',
            'checks': [
                'Compare with step 2: which of your hand-written guards does each middleware replace?',
                'Look up `ToolRetryMiddleware` and `ModelFallbackMiddleware` in the LangChain docs. Decide which failure each one handles.',
            ],
        },
    ],
    'done': [
        'Your guarded loop (step 2) stops on a final answer, a step limit, and a repeated call.',
        'You can name the four ways a loop ends, and which one you would log in production.',
        'You ran `create_agent` and printed its messages, so you can see the same loop inside it.',
        'Your real-model loop answers every tool call in a reply, and your agent has call limits as middleware.',
        'You can explain why the message list grows every turn, and what that means for AI7.',
    ],
    'cheat': [
        ('The agent calls the same tool forever', 'Add a repeated-call check and a step limit. Both, not one'),
        ('The run fails with a recursion limit error', 'The loop did not reach a final answer in time. Check for repeated calls before raising the limit'),
        ('The answer ignores the tool result', 'Check that the tool result was appended, with the right role or block type'),
        ('Each turn costs more than the last', 'The message list grows each turn. Trim or summarise old tool results (AI6, AI7)'),
        ('create_agent is not found', 'Your LangChain version is too old. Upgrade, and check the import path in the current docs'),
    ],
    'quiz': [
        ('What is the minimum a loop needs to stop safely?', 'A way to recognise a final answer, plus a limit on steps. The step limit is the backstop for anything the other checks miss.'),
        ('Why is a repeated-call check useful even with a step limit?', 'It stops a stuck agent early, before it spends the whole budget on the same failing call.'),
        ('Why must a tool error go back to the model as a message?', 'The model can only fix what it can see. An exception that stops the loop hides the problem, and a swallowed error makes the model repeat the call.'),
        ('What does create_agent give you, and what does it hide?', 'It gives you the loop, tested and ready. It hides the per-turn decisions, so you need to print the messages to understand a run.'),
    ],
    'sources': 'Sources: Anthropic tool-use documentation; LangChain create_agent and middleware documentation (version 1). Loop structure follows the tool-calling pattern in provider docs and LangChain’s create_agent (version 1). Versions tested: langchain 1.5, langgraph 1.2, anthropic 2.14, with a scripted model and a stubbed client in place of real calls.',
}
