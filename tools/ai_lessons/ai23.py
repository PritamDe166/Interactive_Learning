LESSON = {
    'crumb': 'AI23, Phase 7: Production & AI system design, a code guide',
    'summary': 'Cut cost and latency without cutting quality: route easy requests to a smaller model, cache repeated answers, fall back when a provider fails, and batch work that does not need an immediate reply.',
    'lede': [
        'Most requests do not need the largest model. Sending everything to it is the most common reason an AI bill grows faster than usage.',
        'Four levers do most of the work: routing, caching, fallback and batching. Each one trades a little complexity for money or speed.',
        'You will build each lever around fake providers, so you can measure the effect without spending anything.',
    ],
    'flow_title': 'One request through the four levers',
    'flow': [
        ('Cache', 'Has this exact question been answered recently? Return it.'),
        ('Route', 'Easy request: the small model. Hard request: the large one.'),
        ('Fallback', 'If the chosen provider fails, try the next one.'),
        ('Batch', 'Work that can wait goes into one batch, at a lower price.'),
    ],
    'concepts': [
        ('Each lever, and what it costs you', [
            ('cols', [
                ('Routing', [
                    'Saves the most, when most traffic is simple',
                    'Risk: a hard request sent to the small model gets a worse answer',
                ]),
                ('Caching', [
                    'Free answers for repeated questions',
                    'Risk: a stale answer after the source changed',
                ]),
                ('Fallback and batching', [
                    'Fallback keeps the product up when one provider fails',
                    'Batching lowers price for work that can wait; check the provider’s terms',
                ]),
            ]),
            ('ul', [
                'Measure before and after each change. A cheaper model that fails 5 percent more often may cost more in retries and support.',
                'Prompt caching at the provider (a long shared prefix) is a separate feature. Check the current docs for its rules and minimum sizes.',
            ]),
        ]),
    ],
    'build_intro': 'Build `cost_latency.py` in one file, one step at a time. The providers are fake: each has a price, a delay and a failure rule, so every lever can be measured offline.',
    'steps': [
        {
            'title': 'Step 1: Fake providers with prices and delays',
            'do': 'Create `cost_latency.py`. Each fake provider has a name, a price per call, a latency and a failure flag. Real prices come from the provider’s price page; these numbers exist only to measure the levers.',
            'code': '''import time

class FakeProvider:
    def __init__(self, name, price_per_call, latency_s, fails=False):
        self.name, self.price = name, price_per_call
        self.latency_s, self.fails = latency_s, fails
        self.calls = 0

    def ask(self, question):
        self.calls += 1
        time.sleep(self.latency_s)
        if self.fails:
            raise ConnectionError(f"{self.name} is unavailable")
        return f"{self.name} answer to: {question}"

SMALL = FakeProvider("small", price_per_call=0.001, latency_s=0.05)
LARGE = FakeProvider("large", price_per_call=0.01, latency_s=0.3)

start = time.perf_counter()
SMALL.ask("how long do refunds take")
print("small:", round(time.perf_counter() - start, 2), "s, cost", SMALL.price)
assert SMALL.calls == 1''',
            'expect': 'One line with the small provider’s latency, about 0.05 seconds, and its cost of 0.001.',
            'checks': [
                'Call the large provider once and compare the time and cost. Write down the ratio of cost to latency between the two.',
            ],
        },
        {
            'title': 'Step 2: Route easy requests to the small model',
            'do': 'Add a router. A request is easy when it is short and has no hard markers. This rule is a stand-in: a real router is often a small classifier model, tested against labelled examples.',
            'code': '''HARD_MARKERS = ("why", "compare", "explain", "analyse", "calculate")

def route(question):
    if len(question) > 120 or any(m in question.lower() for m in HARD_MARKERS):
        return LARGE
    return SMALL

SMALL.calls = LARGE.calls = 0
for q in ["how long do refunds take", "explain why my refund is late"]:
    provider = route(q)
    print(provider.name, "<-", q)
assert route("how long do refunds take") is SMALL
assert route("explain why my refund is late") is LARGE''',
            'expect': 'The easy question goes to `small`, the explanation request goes to `large`.',
            'checks': [
                'Write five real questions from your own use. Route them, and check by hand which ones the small model should answer. Count the mistakes.',
            ],
        },
        {
            'title': 'Step 3: Cache repeated answers',
            'do': 'Add an exact-match cache keyed by a normalised question. Repeated questions skip the model entirely. The cache has a time-to-live, so an old answer expires when the source may have changed.',
            'code': '''import time as clock

CACHE = {}
TTL_S = 3600

def cache_key(question):
    return " ".join(question.lower().split())

def cached_ask(question, provider):
    key = cache_key(question)
    hit = CACHE.get(key)
    if hit and clock.time() - hit["at"] < TTL_S:
        return hit["answer"], "cache"
    answer = provider.ask(question)
    CACHE[key] = {"answer": answer, "at": clock.time()}
    return answer, "model"

LARGE.calls = 0
_, src1 = cached_ask("How long do refunds take?", LARGE)
_, src2 = cached_ask("how long do refunds   take?", LARGE)
print(src1, src2, "model calls:", LARGE.calls)
assert (src1, src2, LARGE.calls) == ("model", "cache", 1)''',
            'expect': '`model cache model calls: 1`. The second, differently spaced question came from the cache.',
            'checks': [
                'Set `TTL_S` to 0, run again, and explain what changed.',
                'Explain why an exact-match cache misses a question that means the same thing. What would a semantic cache add, and what risk would it bring?',
            ],
        },
        {
            'title': 'Step 4: Fall back when a provider fails',
            'do': 'Add a fallback. Try the first provider; if it raises, try the next. Log which one answered, so a silent failover does not hide a problem.',
            'code': '''def ask_with_fallback(question, providers):
    errors = []
    for provider in providers:
        try:
            return provider.ask(question), provider.name
        except ConnectionError as e:
            errors.append(str(e))
    raise RuntimeError("all providers failed: " + "; ".join(errors))

BROKEN = FakeProvider("primary", price_per_call=0.002, latency_s=0.05, fails=True)
answer, who = ask_with_fallback("how long do refunds take", [BROKEN, SMALL])
print("answered by:", who)
assert who == "small"''',
            'expect': '`answered by: small`. The primary failed and the fallback answered.',
            'checks': [
                'Make every provider fail. Confirm the error names both failures, and decide what the user sees.',
            ],
        },
        {
            'title': 'Step 5: Batch work that can wait',
            'do': 'Collect requests that do not need an immediate reply, and send them together. Batch pricing and limits differ by provider, so this step shows the shape: group, send, and map the answers back by ID.',
            'code': '''def run_batch(items, provider, size=10):
    results = {}
    for i in range(0, len(items), size):
        chunk = items[i:i + size]
        for item_id, question in chunk:              # one call per item here; a provider batch API would send the chunk at once
            results[item_id] = provider.ask(question)
    return results

jobs = [(f"job-{n}", f"question {n}") for n in range(25)]
SMALL.calls = 0
out = run_batch(jobs, SMALL, size=10)
print(len(out), "answers, small calls:", SMALL.calls)
assert len(out) == 25 and SMALL.calls == 25''',
            'expect': '`25 answers, small calls: 25`. Grouping alone saves nothing in this version; a provider batch API is what saves money, and this code shows where it would plug in.',
            'checks': [
                'Look up your provider’s batch API. Note its price, its turnaround time, and whether it supports your model. Write one sentence on when a batch is worth the wait.',
            ],
        },
    ],
    'done': [
        'You measured a cost and a latency for each provider, with the same question.',
        'You routed easy and hard requests differently, and counted your routing mistakes by hand.',
        'Your cache answers repeated questions and expires old ones.',
        'Your fallback names the provider that answered, and reports when all fail.',
    ],
    'cheat': [
        ('The bill is high, but traffic is normal', 'Route simple requests to a smaller model, and check which requests use the large one'),
        ('Answers got worse after routing', 'The router sends hard requests to the small model. Test the router on labelled examples'),
        ('Users see old answers', 'The cache TTL is too long, or the key ignores a setting that changed the answer'),
        ('A failover hides a problem', 'Log the provider that answered, and alert when the fallback is used too often'),
        ('The batch is slow', 'Batches trade time for price. Keep interactive requests out of the batch'),
    ],
    'quiz': [
        ('What is the main risk of routing to a smaller model?', 'A hard request answered by the small model gets a worse answer, and nothing in the response shows it. Test the router on labelled examples.'),
        ('Why does an exact-match cache need a time-to-live?', 'The source behind an answer can change. A TTL bounds how long a stale answer can be served.'),
        ('Why log which provider answered after a fallback?', 'Otherwise a failover that happens every day looks like normal service, and the primary provider’s failure goes unnoticed.'),
        ('Why measure cost and latency before and after each lever?', 'A change can save money and lose quality or time. Only a measurement shows the net effect.'),
    ],
    'sources': 'Sources: provider pricing and batch documentation (check current prices and terms before use); the standard routing, caching and fallback patterns. The providers in this lesson are fakes with invented prices, for measurement only.',
}
