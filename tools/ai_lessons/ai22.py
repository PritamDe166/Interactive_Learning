from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI22, Phase 7: Production & AI system design, a code guide',
    'summary': 'Serve an AI feature as an HTTP API: validate requests, stream the answer, limit each client, and stop calls that run too long. Test each endpoint with curl.',
    'lede': [
        'A model call is slow and costly. The API around it must protect the model, the budget and the user.',
        'Four habits do most of the work: validate input, stream output, limit each client, and time out every call.',
        'You will build a FastAPI service around a fake model, run it with uvicorn, and test each habit with curl. No key is needed.',
    ],
    'flow_title': 'One request through the service',
    'flow': [
        ('Validate', 'Reject a bad body before any model work starts.'),
        ('Limit', 'Refuse a client that sends too many requests in a window.'),
        ('Call with a timeout', 'The model call has a deadline, so it cannot hang the server.'),
        ('Stream or return', 'Send tokens as they arrive, or one JSON answer.'),
    ],
    'concepts': [
        ('Why each habit exists', [
            ('cols', [
                ('Validate and limit', [
                    'Bad or huge input costs money before it fails',
                    'One client can use the whole budget without a limit',
                ]),
                ('Stream and time out', [
                    'Streaming shows the first words early, which feels faster',
                    'A call without a deadline holds a connection and a worker',
                ]),
            ]),
            ('ul', [
                'Keep the model call async. A blocking call inside an async endpoint stops every other request on that worker.',
                'A long job (a report, a batch) should not hold an HTTP request. Accept it, return a job id, and let the client poll (step 6).',
            ]),
            ('cols', [
                ('In the web layer', [
                    'Request models and status codes',
                    'Streaming responses',
                ]),
                ('In the model client', [
                    'A deadline on every call',
                    'Async calls, or threads for a blocking SDK',
                ]),
                ('In shared infrastructure', [
                    'Rate-limit counts that every instance sees',
                    'A queue for work that takes minutes',
                ]),
            ]),
        ]),
    ('Semantic caching, and the .NET version', [('ul', ['An exact cache only helps when the same text repeats. A **semantic cache** embeds the question and returns a stored answer when an earlier question means the same thing (step 7). In Redis, vector search does the lookup; RedisVL ships a ready-made semantic cache.', 'Only cache answers that do not depend on the user or on fresh data, and set a TTL.', 'The same endpoint in ASP.NET Core, streaming with server-sent events, is in AI18 step 2.'])]),
    ],
    'build_intro': 'Install the packages first: `pip install fastapi uvicorn`. Create `service.py` and run it with `uvicorn service:app --reload`. Each step adds to the same file. The model is a fake, so no key is needed.',
    'steps': [
        {
            'title': 'Step 1: A validated JSON endpoint',
            'do': 'Create `service.py`. A Pydantic model describes the request. FastAPI rejects a body that does not match, before your code runs, so a bad request costs no model call.',
            'code': '''import asyncio
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)

async def fake_model(question: str) -> str:
    await asyncio.sleep(0.05)                 # stands in for a real model call
    return f"Refunds take 5 business days. (you asked: {question})"

@app.post("/ask")
async def ask(req: AskRequest):
    return {"answer": await fake_model(req.question)}''',
            'expect': 'Run `uvicorn service:app`, then `curl -s -X POST localhost:8000/ask -H "Content-Type: application/json" -d \'{"question": "refunds?"}\'` returns a JSON answer. A question of one character returns HTTP 422 with the reason.',
            'checks': [
                'Send `{"question": "x"}` and read the 422 response. Explain why it never reached the model.',
                'Send 600 characters. Confirm the limit rejects it.',
            ],
        },
        {
            'title': 'Step 2: Stream the answer',
            'do': 'Add a streaming endpoint. The model yields pieces, and the response sends each piece as it arrives. The first piece reaches the client while the rest is still being produced.',
            'code': '''from fastapi.responses import StreamingResponse

async def fake_stream(question: str):
    for word in ["Refunds", "take", "5", "business", "days."]:
        await asyncio.sleep(0.05)
        yield word + " "

@app.post("/ask/stream")
async def ask_stream(req: AskRequest):
    return StreamingResponse(fake_stream(req.question), media_type="text/plain")''',
            'expect': '`curl -N -X POST localhost:8000/ask/stream -H "Content-Type: application/json" -d \'{"question": "refunds?"}\'` prints the words one at a time, with the flag `-N` turning off curl’s own buffering.',
            'checks': [
                'Remove `-N` from the curl command and run again. Explain what you see, and why the server did not change.',
            ],
        },
        {
            'title': 'Step 3: A limit per client',
            'do': 'Add a fixed-window limit: at most five requests per client per minute. A real service stores this in a shared store such as Redis, so every server instance agrees. This version keeps it in memory.',
            'code': '''import time
from collections import defaultdict
from fastapi import HTTPException, Request

WINDOW_S, MAX_REQUESTS = 60, 5
hits = defaultdict(list)

def check_rate(client_id: str) -> None:
    now = time.time()
    recent = [t for t in hits[client_id] if now - t < WINDOW_S]
    if len(recent) >= MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="too many requests, try again in a minute")
    recent.append(now)
    hits[client_id] = recent

@app.post("/ask/limited")
async def ask_limited(req: AskRequest, request: Request):
    check_rate(request.client.host)
    return {"answer": await fake_model(req.question)}''',
            'expect': 'The first five requests return an answer. The sixth returns HTTP 429 with the message.',
            'checks': [
                'Make the limit per API key, not per IP address. Explain which one is better when many users share one office network.',
            ],
        },
        {
            'title': 'Step 4: A timeout on every model call',
            'do': 'Wrap the model call in a deadline. If the model is slow, the client gets a clear 504 instead of waiting, and the server frees the worker. Add a slow path to test it.',
            'code': '''async def slow_model(question: str) -> str:
    await asyncio.sleep(10)                   # a model that takes too long
    return "too late"

@app.post("/ask/timed")
async def ask_timed(req: AskRequest):
    try:
        answer = await asyncio.wait_for(slow_model(req.question), timeout=2.0)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="the model did not answer in time")
    return {"answer": answer}''',
            'expect': 'After about two seconds, HTTP 504 with the message. The request did not wait ten seconds.',
            'checks': [
                'Pick a timeout for your own product. Write down what it is based on: the normal latency of the model, plus a margin.',
            ],
        },
        {
            'title': 'Step 5: Break it: a blocking call in an async endpoint',
            'do': 'Replace the async sleep in the fake model with a blocking sleep, and send two requests at once. Watch whether the second waits for the first.',
            'code': '''import time as blocking_time

async def blocking_model(question: str) -> str:
    blocking_time.sleep(2)                    # blocks the whole worker, not just this request
    return "done"

@app.post("/ask/blocking")
async def ask_blocking(req: AskRequest):
    return {"answer": await blocking_model(req.question)}''',
            'expect': 'Two requests started together take about four seconds in total, not two. The blocking call held the event loop, so the second request waited.',
            'checks': [
                'Move the blocking call into `await asyncio.to_thread(blocking_time.sleep, 2)`. Run the same two requests and confirm they overlap.',
            ],
        },
        {
            'title': 'Step 6: Long jobs return a job id',
            'do': 'No code runs here. A report or a batch of documents can take minutes. Do not hold a request open for that. Accept the job, return an id at once, run the work in a queue or background worker, and let the client poll for the result. Queues such as Celery, RQ or a cloud queue are common choices; pick one from its current docs.',
            'code': None,
            'expect': 'You can draw the flow: submit, get an id, poll, receive the result. Each arrow is a separate request.',
            'checks': [
                'Write the three endpoints for a report: submit, status, and result. Name the status values a job can have.',
            ],
        },
    {'title': 'Step 7: A semantic cache', 'do': 'Store each answered question with its embedding; before calling the model, look for a stored question similar enough to reuse. The threshold decides between missed savings and wrong answers. The stand-in embedding counts words so it runs offline; use a real embedding model in practice.', 'code': snip('ai22/semantic_cache.py'), 'expect': 'The same question with different case is a hit. “How long does a refund take?” is a miss: word counts cannot see that refund and refunds mean the same, which a real embedding model would. The shipping question is a miss, as it should be.', 'checks': ['Lower the threshold to 0.55 and run again. The shipping question now gets the refund answer: a wrong answer served fast is worse than a slow right one.', 'Swap `embed` for a real embedding model and find a threshold that catches the paraphrase without the false hit.']},
    ],
    'done': [
        'Your service rejects bad input before any model call.',
        'You have streamed an answer and seen it arrive in pieces.',
        'You have seen a client hit the limit and get a 429.',
        'You have seen a timeout return a 504, and can say how to choose the timeout.',
        'You can explain why a blocking call in an async endpoint hurts every request.',
    ],
    'cheat': [
        ('Users wait with nothing on the screen', 'Stream the answer, and flush early'),
        ('One user runs up the bill', 'Add a per-client limit, and a budget per day'),
        ('Requests pile up and time out', 'A blocking call holds the worker. Keep calls async, or move work to threads or a queue'),
        ('A long report times out the connection', 'Use a job id and a status endpoint, not one long request'),
        ('Two servers apply different limits', 'Keep the limit counts in a shared store, not in memory'),
    ],
    'quiz': [
        ('Why validate with a request model before the model call?', 'Bad input costs nothing to reject, and a model call costs time and money. Validation keeps the expensive call for valid requests.'),
        ('Why does streaming help even when the total time is the same?', 'The first words arrive early, so the user sees progress. The total time may be unchanged; the wait feels shorter.'),
        ('Why is a timeout needed on a model call?', 'Without one, a slow call holds a connection and a worker until it finishes, and a stuck model can exhaust the server.'),
        ('Why keep rate-limit counts in a shared store in production?', 'With several server instances, an in-memory count is per instance, so a client could send more requests than the limit by spreading them out.'),
    ],
    'sources': 'Sources: the FastAPI documentation (request bodies with Pydantic, StreamingResponse, HTTPException); the Python asyncio documentation (wait_for, to_thread). Tested with fastapi 0.165 and uvicorn 0.55 using curl.',
}
