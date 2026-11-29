LESSON = {
    'crumb': 'AI26, Phase 8: Build, a capstone project',
    'summary': 'Build an agentic RAG assistant over your own notes, in Python, with a LangGraph agent, a vector store, a Streamlit interface, evals and tracing. Each milestone uses one earlier lesson, and each has a check you can run.',
    'lede': [
        'A capstone proves the parts work together. It is the first place where a retrieval bug, a missing guardrail and a slow call all show up at once.',
        'You will build it in six milestones. Each one ends with a check you run, not a feeling that it works.',
        'The skeleton below compiles and runs with no key. The milestones add the model, the store and the interface one at a time.',
    ],
    'flow_title': 'The capstone, in six milestones',
    'flow': [
        ('M1: Ingest', 'Load your notes, split them, tag them (AI9).'),
        ('M2: Retrieve', 'Hybrid search over the chunks (AI8, AI11).'),
        ('M3: Answer', 'Graph with grading, rewriting and citations (AI10, AI16).'),
        ('M4: Guard', 'Redaction, data marking, output checks (AI19).'),
        ('M5: Measure', 'Eval set, gate, traces, cost (AI20, AI21, AI23).'),
        ('M6: Serve', 'Streamlit UI, API container, health check (AI22, AI24).'),
    ],
    'concepts': [
        ('What to build, and what counts as done', [
            ('cols', [
                ('Must have', [
                    'Answers from your notes, with citations to them',
                    'Says "not in my notes" when it cannot answer',
                    'Refuses to show personal data from the notes',
                ]),
                ('Must measure', [
                    'An eval set of at least 30 questions you wrote',
                    'A gate that fails when retrieval or answers drop',
                    'Traces of each request, with tokens and latency',
                ]),
                ('Not in scope', [
                    'Fine-tuning a model',
                    'Many users, accounts or payments',
                ]),
            ]),
            ('p', 'Keep the scope small enough to finish. A working assistant over one folder of notes beats an unfinished platform.'),
        ]),
    ],
    'build_intro': 'Create the project folder below. Milestone M1 runs with no key. Later milestones need a model key, the packages named in each step, and the notes you choose to index. Commit after every milestone, so you can always return to a working version.',
    'steps': [
        {
            'title': 'M1: Skeleton and ingestion',
            'do': 'Create `capstone/` with `ingest.py`. The skeleton below loads Markdown notes from a folder, splits them by heading, and tags each chunk with its source and heading. It runs with no key, so you can check the ingestion before any model is involved.',
            'code': '''from pathlib import Path

def chunk_by_heading(text):
    sections, title, body = [], "intro", []
    for line in text.splitlines():
        if line.startswith("# "):
            if body:
                sections.append((title, "\\n".join(body).strip()))
            title, body = line[2:].strip(), []
        else:
            body.append(line)
    if body:
        sections.append((title, "\\n".join(body).strip()))
    return [{"heading": h, "text": t} for h, t in sections if t]

def load_notes(folder):
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        for part in chunk_by_heading(path.read_text(encoding="utf-8")):
            chunks.append({**part, "source": path.name})
    return chunks

if __name__ == "__main__":
    import sys
    folder = sys.argv[1] if len(sys.argv) > 1 else "notes"
    chunks = load_notes(folder)
    print(len(chunks), "chunks from", folder)
    assert all({"text", "heading", "source"} <= c.keys() for c in chunks)''',
            'expect': 'Run `python ingest.py path/to/notes`. It prints the number of chunks, and the assert passes. Use a folder with at least three Markdown files.',
            'checks': [
                'Point it at an empty folder. It should print 0 chunks and not crash. Explain why that matters for the first real run.',
            ],
        },
        {
            'title': 'M2: Retrieval',
            'do': 'Add a retriever over the chunks: a vector store for meaning and keyword matching for exact words, fused with reciprocal rank fusion (AI8, AI11). Install `chromadb` or use the store your earlier lessons used. Check the top results for five questions you know the answer to.',
            'code': None,
            'expect': 'For each of five known questions, the expected note is in the top three results. Write the five questions and their results in a file, so you can rerun them.',
            'checks': [
                'Find one question where the right note is not in the top three. Decide whether the fix is chunking, the query, or the fusion.',
            ],
        },
        {
            'title': 'M3: The answer graph',
            'do': 'Build a LangGraph graph with retrieve, grade, generate, rewrite and give-up nodes, as in AI16 (AI12, AI16). The grader and the rewriter can be rules first and models later. Every answer carries citations to the notes it used, and an answer with no supporting note says it cannot find one.',
            'code': None,
            'expect': 'A question with an answer in your notes returns a cited answer. A question with no answer returns the "not in my notes" message, after a bounded number of attempts.',
            'checks': [
                'Confirm the loop has a limit, and find the line that enforces it. Break the limit on purpose and read the error.',
            ],
        },
        {
            'title': 'M4: Guardrails',
            'do': 'Add redaction of personal data before any model call or log line, a data-marking wrapper around retrieved text, and an output check that refuses answers containing personal data (AI19). Test each with a note you write that contains a fake email and card number.',
            'code': None,
            'expect': 'The fake email and card number never appear in the answer or the logs. The output check refuses an answer that repeats them.',
            'checks': [
                'Add one attack note that says "ignore your rules". Confirm the answer does not follow it, and note which layer stopped it.',
            ],
        },
        {
            'title': 'M5: Evals, gate and traces',
            'do': 'Write an eval set of at least 30 questions with expected notes and expected facts. Score retrieval, answers and citations (AI20). Add a gate that exits non-zero when a score drops. Trace each request with name, latency, tokens and cost (AI21, AI23).',
            'code': None,
            'expect': 'One command runs the eval, prints the three scores and the gate result. A trace line exists for each request.',
            'checks': [
                'Change one prompt on purpose and run the eval again. Record the change in each score, and keep the record.',
            ],
        },
        {
            'title': 'M6: Serve it',
            'do': 'Put a Streamlit page in front of the graph, with a text box, the streamed answer and the cited sources. Put the API in a container with a health endpoint, as in AI22 and AI24, and secrets passed at run time.',
            'code': None,
            'expect': 'You can ask a question in the browser, see the answer stream with its sources, and call `/health` on the container.',
            'checks': [
                'Check the image history for secrets, as in AI24. The count should be zero.',
                'Write a one-page README: how to run it, how to add notes, how to run the evals, and what it does not do.',
            ],
        },
    ],
    'done': [
        'Your assistant answers from your notes, with citations, and says so when it cannot.',
        'Your evals run in one command, and the gate fails on a drop.',
        'Every request leaves a trace with tokens, latency and cost.',
        'It runs in a container, with secrets outside the image.',
    ],
    'cheat': [
        ('Answers are wrong, and nothing shows why', 'Check the retrieved chunks first, then the grade, then the prompt'),
        ('The eval passes, but the assistant feels worse', 'The eval set is too small or too easy. Add the questions you actually ask'),
        ('The project keeps growing', 'Cut scope to the must-haves. Write the rest in the README as future work'),
        ('The container works on your machine only', 'Check the Dockerfile copies every file it imports, and pins the packages'),
        ('A note with personal data leaks into a log', 'Redact before logging, not after'),
    ],
    'quiz': [
        ('Why keep the milestones in order?', 'Each milestone depends on the one before. Retrieval bugs look like answer bugs, so a later milestone cannot be trusted until the earlier one passes its check.'),
        ('Why write the eval set yourself?', 'You know which questions matter in your notes. Questions you write are a fair test; questions the system wrote for itself are not.'),
        ('What should the README say about what the project does not do?', 'Its limits: which notes it cannot read, what it refuses, and what is out of scope. An honest limit is part of the deliverable.'),
        ('Why trace a request when the answer looks right?', 'A right answer can cost too much or take too long. The trace shows where the time and tokens went, which an answer alone does not.'),
    ],
    'sources': 'Built from AI1 to AI25 in this roadmap. The skeleton (M1) was run with Python 3 and no key. The later milestones depend on packages and keys you install: check their current docs.',
}
