LESSON = {
    'crumb': 'AI21, Phase 6: Safety, evals & observability, a code guide',
    'summary': 'Record what every model and tool call did: latency, tokens, cost, errors, and the step it belonged to. Build the tracer in code first, then see how a tracing platform does the same job.',
    'lede': [
        'When an agent is slow, expensive or wrong, a trace shows which call caused it. Without traces you are guessing.',
        'A trace is a tree of spans. Each span records one step: its name, when it started, how long it took, its inputs and outputs, and any error.',
        'You will build a small tracer with a decorator, summarise its records, and see the same ideas in tools such as LangSmith and OpenTelemetry.',
    ],
    'flow_title': 'One request as a trace',
    'flow': [
        ('Root span', 'The whole request, from the user’s question to the answer.'),
        ('Model span', 'One model call: model name, tokens in and out, latency.'),
        ('Tool span', 'One tool run: name, arguments, result or error.'),
        ('Summary', 'Totals per request, and percentiles across requests.'),
    ],
    'concepts': [
        ('Spans, and what to record on each one', [
            ('cols', [
                ('Every span', [
                    'Name, start time, duration, parent span',
                    'Status: ok or error, with the error message',
                ]),
                ('Model spans', [
                    'Model name and version',
                    'Input and output tokens, so cost can be computed',
                ]),
            ]),
            ('ul', [
                'Record inputs and outputs carefully: they can contain personal data (AI19). Redact before storing.',
                'Keep the trace even when the call fails. An error is the most useful record.',
                'Standard names help. OpenTelemetry defines GenAI attributes for model calls, so one tool can read another’s traces.',
            ]),
        ]),
    ('Standard names and tracing platforms', [('ul', ['OpenTelemetry’s GenAI conventions name the attributes so any backend can read them, for example `gen_ai.operation.name`, `gen_ai.request.model`, `gen_ai.provider.name`, `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens`. Use these names on your own spans.', '**LangSmith**: set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY`, and LangChain and LangGraph runs are traced with no code changes.', '**Langfuse** is an open-source alternative you can host yourself; it plugs into LangChain through a callback handler, or reads OpenTelemetry. Pick one platform and use it everywhere.'])]),
    ],
    'build_intro': 'Build `tracing.py` in one file, one step at a time. The model call is a fake that reports token counts, so every step runs offline. Swap in your SDK call from AI3 when you have a key.',
    'steps': [
        {
            'title': 'Step 1: A decorator that records each call',
            'do': 'Create `tracing.py`. The decorator times the call, records the name and status, and writes one JSON line per span. It re-raises errors, so tracing never hides a failure.',
            'code': '''import functools
import json
import time

SPANS = []

def traced(name):
    def wrap(fn):
        @functools.wraps(fn)
        def inner(*args, **kwargs):
            span = {"name": name, "status": "ok", "error": None}
            start = time.perf_counter()
            try:
                result = fn(*args, **kwargs)
                if isinstance(result, dict) and "usage" in result:
                    span["input_tokens"] = result["usage"]["input_tokens"]
                    span["output_tokens"] = result["usage"]["output_tokens"]
                return result
            except Exception as e:
                span["status"] = "error"
                span["error"] = f"{type(e).__name__}: {e}"
                raise
            finally:
                span["latency_ms"] = round((time.perf_counter() - start) * 1000, 2)
                SPANS.append(span)
                print(json.dumps(span))
        return inner
    return wrap

@traced("fake_model")
def fake_model(prompt):
    time.sleep(0.05)
    return {"text": "Refunds take 5 business days.", "usage": {"input_tokens": 40, "output_tokens": 9}}

fake_model("how long do refunds take")
assert SPANS[-1]["status"] == "ok" and SPANS[-1]["input_tokens"] == 40
print("span check passed")''',
            'expect': 'One JSON line with the name, status ok, token counts and a latency of about 50 ms, then `span check passed`.',
            'checks': [
                'Explain why the `finally` block records the span even when the call raises.',
                'Remove the `raise` and run a failing call. Explain what the caller would see, and why that is worse.',
            ],
        },
        {
            'title': 'Step 2: Nest spans into a request',
            'do': 'Add a parent id, so a tool span and a model span belong to one request. A simple stack is enough for one thread. Real tracers do this with context propagation.',
            'code': '''import contextvars

CURRENT_PARENT = contextvars.ContextVar("parent", default=None)
REQUEST_SPANS = []

def traced_child(name):
    def wrap(fn):
        @functools.wraps(fn)
        def inner(*args, **kwargs):
            parent = CURRENT_PARENT.get()
            my_id = len(REQUEST_SPANS) + 1
            token = CURRENT_PARENT.set(my_id)
            start = time.perf_counter()
            span = {"id": my_id, "parent": parent, "name": name, "status": "ok"}
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                span["status"] = "error"
                span["error"] = f"{type(e).__name__}: {e}"
                raise
            finally:
                span["latency_ms"] = round((time.perf_counter() - start) * 1000, 2)
                REQUEST_SPANS.append(span)
                CURRENT_PARENT.reset(token)
        return inner
    return wrap

@traced_child("lookup_order")
def lookup_order(order_id):
    return "shipped"

@traced_child("answer")
def answer(question):
    status = lookup_order("1042")
    return f"Order 1042 is {status}."

print(answer("where is order 1042"))
print([(s["name"], s["parent"]) for s in REQUEST_SPANS])''',
            'expect': 'The answer, then two spans: `lookup_order` with parent 1 and `answer` with parent None. The child points at its parent.',
            'checks': [
                'Call `lookup_order` twice from `answer`. Confirm both children point at the same parent.',
            ],
        },
        {
            'title': 'Step 3: Summarise the traces',
            'do': 'Add a summary: total tokens, the slowest span, the number of errors, and percentiles of latency. Percentiles matter more than averages, because one slow call hides in an average.',
            'code': '''def percentile(values, p):
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round(p / 100 * (len(ordered) - 1))))
    return ordered[index]

def summarise(spans):
    latencies = [s["latency_ms"] for s in spans]
    return {
        "calls": len(spans),
        "errors": sum(1 for s in spans if s["status"] == "error"),
        "input_tokens": sum(s.get("input_tokens", 0) for s in spans),
        "output_tokens": sum(s.get("output_tokens", 0) for s in spans),
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
    }

fake_latencies = [100.0] * 9 + [2000.0]    # one slow call in ten
fake_spans = [{"latency_ms": x, "status": "ok"} for x in fake_latencies]
print(summarise(fake_spans))
assert summarise(fake_spans)["p50_ms"] == 100.0
assert summarise(fake_spans)["p95_ms"] == 2000.0
print("summary checks passed")''',
            'expect': 'A summary where the median is 100 ms and the 95th percentile is 2000 ms, so the slow call shows up. `summary checks passed`.',
            'checks': [
                'Compute the average of the same list. Explain why it hides the problem the percentile shows.',
            ],
        },
        {
            'title': 'Step 4: Turn tokens into cost',
            'do': 'Add a cost line per model. Prices are per million tokens, and change over time, so keep them in one table with a date you checked them. The numbers below are placeholders.',
            'code': '''PRICES = {  # USD per million tokens, placeholders: copy from your provider, with the date you checked
    "your-model-name": {"input": 1.0, "output": 5.0, "checked": "YYYY-MM-DD"},
}

def cost_usd(model, input_tokens, output_tokens):
    p = PRICES[model]
    return (input_tokens * p["input"] + output_tokens * p["output"]) / 1_000_000

assert round(cost_usd("your-model-name", 1_000_000, 0), 2) == 1.0
print("cost per call:", round(cost_usd("your-model-name", 40, 9), 8))''',
            'expect': 'A tiny cost per call, and the assert passes. The price table is the part to keep current.',
            'checks': [
                'Find the current price for your model in its provider’s pricing page, and write it in the table with today’s date.',
            ],
        },
        {
            'title': 'Step 5: Break it: an error that leaves no record',
            'do': 'Change the decorator so it returns None when the call fails, instead of re-raising. Then check the summary. The error count is zero, although a call failed. Put the re-raise back, and explain what the swallowed error would have cost.',
            'code': '''def swallowing(fn):
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception:
            return None
    return inner

@swallowing
def flaky_model(prompt):
    raise TimeoutError("model did not answer")

print("result:", flaky_model("hi"))
print("traced errors:", sum(1 for s in SPANS if s["status"] == "error"))''',
            'expect': 'The result is None and the traced error count is 0, although the call failed. The failure is invisible to the trace and to the caller.',
            'checks': [
                'Explain which is worse for a user: an error message, or a silent None that becomes an empty answer.',
            ],
        },
        {
            'title': 'Step 6: The same ideas in a tracing platform',
            'do': 'No code runs here. Tracing platforms record the same spans, but you do not write the decorator yourself. LangChain-based code can send traces to LangSmith when you set its environment variables; check the current LangSmith docs for the exact names. OpenTelemetry is the vendor-neutral option: its GenAI conventions name the same fields you recorded by hand.',
            'code': None,
            'expect': 'You can point to each field from this lesson in the platform trace view: name, parent, latency, tokens, error.',
            'checks': [
                'Pick one trace from a real run. Find the slowest span, and say which change would reduce it.',
            ],
        },
    ],
    'done': [
        'Your decorator records every span, including the failed ones, and re-raises errors.',
        'You can rebuild a request tree from parent ids.',
        'You can explain why percentiles beat averages for latency.',
        'You can say what a silent error costs, and why traces must not hide them.',
    ],
    'cheat': [
        ('The trace is missing the failed calls', 'The error path does not record the span. Record in a finally block'),
        ('The latency looks fine but users wait', 'Use percentiles, and check the slowest spans, not the average'),
        ('The cost estimate is off', 'Check the price table date, and whether the model name matches the price row'),
        ('The trace stores personal data', 'Redact inputs and outputs before the span is stored (AI19)'),
        ('Spans from different requests are mixed', 'Use a request id on every span, and a per-request context'),
    ],
    'quiz': [
        ('Why record a span even when the call fails?', 'The failure is the most useful record. A trace without errors hides the calls that caused the problems.'),
        ('Why use percentiles for latency?', 'An average hides a few very slow calls. The 95th percentile shows what the slowest 5 percent of users experience.'),
        ('What does a parent id give you that a flat log does not?', 'The tree of one request: which tool call happened inside which model call, and where the time went.'),
        ('Why keep prices in a table with a date?', 'Prices change. A table with a date tells you when the cost numbers were last checked, so old numbers are not trusted silently.'),
    ],
    'sources': 'Sources: OpenTelemetry GenAI semantic conventions; the LangSmith tracing documentation (environment variables are named there, check them before use). The decorator and summaries are a teaching version.',
}
