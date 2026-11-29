from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI4, Phase 2: Agents with LangChain, a code guide',
    'summary': 'Give a model tools: describe them with a schema, let it choose one, run it in your code, return the result, and handle errors and timeouts.',
    'lede': [
        'A model cannot look up an order, run code or send an email on its own. It can only **ask** for a tool to run, by name, with arguments.',
        'Your code runs the tool and sends the result back. That loop is the core of every agent in this roadmap.',
        'You will build one tool, give it to a model in two ways, and break it on purpose to see what the model does with an error.',
    ],
    'flow_title': 'One tool call, end to end',
    'flow': [
        ('1. You ask', 'A question that needs live data, such as an order status.'),
        ('2. Model picks a tool', 'It returns a tool name and arguments, not an answer.'),
        ('3. Your code runs it', 'Your function looks up the order. You decide what happens.'),
        ('4. Result goes back', 'The output is sent as a tool result, with the call’s ID.'),
        ('5. Model answers', 'It writes the reply using the result it was given.'),
    ],
    'concepts': [
        ('What a tool is', [
            ('p', 'A tool is a function your code owns, plus a description the model can read. The model sees three things:'),
            ('ul', [
                '**Name**: a short identifier, such as `get_order_status`',
                '**Description**: a plain-language sentence about what the tool does and when to use it',
                '**Input schema**: which arguments exist, and what type each one is',
            ]),
            ('p', 'The model chooses from the descriptions you give it. A vague description leads to a wrong choice, so the description is part of the code.'),
        ]),
        ('Who runs the tool', [
            ('ul', [
                'The model never executes anything. It returns a request, and your program decides whether to run it.',
                'That is the safety boundary. You can check arguments, limit what runs, and log every call.',
                'A tool result is data the model reads next. Keep it short and factual.',
            ]),
        ]),
        ('Errors and timeouts', [
            ('ul', [
                'A tool that fails should return an error **message**, not crash the loop. The model can then apologise, retry with other input, or ask the user.',
                'A tool that hangs needs a time limit. Without one, the whole agent waits forever.',
                'Log every tool call and its result, so a failure can be traced after the run.',
            ]),
        ]),
        ('Two ways to define a tool', [
            ('cols', [
                ('Provider SDK', [
                    'A dictionary with name, description and input_schema',
                    'You write the loop that handles tool_use blocks yourself',
                    'Closest to what the API actually sends',
                ]),
                ('LangChain @tool', [
                    'A Python function with a decorator; the docstring becomes the description',
                    'Type hints become the schema',
                    'Works with any LangChain chat model that supports tools',
                ]),
            ]),
        ]),
    ('Kinds of tools', [('ul', ['**Your own functions** (APIs, databases, files): your code runs them, as in this lesson.', '**Server-side tools** some providers run for you, such as web search or a code sandbox: you switch them on in the request, and the results come back in the reply.', 'If you run model-written code yourself, run it in a sandbox (a container with no network and no secrets), never in your application’s process.', 'A model can ask for **several tools in one reply**. Answer every call, each with its own id (step 7).'])]),
    ],
    'build_intro': 'Install the packages first: `pip install anthropic langchain langchain-anthropic`. Put your provider’s API key in an environment variable before step 2 (the SDK reads it from there). Steps 1 and 6 run offline; steps 2 to 5 call a model. Create one file per step.',
    'steps': [
        {
            'title': 'Step 1: A tool that can fail',
            'do': 'Create `orders.py`. The data is fake, but the function behaves like a real lookup: it returns a status, or an error message for an unknown ID.',
            'code': '''ORDERS = {
    "1042": "shipped, arriving Thursday",
    "1043": "processing, ships in 2 days",
}

def get_order_status(order_id: str) -> str:
    """Return the status of a customer order, or an error message."""
    if order_id not in ORDERS:
        return f"error: no order with id {order_id}"
    return ORDERS[order_id]

if __name__ == "__main__":
    print(get_order_status("1042"))
    print(get_order_status("9999"))''',
            'expect': 'Two lines: the status of order 1042, then "error: no order with id 9999". The error is text, not an exception.',
            'checks': [
                'Run `python orders.py`. You see both lines.',
                'You can say why the function returns an error string instead of raising an exception here.',
            ],
        },
        {
            'title': 'Step 2: Describe the tool to the model (provider SDK)',
            'do': 'Create `sdk_tools.py`. The `tools` list is the contract: the model sees the name, description and schema, and nothing else about your code. Replace `your-model-name` with a model from your provider’s list.',
            'code': '''from anthropic import Anthropic
from orders import get_order_status

client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
TOOLS = [{
    "name": "get_order_status",
    "description": "Look up the shipping status of a customer order by its order ID.",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string", "description": "the order number"}},
        "required": ["order_id"],
    },
}]

messages = [{"role": "user", "content": "Where is order 1042?"}]
reply = client.messages.create(
    model="your-model-name", max_tokens=500, tools=TOOLS, messages=messages,
)
print("stop reason:", reply.stop_reason)   # "tool_use" means the model wants a tool run''',
            'expect': 'The stop reason is `tool_use`. The model did not answer; it asked for a tool.',
            'checks': [
                'Change the description to something misleading and run again. Note how the choice or the arguments change.',
                'Remove `required` from the schema. Note what the model may now leave out.',
            ],
        },
        {
            'title': 'Step 3: Run the tool and send the result back',
            'do': 'Extend `sdk_tools.py`. Find the tool call in the reply, run your function, and send the result back in the same conversation. The `tool_use_id` links the result to the request.',
            'code': '''block = next(b for b in reply.content if b.type == "tool_use")
result = get_order_status(block.input["order_id"])

messages.append({"role": "assistant", "content": reply.content})
messages.append({"role": "user", "content": [
    {"type": "tool_result", "tool_use_id": block.id, "content": result},
]})

final = client.messages.create(
    model="your-model-name", max_tokens=500, tools=TOOLS, messages=messages,
)
print(final.content[0].text)''',
            'expect': 'A sentence that uses the status from your function, for example that order 1042 is shipped and arriving Thursday.',
            'checks': [
                'The answer contains "Thursday". If it does not, print `result` and check the tool result was sent.',
                'Change the question in `messages` to "Where is order 9999?" and run again. The answer should say the order was not found, because the error text reached the model.',
            ],
        },
        {
            'title': 'Step 4: The same tool with LangChain’s @tool',
            'do': 'Create `lc_tools.py`. The decorator builds the schema from the type hints and the description from the docstring. `bind_tools` attaches it to the model.',
            'code': '''from langchain_core.tools import tool
from langchain.chat_models import init_chat_model
from orders import get_order_status as _lookup

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return _lookup(order_id)

print(get_order_status.name)   # get_order_status
print(get_order_status.args)   # the schema the model will see

model = init_chat_model("anthropic:your-model-name", temperature=0)
model_with_tools = model.bind_tools([get_order_status])
reply = model_with_tools.invoke("Where is order 1042?")
print(reply.tool_calls)        # [{'name': ..., 'args': {'order_id': '1042'}, 'id': ...}]''',
            'expect': 'The schema printed has the same argument name and type as the step 2 schema. The step 2 description and the `required` list do not carry over. `tool_calls` names the tool with `order_id` set to 1042.',
            'checks': [
                'Compare `get_order_status.args` with the SDK schema. The names and types match. The per-argument description and `required` list are not carried over, so put that detail in the docstring.',
                'Run `invoke` with a question that needs no tool, such as "what is 2 plus 2". `tool_calls` should be empty.',
            ],
        },
        {
            'title': 'Step 5: Break it: an error the model must see',
            'do': 'In `lc_tools.py`, ask about an order that does not exist. The tool returns the error text. A real loop would send that text back as the tool result, so the model could explain the problem to the user.',
            'code': '''# add to lc_tools.py, after the invoke call
bad = model_with_tools.invoke("Where is order 9999?")
for call in bad.tool_calls:
    print("tool asked for:", call["args"])
    print("tool said:", _lookup(call["args"]["order_id"]))''',
            'expect': 'The tool result is the error text. Nothing crashed, and the message is short enough for the model to act on.',
            'checks': [
                'Change `_lookup` to raise an exception for unknown IDs and run again. The script now stops with a traceback. Wrap the call in try/except and return `f"error: {e}"`, so the tool result is text again.',
                'Write one sentence: which errors should the model see, and which should your code handle quietly?',
            ],
        },
        {
            'title': 'Step 6: Add a timeout',
            'do': 'Wrap any tool call in a time limit. If it takes longer, return a message the model can use instead of waiting forever. Use it on the real call in `sdk_tools.py` too: `result = run_with_timeout(get_order_status, order_id=block.input["order_id"])`.',
            'code': '''import concurrent.futures

def run_with_timeout(fn, timeout_s: float = 5.0, **kwargs) -> str:
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = pool.submit(fn, **kwargs)
    try:
        return future.result(timeout=timeout_s)
    except concurrent.futures.TimeoutError:
        return "error: the order service did not answer in time, try again later"
    finally:
        pool.shutdown(wait=False)  # do not block on a stuck call

# self-check with a deliberately slow tool
import time
def slow(order_id: str) -> str:
    time.sleep(10)
    return "never reached"

assert run_with_timeout(slow, timeout_s=0.5, order_id="1042").startswith("error:")
print("timeout check passed")''',
            'expect': '`timeout check passed` appears after about half a second. The process still takes about ten seconds to exit, because the worker thread is joined at exit.',
            'checks': [
                'The assert passes. The slow call keeps running in its worker thread, so the script waits for it at exit. `shutdown(wait=False)` only stops the shutdown call from blocking; it does not stop the interpreter from waiting.',
                'You can say what a real timeout value should depend on: the normal latency of that service.',
            ],
        },
    {'title': 'Step 7: Several tool calls in one reply', 'do': 'Ask about two orders. The model often requests both look-ups in the same reply. Run every call and send one `ToolMessage` per call, each with the `tool_call_id` it answers, then call the model again. Install your provider package, set its key, and replace `your-model-name`; with no key, swap in the workshop’s `ScriptedModel`.', 'code': snip('ai04/parallel_calls.py'), 'expect': '`2 tool calls`, then one sentence covering both orders. If you send back only one result, the provider rejects the request because a call has no answer.', 'checks': ['Print `reply.tool_calls` and match each `id` to the `ToolMessage` you built.', 'Run the calls concurrently with `asyncio.gather` over `ainvoke`. When does that matter?']},
    ],
    'done': [
        'Your tool returns an error string for a bad ID, and the model explains it to the user.',
        'You have seen the same tool defined with a dictionary schema and with `@tool`, and can say what each one generates.',
        'You can explain why the model never runs your code itself, and what your loop must do with a tool call.',
        'Every tool call in your code has a time limit.',
    ],
    'cheat': [
        ('The model answers in text instead of calling the tool', 'The description may be vague, or the question may not need the tool. Improve the description before changing the model.'),
        ('The arguments are wrong or missing', 'Check `required` and the argument descriptions in the schema'),
        ('The loop crashes on a tool error', 'Catch the exception in your code and return an error string as the tool result'),
        ('The agent waits a long time on one call', 'Add a timeout around the tool, and return a message the model can use'),
        ('A tool result is huge and the next answer is slow', 'Return only the fields the model needs; big results cost tokens on every later turn'),
    ],
    'quiz': [
        ('Who actually runs a tool: the model or your code?', 'Your code. The model returns a tool_use request with a name and arguments, and your program decides whether and how to run it.'),
        ('Why does a tool return an error string instead of raising an exception?', 'The string goes back to the model as the tool result, so it can apologise, retry with other input, or ask the user. An exception would stop the loop.'),
        ('What does `tool_use_id` do in the SDK loop?', 'It links your tool_result to the specific tool_use request, so the model knows which call the result answers.'),
        ('A tool call hangs. What should happen?', 'The call should have a time limit, and the agent should get a message it can act on, instead of waiting indefinitely.'),
    ],
    'sources': 'Sources: the Anthropic tool-use documentation and the LangChain tools documentation (`@tool`, `bind_tools`). Check current parameter names in both before you run the steps.',
}
