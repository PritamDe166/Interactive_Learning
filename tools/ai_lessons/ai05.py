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
            'do': 'Create `real_loop.py`. Replace the fake model with the provider SDK and the tool list from AI4. The real API wants tool results inside a user message as `tool_result` blocks, so the append is different. Replace the append line in `run_agent` with this block when you use the real model.',
            'code': '''from anthropic import Anthropic

client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
TOOLS_SPEC = [{
    "name": "get_order_status",
    "description": "Look up the shipping status of a customer order by its order ID.",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
    },
}]

def real_model(messages):
    reply = client.messages.create(
        model="your-model-name", max_tokens=500, tools=TOOLS_SPEC, messages=messages,
    )
    if reply.stop_reason == "tool_use":
        block = next(b for b in reply.content if b.type == "tool_use")
        return {"tool": block.name, "args": block.input, "id": block.id, "raw": reply.content}
    return {"text": "".join(b.text for b in reply.content if b.type == "text")}

# inside run_agent, replace the append line with:
#   if "id" in decision:
#       messages.append({"role": "assistant", "content": decision["raw"]})
#       messages.append({"role": "user", "content": [
#           {"type": "tool_result", "tool_use_id": decision["id"], "content": result}]})
#   else:
#       messages.append({"role": "tool", "content": result})

print(run_agent("Where is order 1042?", model=real_model))''',
            'expect': 'The same shape as step 1: one tool step, then a final answer that uses the status from `orders.py`.',
            'checks': [
                'Ask about an unknown order, such as 9999. The loop should still finish with a sentence to the user.',
                'Inside `run_agent`, print `len(messages)` just before the final answer is returned. It should be 1 + 2 per tool step.',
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
    ],
    'done': [
        'Your guarded loop (step 2) stops on a final answer, a step limit, and a repeated call.',
        'You can name the four ways a loop ends, and which one you would log in production.',
        'You ran `create_agent` and printed its messages, so you can see the same loop inside it.',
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
    'sources': 'Built for the Notion AI tracker, AI5 "The agent loop". Loop structure follows the tool-calling pattern in provider docs and LangChain’s create_agent (version 1). Check the current parameter names, especially recursion_limit, in the LangChain and LangGraph docs before you run the steps.',
}
