LESSON = {
    'crumb': 'AI10, Phase 3: RAG, a code guide',
    'summary': 'Build the basic RAG chain: retrieve the relevant chunks, build a prompt that forces citations, call the model, and check the citations it returns.',
    'lede': [
        'RAG has three core steps, in order: find the relevant text, put it in the prompt with clear rules, and let the model answer from it.',
        'The model is only as good as what you retrieved. A prompt that says "answer from the sources" does not make the sources right.',
        'You will build the chain offline first, with a simple retriever, then swap in the model and embeddings from AI3 and AI8.',
    ],
    'flow_title': 'The basic RAG chain',
    'flow': [
        ('1. Retrieve', 'Find the chunks that share the question’s meaning or words.'),
        ('2. Build the prompt', 'Number the sources and state the rules, including "say I do not know".'),
        ('3. Call the model', 'It answers from the numbered sources, with citations.'),
        ('4. Check the citations', 'Every citation must point at a source that was actually given.'),
        ('5. Return the answer', 'With its sources, so the user can verify it.'),
    ],
    'concepts': [
        ('Why cite, and what citations cannot prove', [
            ('p', 'A citation turns a claim into something a reader can check. It also lets your code catch one failure mode: an answer that cites a source number that does not exist.'),
            ('ul', [
                'A citation is a claim about where a fact came from. It is not proof the fact is true.',
                'Ask for citations in the prompt, then check them in code. Do not trust the prompt alone.',
                'Keep the sources short and numbered, so a citation is easy to check by eye.',
            ]),
        ]),
        ('Four ways RAG fails', [
            ('cols', [
                ('Wrong chunk', [
                    'The right answer exists, but retrieval missed it',
                    'Fix at retrieval (AI11) or chunking (AI9)',
                ]),
                ('Missing context', [
                    'The chunk has the fact, but not the sentence that qualifies it',
                    'Fix with overlap or a larger chunk',
                ]),
                ('Hallucination', [
                    'The model adds a fact the sources do not contain',
                    'Reduce it with rules that keep answers to the sources. Detect it with evals (AI20)',
                ]),
                ('Invented citation', [
                    'The answer cites [7] when there are two sources',
                    'Fix in code: check every number against the sources',
                ]),
            ]),
        ]),
    ],
    'build_intro': 'Build `rag_chain.py`, one step at a time. Steps 1 to 5 run offline with a keyword retriever and a fake model. Step 6 swaps in a real model, which needs an API key.',
    'steps': [
        {
            'title': 'Step 1: A retriever that finds the right chunk',
            'do': 'Create `rag_chain.py`. The retriever scores each chunk by the words it shares with the question, ignoring common words. Real systems use embeddings (AI8), but the chain logic is the same.',
            'code': '''import re

CHUNKS = [
    {"text": "Refunds take 5 business days to reach the original card.", "source": "policy.md"},
    {"text": "Shipping is free on orders over 50 dollars.", "source": "shipping.md"},
    {"text": "Reset your password from the login page.", "source": "account.md"},
]
STOP = {"the", "a", "an", "is", "to", "of", "on", "over", "do", "how", "my", "your", "from", "what"}

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}

def retrieve(question, chunks=CHUNKS, k=2):
    q = words(question)
    scored = [(len(q & words(c["text"])), c) for c in chunks]
    scored = [(score, c) for score, c in scored if score > 0]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [c for _, c in scored[:k]]

# self-checks
assert retrieve("how long do refunds take")[0]["source"] == "policy.md"
assert retrieve("what is the weather in Lisbon") == []
print("retriever checks passed")''',
            'expect': '`retriever checks passed`. A refund question finds the refund policy first; an unrelated question finds nothing.',
            'checks': [
                'Ask "is shipping free?" and confirm the shipping chunk is first. Then ask a question that shares no words with any chunk, and confirm you get nothing back.',
            ],
        },
        {
            'title': 'Step 2: A prompt that forces citations',
            'do': 'Add `build_prompt`. Each source gets a number. The rules tell the model to cite those numbers and to say when the answer is missing.',
            'code': '''def build_prompt(question, sources):
    lines = [f"[{i}] ({c['source']}) {c['text']}" for i, c in enumerate(sources, 1)]
    rules = ("Answer only from the numbered sources. Cite the source number in square brackets "
             "after each fact, like [1]. If the sources do not contain the answer, say: "
             "I could not find that in the sources.")
    return rules + "\\n\\nSources:\\n" + "\\n".join(lines) + "\\n\\nQuestion: " + question

sources = retrieve("how long do refunds take")
print(build_prompt("how long do refunds take", sources))''',
            'expect': 'The rules, then `[1] (policy.md) Refunds take 5 business days to reach the original card.`, then the question.',
            'checks': [
                'Read the prompt as the model would. Find the sentence that tells it what to do when the answer is missing.',
            ],
        },
        {
            'title': 'Step 3: Check the citations in code',
            'do': 'Add `check_citations`. It finds every [n] in the answer and checks it against the number of sources. It also requires either a citation or the "could not find" phrase.',
            'code': '''def check_citations(answer, n_sources):
    cited = {int(x) for x in re.findall(r"\\[(\\d+)\\]", answer)}
    problems = []
    if not cited and "could not find" not in answer.lower():
        problems.append("no citation and no 'could not find'")
    invented = sorted(c for c in cited if c < 1 or c > n_sources)
    if invented:
        problems.append(f"invented citation numbers: {invented}")
    return problems

# self-checks
assert check_citations("Refunds take 5 days [1].", 2) == []
assert check_citations("Refunds take 5 days [7].", 2) == ["invented citation numbers: [7]"]
assert check_citations("Maybe it is 5 days.", 2) == ["no citation and no 'could not find'"]
print("citation checks passed")''',
            'expect': '`citation checks passed`. The checker catches a bad number and an answer with no citation.',
            'checks': [
                'Write an answer that cites [1] and [2] when there is only one source. Confirm the checker reports it.',
                'Explain what the checker cannot catch: a claim that is cited correctly but is wrong.',
            ],
        },
        {
            'title': 'Step 4: The chain, with a fake model',
            'do': 'Add `answer_question`. It retrieves, builds the prompt, calls the model, checks the citations, and returns the answer with its sources. The model is a parameter, so you can test offline.',
            'code': '''def fake_model(prompt):
    if "refunds" in prompt.lower() and "[1]" in prompt:
        return "Refunds take 5 business days [1]."
    return "I could not find that in the sources."

def answer_question(question, model=fake_model):
    sources = retrieve(question)
    if not sources:
        return "I could not find that in the sources.", []
    answer = model(build_prompt(question, sources))
    problems = check_citations(answer, len(sources))
    if problems:
        raise ValueError("; ".join(problems))
    return answer, [s["source"] for s in sources]

print(answer_question("how long do refunds take"))
print(answer_question("what is the weather in Lisbon"))''',
            'expect': 'The refund answer, with the sources list `["policy.md"]`, then the "could not find" message with an empty list.',
            'checks': [
                'Change the fake model to return an answer with no citation, and run again. The chain should raise an error, not return the answer.',
            ],
        },
        {
            'title': 'Step 5: Break it: a wrong fact with a valid citation',
            'do': 'Make the fake model cite a real source but state the wrong number. The citation check passes, because the citation is valid. Note what this shows.',
            'code': '''try:
    answer, cites = answer_question(
        "how long do refunds take",
        model=lambda p: "Refunds take 10 days [1].",
    )
    print("passed the citation check:", answer, cites)
    print("the checks cannot see this: the source says 5 business days")
except ValueError as e:
    print("caught:", e)''',
            'expect': 'The wrong answer passes the check, and the last line says so. The checker is not a fact checker.',
            'checks': [
                'Write one sentence that says what would catch this: a test with known questions and expected answers. AI20 builds that.',
            ],
        },
        {
            'title': 'Step 6: Swap in a real model',
            'do': 'Replace the fake model with the SDK call from AI3. The prompt is the same. Install the SDK and set your key first, then run the same questions again.',
            'code': '''from anthropic import Anthropic

client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment

def claude_model(prompt):
    reply = client.messages.create(
        model="your-model-name",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    return reply.content[0].text

print(answer_question("how long do refunds take", model=claude_model))
print(answer_question("what is the weather in Lisbon", model=claude_model))''',
            'expect': 'Answers in the same format, with citations that match the sources. The off-topic question returns the "could not find" message without calling the model, because retrieval found nothing.',
            'checks': [
                'Count how many times the model was called for the off-topic question. It should be zero. Explain why that saves money.',
                'Ask a question whose answer needs two sources. Confirm the answer cites both.',
            ],
        },
    ],
    'done': [
        'Your chain retrieves, builds a numbered prompt, calls the model, and checks the citations.',
        'You can name the four RAG failure modes, and say which layer fixes each one.',
        'You know the limit of the citation check: it does not check facts.',
        'You have run the same questions with a fake model and with a real one.',
    ],
    'cheat': [
        ('The answer is "could not find" for a question the document answers', 'Retrieval missed it. Check the retrieved chunks first, then chunking (AI9) or retrieval (AI11)'),
        ('The answer cites a number that does not exist', 'The citation check should reject it. Check the prompt lists the sources it refers to'),
        ('The answer is fluent and cited, but wrong', 'The citation check cannot see that. Add evaluation with known answers (AI20)'),
        ('Every question calls the model, even off-topic ones', 'Add the empty-retrieval shortcut from step 4'),
        ('The model ignores the rules', 'Put the rules first and keep them short. Test the prompt on questions it should refuse'),
    ],
    'quiz': [
        ('Why check citations in code if the prompt already asks for them?', 'A prompt is a request. Code can verify that every cited number points at a real source, and reject the answer if it does not.'),
        ('An answer cites [1] correctly but states a wrong number. Which check catches it?', 'None of the checks in this lesson. Only tests against known answers catch wrong facts, which is what evaluation (AI20) is for.'),
        ('What should the chain do when retrieval finds nothing?', 'Say it could not find the answer, without calling the model. That is cheaper, and it avoids a made-up answer.'),
        ('Why number the sources in the prompt?', 'Numbers give the model something short to cite, and give your code something to check the citation against.'),
    ],
    'sources': 'Sources: the standard retrieve-then-generate pattern described in RAG guides, and the citation practice used in grounded question answering. The keyword retriever is a teaching stand-in for the embedding search in AI8.',
}
