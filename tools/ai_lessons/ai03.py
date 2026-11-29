"""Generated from the hand-built page; edit here, then run tools/build_ai.py."""
LESSON = {'crumb': 'AI3, Phase 1: LLM foundations, a code guide',
 'summary': 'A step-by-step guide to calling an LLM from Python: a provider SDK, the same call through '
            'LangChain, streaming, token counts and cost, retries for rate limits, and keeping your API key '
            'safe.',
 'lede': ['Every agent starts with one call: send messages, get text back, know what it cost. This guide '
          'builds that call step by step.',
          'You will call a model two ways: the **provider SDK**, and **LangChain**, which gives one '
          'interface across providers.',
          'Then add streaming, token counts, cost, retries for rate limits, and a key kept out of your '
          'code.'],
 'flow_title': 'From key to a counted answer',
 'flow': [('1. Key and project',
           'Keep the key out of your code, and install the packages in a virtual environment.'),
          ('2. First call, SDK', 'One request to the provider SDK, and the answer and its token counts.'),
          ('3. Same call, LangChain', 'The same call through one interface that works across providers.'),
          ('4. Stream, count, cost', 'Print the answer as it arrives, then compute what it cost.')],
 'concepts': [('What you will build',
               [('cols',
                 [('Provider SDK',
                   ['The vendor’s own library, first to get new features',
                    'One request, one response',
                    'Locks your code to one provider']),
                  ('LangChain chat model',
                   ['One call shape for many providers, switched by a string',
                    'Plugs into LangGraph, tools and evals later in this roadmap',
                    'One more layer, and features can lag the SDK'])])])],
 'build_intro': 'Each step has code to copy, what you should see, and a check. Do them in order. Use Copy to '
                'paste into your editor.',
 'steps': [{'title': 'Step 1: Get a key and keep it out of your code',
            'do': 'You need an account with a model provider and an API key from its console. Create the '
                  'key, then store it in an environment variable.',
            'code': '# macOS / Linux (zsh or bash): for this terminal session\n'
                    'export ANTHROPIC_API_KEY="paste-your-key-here"\n'
                    '\n'
                    '# Windows PowerShell\n'
                    '$env:ANTHROPIC_API_KEY = "paste-your-key-here"\n'
                    '\n'
                    '# .env  (a file in your project folder)\n'
                    'ANTHROPIC_API_KEY=paste-your-key-here\n'
                    '\n'
                    '# .gitignore  (never commit the key)\n'
                    '.env\n'
                    '.venv/',
            'expect': 'Running `echo $ANTHROPIC_API_KEY` prints your key. Git shows `.env` as ignored.',
            'checks': ['The key is in an environment variable or `.env`, never in a `.py` file.',
                       '`.env` is in `.gitignore`.']},
           {'title': 'Step 2: Set up the project',
            'do': 'A virtual environment keeps this project’s packages separate from everything else on your '
                  'machine.',
            'code': 'mkdir ai3-calls && cd ai3-calls\n'
                    'python3 -m venv .venv\n'
                    'source .venv/bin/activate          # Windows: .venv\\Scripts\\activate\n'
                    'pip install anthropic langchain langchain-anthropic python-dotenv',
            'expect': 'The prompt starts with `(.venv)`. `pip` finishes without red errors.',
            'checks': ['Typing `import anthropic` and then `import langchain` into `python` runs without an '
                       'error.']},
           {'title': 'Step 3: Your first call with the provider SDK',
            'do': 'Create `sdk_hello.py`. The client reads your key from the environment on its own. Replace '
                  '`your-model-name` with a model from your provider’s model list.',
            'code': 'from anthropic import Anthropic\n'
                    '\n'
                    'client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment\n'
                    '\n'
                    'reply = client.messages.create(\n'
                    '    model="your-model-name",\n'
                    '    max_tokens=300,          # a cap on the answer’s length\n'
                    '    system="Answer in plain English, in one sentence.",\n'
                    '    messages=[{"role": "user", "content": "What is a token?"}],\n'
                    ')\n'
                    'print(reply.content[0].text)\n'
                    'print("input tokens:", reply.usage.input_tokens)\n'
                    'print("output tokens:", reply.usage.output_tokens)',
            'expect': 'One sentence about tokens, then two token counts. The input count includes your '
                      'system message and question.',
            'checks': ['Run `python sdk_hello.py`. You get an answer, not a traceback.',
                       'Change `max_tokens` to 5. The answer is cut short, and you understand why.']},
           {'title': 'Step 4: The same call through LangChain',
            'do': 'Create `lc_hello.py`. Only the setup changes: a string names the provider and the model, '
                  'and the call is `invoke`.',
            'code': 'from langchain.chat_models import init_chat_model\n'
                    '\n'
                    'model = init_chat_model(\n'
                    '    "anthropic:your-model-name",   # "provider:model"; swap the prefix to change '
                    'provider\n'
                    '    max_tokens=300,\n'
                    '    temperature=0,                 # low randomness: better for a repeatable script\n'
                    ')\n'
                    'reply = model.invoke([\n'
                    '    ("system", "Answer in plain English, in one sentence."),\n'
                    '    ("user", "What is a token?"),\n'
                    '])\n'
                    'print(reply.content)\n'
                    'print(reply.usage_metadata)        # input_tokens, output_tokens, total_tokens',
            'expect': 'The same kind of answer, and a dictionary of token counts.',
            'checks': ['Compare the token counts with step 3. They should be close, not always identical.',
                       'Change `"anthropic:"` to another provider’s prefix and install its package. Nothing '
                       'else in the code changes.']},
           {'title': 'Step 5: Stream the answer as it is written',
            'do': 'Streaming prints words as they arrive, so the user does not wait for the full answer. '
                  'Create `stream_hello.py` with the SDK.',
            'code': 'from anthropic import Anthropic\n'
                    '\n'
                    'client = Anthropic()\n'
                    '\n'
                    'with client.messages.stream(\n'
                    '    model="your-model-name",\n'
                    '    max_tokens=300,\n'
                    '    messages=[{"role": "user", "content": "Explain a context window in three bullet '
                    'points."}],\n'
                    ') as stream:\n'
                    '    for text in stream.text_stream:\n'
                    '        print(text, end="", flush=True)\n'
                    '    final = stream.get_final_message()\n'
                    '\n'
                    'print()\n'
                    'print("output tokens:", final.usage.output_tokens)',
            'expect': 'Text appearing in small pieces, then the final token count once the answer ends.',
            'checks': ['The first words appear before the answer is finished.',
                       'The final token count matches what you would see without streaming.']},
           {'title': 'Step 6: Count tokens and work out the cost',
            'do': 'Providers charge per million input tokens and per million output tokens, at different '
                  'rates. Put the rates in one place, then compute cost from the usage you already get back. '
                  'Create `cost.py`.',
            'code': '# USD per million tokens. Copy these from your provider’s current price page.\n'
                    'PRICE = {"input": 0.0, "output": 0.0}\n'
                    '\n'
                    'def cost_usd(input_tokens: int, output_tokens: int, price: dict = PRICE) -> float:\n'
                    '    return (input_tokens * price["input"] + output_tokens * price["output"]) / '
                    '1_000_000\n'
                    '\n'
                    '# self-check: 1,000,000 input tokens at $3 per million is $3\n'
                    'assert cost_usd(1_000_000, 0, {"input": 3.0, "output": 15.0}) == 3.0\n'
                    'assert cost_usd(0, 1_000_000, {"input": 3.0, "output": 15.0}) == 15.0',
            'expect': 'Nothing printed when the file runs, because the asserts pass silently. A failing '
                      'assert stops the script with a message.',
            'checks': ['Run `python cost.py`. No error appears.',
                       'Add `cost_usd(reply.usage.input_tokens, reply.usage.output_tokens)` after the call '
                       'in step 3, with your real prices filled in.']},
           {'title': 'Step 7: Handle rate limits and transient errors',
            'do': 'A provider can refuse a request when you send too many, or when its servers are busy. '
                  'Retry those errors with a growing wait. Do not retry a bad request, because it will fail '
                  'the same way every time.',
            'code': 'import time\n'
                    'import anthropic\n'
                    'from anthropic import Anthropic\n'
                    '\n'
                    'client = Anthropic(max_retries=3)  # the SDK retries some errors itself, with its own '
                    'backoff\n'
                    '\n'
                    'def ask_with_backoff(prompt: str, attempts: int = 4):\n'
                    '    for n in range(attempts):\n'
                    '        try:\n'
                    '            return client.messages.create(\n'
                    '                model="your-model-name",\n'
                    '                max_tokens=300,\n'
                    '                messages=[{"role": "user", "content": prompt}],\n'
                    '            )\n'
                    '        except anthropic.RateLimitError:\n'
                    '            if n == attempts - 1:\n'
                    '                raise                 # out of attempts: let the caller decide\n'
                    '            time.sleep(2 ** n)        # waits 1s, then 2s, then 4s\n'
                    '        # anthropic.BadRequestError is not caught: a bad request will not succeed on '
                    'retry',
            'expect': 'Normal answers when the service is fine. Under load, a short pause and then an '
                      'answer, not a crash.',
            'checks': ['You can explain why the wait doubles each time.',
                       'You can name one error that should be retried and one that should not.']},
           {'title': 'Step 8: Put it together: `ask.py`',
            'do': 'One script that asks a question from the command line, streams the answer, prints the '
                  'cost, and handles a rate limit. Build it from the pieces above.',
            'code': 'import sys\n'
                    'import time\n'
                    'import anthropic\n'
                    'from anthropic import Anthropic\n'
                    'from dotenv import load_dotenv\n'
                    '\n'
                    'load_dotenv()                          # reads .env if present; the key stays out of '
                    'this file\n'
                    'client = Anthropic(max_retries=2)\n'
                    'MODEL = "your-model-name"\n'
                    'PRICE = {"input": 0.0, "output": 0.0}  # USD per million tokens, from your provider’s '
                    'price page\n'
                    '\n'
                    'def cost_usd(i, o):\n'
                    '    return (i * PRICE["input"] + o * PRICE["output"]) / 1_000_000\n'
                    '\n'
                    'def ask(question: str):\n'
                    '    for n in range(4):\n'
                    '        try:\n'
                    '            with client.messages.stream(\n'
                    '                model=MODEL, max_tokens=400,\n'
                    '                messages=[{"role": "user", "content": question}],\n'
                    '            ) as stream:\n'
                    '                for text in stream.text_stream:\n'
                    '                    print(text, end="", flush=True)\n'
                    '                return stream.get_final_message()\n'
                    '        except anthropic.RateLimitError:\n'
                    '            print(f"\\n[rate limited, retrying in {2 ** n}s]")\n'
                    '            time.sleep(2 ** n)\n'
                    '    raise SystemExit("gave up after 4 attempts")\n'
                    '\n'
                    'if __name__ == "__main__":\n'
                    '    question = " ".join(sys.argv[1:]) or input("Ask: ")\n'
                    '    final = ask(question)\n'
                    '    u = final.usage\n'
                    '    print(f"\\n\\ntokens in {u.input_tokens}, out {u.output_tokens}, cost '
                    '${cost_usd(u.input_tokens, u.output_tokens):.6f}")',
            'expect': 'Run `python ask.py "What is a context window?"`. The answer streams, then a line with '
                      'token counts and a dollar amount.',
            'checks': ['Ask two questions in a row. Each run is independent: nothing is remembered between '
                       'them.',
                       'Leave `PRICE` at zero and note that the cost shows $0.000000. Fill in real prices '
                       'before you trust the number.']}],
 'cheat': [['The call says “authentication failed”',
            'The key is missing, misspelled or from another account. Check the environment variable in the '
            'same terminal'],
           ['The script hangs or prints nothing',
            'Streaming needs the loop over text_stream. Without it, nothing prints until the end'],
           ['The answer is cut off mid-sentence',
            'max_tokens was reached. Raise it, or ask for a shorter answer'],
           ['You get a 429 error',
            'Rate limit. Wait and retry with backoff, and check your account’s limits'],
           ['The bill is higher than expected',
            'Output tokens cost more than input tokens. Long answers cost the most']],
 'quiz': [['Why keep the API key in an environment variable instead of the code?',
           'Code gets shared, committed and copied. A key in the code leaks with it, and whoever has it can '
           'spend your money. An environment variable or an ignored .env file keeps it on your machine '
           'only.'],
          ['Your call returns a 400 Bad Request. Should your code retry it?',
           'No. A 400 means the request itself is wrong, such as a bad model name or a malformed message. It '
           'fails the same way every time. Fix the request.'],
          ['Output tokens cost more than input tokens. What does that change in your design?',
           'Ask for short answers when you can, set max_tokens, and do not let the model write long text you '
           'will not use. Input can be large; a long answer is what drives the bill.'],
          ['What does LangChain’s init_chat_model give you that the SDK call does not?',
           'One call shape across providers, chosen by a string, and a base for LangGraph, tools and evals '
           'later. The cost is one more layer, and new provider features may reach the SDK before '
           'LangChain.']],
 'done': ['`ask.py` answers a question, streams it, and prints token counts and a cost.',
          'Your key is in an environment variable or `.env`, and git ignores that file.',
          'You can make the same call through the SDK and through LangChain, and say what changed between '
          'them.',
          'You have set real prices in `PRICE` and checked one cost by hand.',
          'You can explain which errors to retry and which to let fail.'],
 'sources': 'Package names, model names, prices and parameter names change. Before you run a step, check '
            'your provider’s docs and LangChain’s current docs. The code here follows the Anthropic Python '
            'SDK and LangChain’s init_chat_model. Keep your key out of screenshots and shared files.'}
