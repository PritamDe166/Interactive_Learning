from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI20, Phase 6: Safety, evals & observability, a code guide',
    'summary': 'Measure an AI system with a fixed set of questions and known answers. Score retrieval and answers separately, set a pass threshold, and fail the build when quality drops.',
    'lede': [
        'A demo that looks right is not a test. Without measurements you cannot tell whether a change made the system better or worse.',
        'An eval is a dataset of questions with expected results, a scorer for each result, and a threshold that decides pass or fail.',
        'You will build a small harness around a RAG system, break the system on purpose, and watch the gate fail. Everything runs offline.',
    ],
    'flow_title': 'The eval loop',
    'flow': [
        ('Dataset', 'Questions, the source that should be found, and the fact the answer must contain.'),
        ('Run the system', 'Each question goes through the real chain, unchanged.'),
        ('Score', 'Retrieval hit, answer correct, citation valid, measured separately.'),
        ('Gate', 'Compare the scores with a threshold. Fail the run if they fall below it.'),
        ('Change, repeat', 'Every prompt, chunk or model change runs the same eval again.'),
    ],
    'concepts': [
        ('What to measure, and how to judge the hard cases', [
            ('cols', [
                ('Retrieval', [
                    'Did the right document come back in the top results?',
                    'Fix at chunking or retrieval (AI9, AI11)',
                ]),
                ('Answer', [
                    'Does the answer contain the fact the sources support?',
                    'Fix at prompts, grading or the model',
                ]),
                ('Citation', [
                    'Does every citation point at a source that was given?',
                    'Checked by code, as in AI10',
                ]),
            ]),
            ('ul', [
                'Measure each stage separately. If the answer is wrong and retrieval missed, the fix is not the prompt.',
                'Keep the dataset fixed while you change the system, so the scores are comparable.',
                'Start with 20 to 50 cases from real questions. Add a case every time a bug is found.',
            ]),
            ('p', 'Some answers cannot be checked by a substring: a summary, a tone, a refusal. A model can judge them (LLM-as-judge), but the judge is itself a system you must test against human labels.'),
        ]),
    ('RAG metrics and agent trajectories', [('ul', ['**Faithfulness**: is every claim in the answer supported by the retrieved context?', '**Context precision**: are the retrieved chunks relevant, with the relevant ones ranked first? **Context recall**: did retrieval find everything the reference answer needs?', 'Libraries such as RAGAS compute these with a judge model. Check the scores against a sample of human labels before you trust them.', 'For agents, also score the **trajectory**: the right tools, with the right arguments, in a sensible order (step 7).'])]),
    ],
    'build_intro': 'Build `evals.py` in one file, one step at a time. The system under test is a small keyword RAG chain, copied into the file, so the harness has something real to measure. Everything runs offline.',
    'steps': [
        {
            'title': 'Step 1: A system to measure',
            'do': 'Create `evals.py`. The system is a retriever and a fake model with a citation. In a real project you import your own chain instead, and the harness does not change.',
            'code': '''import re

DOCS = {
    "policy.md": "Refunds take 5 business days to reach the original card.",
    "shipping.md": "Shipping is free on orders over 50 dollars.",
    "account.md": "Reset your password from the login page.",
}
STOP = {"the", "a", "is", "to", "how", "do", "my", "what", "of", "on", "your", "from"}

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}

def retrieve(question, k=2):
    q = words(question)
    ranked = sorted(DOCS, key=lambda name: len(q & words(DOCS[name])), reverse=True)
    return [name for name in ranked[:k] if q & words(DOCS[name])]

def system(question):
    sources = retrieve(question)
    if not sources:
        return {"answer": "I could not find that in the sources.", "sources": []}
    best = sources[0]
    return {"answer": f"{DOCS[best]} [{best}]", "sources": sources}

print(system("how long do refunds take"))''',
            'expect': 'A dictionary with the refund sentence, citing policy.md, and `sources` listing policy.md first.',
            'checks': [
                'Ask a question with no answer in the documents. Confirm the system says so, with an empty sources list.',
            ],
        },
        {
            'title': 'Step 2: A dataset with known answers',
            'do': 'Write the cases as data, not as code. Each case has an ID, the question, the source that should be found, and a fact the answer must contain. Include an unanswerable question: the right behaviour is to say so.',
            'code': '''CASES = [
    {"id": "refund-time", "question": "how long do refunds take",
     "expect_source": "policy.md", "expect_fact": "5 business days"},
    {"id": "free-shipping", "question": "is shipping free",
     "expect_source": "shipping.md", "expect_fact": "free"},
    {"id": "password", "question": "how do I reset my password",
     "expect_source": "account.md", "expect_fact": "login page"},
    {"id": "unanswerable", "question": "what is the weather in Lisbon",
     "expect_source": None, "expect_fact": "could not find"},
]
print(len(CASES), "cases")''',
            'expect': '`4 cases`. Four is too few for a real eval; this is the shape, not the size.',
            'checks': [
                'Add a case for a question the system answers wrongly today, and record the actual answer next to the expected one. That is a real regression case.',
            ],
        },
        {
            'title': 'Step 3: Score each case, then the whole run',
            'do': 'Add three scorers: retrieval hit (the expected source is in the top results), answer correct (the expected fact appears), and citation valid (every cited name was given). Then compute the pass rate for each.',
            'code': '''def score_case(case):
    out = system(case["question"])
    if case["expect_source"] is None:
        retrieval = out["sources"] == []
        answer = case["expect_fact"] in out["answer"]
        citation = True
    else:
        retrieval = case["expect_source"] in out["sources"]
        answer = case["expect_fact"] in out["answer"]
        cited = re.findall(r"\\[([a-z.]+)\\]", out["answer"])
        citation = all(c in out["sources"] for c in cited) and bool(cited)
    return {"retrieval": retrieval, "answer": answer, "citation": citation}

def run_eval(cases):
    results = [score_case(c) for c in cases]
    rates = {k: sum(r[k] for r in results) / len(results) for k in ("retrieval", "answer", "citation")}
    return results, rates

results, rates = run_eval(CASES)
for case, r in zip(CASES, results):
    print(case["id"], r)
print({k: round(v, 2) for k, v in rates.items()})''',
            'expect': 'One line per case, with three true or false scores, then the pass rate for each measure. This system should score 1.0 on all three.',
            'checks': [
                'Find one case where retrieval passes and the answer fails, or the reverse. Write down which stage is responsible.',
            ],
        },
        {
            'title': 'Step 4: A gate that fails the build',
            'do': 'Add a threshold for each measure, and an exit code. A CI job treats a non-zero exit as a failed build, so a regression cannot be merged quietly. Set the thresholds from your own baseline, not from a number you wish for.',
            'code': '''import sys

THRESHOLDS = {"retrieval": 0.9, "answer": 0.9, "citation": 1.0}

def gate(rates, thresholds=THRESHOLDS):
    failures = [k for k, t in thresholds.items() if rates[k] < t]
    return failures

failures = gate(rates)
print("failures:", failures or "none")
if failures:
    sys.exit(1)
print("eval gate passed")''',
            'expect': '`failures: none` and `eval gate passed`, with exit code 0.',
            'checks': [
                'Check the exit code with `echo $?` after the run. Explain why exit code 1 is what a CI system needs.',
                'Explain why the citation threshold is 1.0 when the others are 0.9.',
            ],
        },
        {
            'title': 'Step 5: Break it, and watch the gate fail',
            'do': 'Change the system so it stops citing sources. The gate should fail, and the failure should name the measure that dropped.',
            'code': '''original_system = system

def broken_system(question):
    out = original_system(question)
    out["answer"] = out["answer"].split(" [")[0]     # drop the citation
    return out

system = broken_system
_, broken_rates = run_eval(CASES)
system = original_system
print("broken rates:", {k: round(v, 2) for k, v in broken_rates.items()})
print("failures:", gate(broken_rates))''',
            'expect': 'The citation rate drops to 0.25: the three cases that cite now fail, and the unanswerable case passes because it has no citation to check. The failures list names `citation`, so this build would fail.',
            'checks': [
                'Make the retriever worse instead, by returning no sources. Predict which measures fail, then run it. Explain why separate measures make the cause easier to find.',
            ],
        },
        {
            'title': 'Step 6: Where a judge helps, and where it needs testing',
            'do': 'For answers that a substring cannot check, use a judge: a model that gives a score and a short reason. This step is a skeleton, because it needs a model and an API key. Test the judge against cases where you already know the human answer, before you trust it.',
            'code': '''def judge(question, answer, sources):
    # Replace with a model call that returns JSON: {"score": 0 or 1, "reason": "..."}.
    # Ask for one criterion only, e.g. "every claim is supported by the sources".
    raise NotImplementedError("needs a model; see AI3")

# calibration: agree with human labels on a small set before trusting the judge
HUMAN_LABELS = {"refund-time": 1, "unanswerable": 1}
''',
            'expect': 'Nothing runs yet. The judge is a function you can call once a model is connected, and the human labels are the reference it must match.',
            'checks': [
                'Write three human labels for cases you already have. Decide the agreement level you need before you trust the judge, and write it down.',
            ],
        },
    {'title': 'Step 7: Score the agent’s path, not only its answer', 'do': 'An agent can reach the right answer the wrong way, for example cancelling an order without checking it first. Record the tool calls from each run and compare them with the expected path: an exact **trajectory match**, and **tool accuracy** (calls with the right tool and arguments). Install your provider package, set its key, and replace `your-model-name`; with no key, swap in the workshop’s `ScriptedModel`.', 'code': snip('ai20/trajectory.py'), 'expect': 'With a model that skips the status check, the second case prints `DIFFERENT` and the summary reads `trajectory match 1/2, tool accuracy 2/3`. The answer text alone would not have shown it.', 'checks': ['Add a case where the order must not be cancelled (it has shipped) and expect only the status call.', 'Allow either order for independent calls by comparing sorted lists. When is order part of correctness?']},
    ],
    'done': [
        'You measure retrieval, answers and citations separately, on a fixed dataset.',
        'Your gate exits non-zero when a measure falls below its threshold.',
        'You have seen the gate fail on a deliberate break, and can name the measure that failed.',
        'You know a judge needs its own tests before its scores mean anything.',
    ],
    'cheat': [
        ('The score went up but users are unhappy', 'The dataset does not match real questions. Add cases from real traffic'),
        ('The scores change between runs', 'The model or the sampling is not fixed. Set temperature to 0 and pin the model version for evals'),
        ('Everything passes after a prompt change', 'The dataset is too easy, or the cases are the ones you tuned on. Hold some cases back'),
        ('The build is always red', 'The thresholds were set above the baseline. Set them from measured results, then raise them over time'),
        ('A judge gives high scores to everything', 'The judge was never tested against human labels. Calibrate it first'),
    ],
    'quiz': [
        ('Why measure retrieval and answers separately?', 'So you can tell which stage failed. A wrong answer with a missed document needs a retrieval fix, not a prompt fix.'),
        ('What does a CI gate need from the eval script to block a merge?', 'A non-zero exit code when a threshold is missed. Printing the failure is not enough, because CI reads the exit code.'),
        ('Why keep the dataset fixed while you change the system?', 'Otherwise a change in the questions looks like a change in quality. Fixed cases make the scores comparable between runs.'),
        ('Why test a judge against human labels?', 'A judge can be confident and wrong. Until it agrees with humans on known cases, its scores do not measure quality.'),
    ],
    'sources': 'Sources: general evaluation practice for LLM and RAG systems (retrieval and answer metrics, LLM-as-judge with human calibration). Check current evaluation tools, such as RAGAS and LangSmith, before you adopt one. The harness here is a teaching version.',
}
