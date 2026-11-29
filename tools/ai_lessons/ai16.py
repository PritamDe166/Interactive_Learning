from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI16, Phase 4: Orchestration with LangGraph, a code guide',
    'summary': 'Make retrieval an agent loop: retrieve, grade the results, rewrite the query when they are poor, and retry within a limit. Answer only from documents that passed the grade.',
    'lede': [
        'Basic RAG retrieves once and hopes. Agentic RAG checks what came back and tries again when it is not good enough.',
        'The loop has three decisions: is the context relevant, should the query change, and have we tried enough times.',
        'You will build the loop as a LangGraph graph with a rule-based grader and rewriter, then offer retrieval to a model as a tool and let a model grade the results.',
    ],
    'flow_title': 'The corrective RAG loop',
    'flow': [
        ('Retrieve', 'Search with the current query (AI10, AI11).'),
        ('Grade', 'Is the context relevant to the question?'),
        ('Generate', 'If relevant, answer from those documents, with citations.'),
        ('Rewrite', 'If not, change the query and go back to retrieve.'),
        ('Give up', 'After a limit of attempts, say the answer is not in the documents.'),
    ],
    'concepts': [
        ('Why a loop, and what each decision needs', [
            ('cols', [
                ('Grade', [
                    'Judge the retrieved text, not the answer',
                    'A grader that is too lenient lets bad context through',
                ]),
                ('Rewrite', [
                    'Change the query: synonyms, the missing term, a clearer phrasing',
                    'A rewrite can make the query worse. Keeping the original as one of the tries is the fix (AI11)',
                ]),
                ('Limit', [
                    'Stop after a fixed number of attempts',
                    'Say that the answer is missing, instead of guessing',
                ]),
            ]),
            ('ul', [
                'The grader is the most important decision. A wrong yes sends bad context to the model with confidence.',
                'Use a cheap model or a rule for grading when you can. It runs on every loop.',
            ]),
        ]),
    ],
    'build_intro': 'Install the package first: `pip install langgraph`. Build `agentic_rag.py` in one file, one step at a time. Steps 1 to 4 run offline, with rules as the grader and rewriter; step 5 uses a model for both.',
    'steps': [
        {
            'title': 'Step 1: Retrieve, grade, and answer',
            'do': 'Create `agentic_rag.py`. The retriever scores documents by shared words. The grader marks the context relevant when at least two query words appear in it. If it passes, the answer cites the document.',
            'code': '''import re
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

DOCS = {
    "policy.md": "Refunds take 5 business days to reach the original card.",
    "shipping.md": "Shipping is free on orders over 50 dollars.",
    "account.md": "Reset your password from the login page.",
}
STOP = {"the", "a", "is", "to", "how", "do", "my", "what", "of", "on"}

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}

class RagState(TypedDict):
    question: str
    query: str
    context: str
    source: str
    attempts: int
    answer: str

def retrieve(state: RagState) -> dict:
    q = words(state["query"])
    best = max(DOCS, key=lambda name: len(q & words(DOCS[name])))
    score = len(q & words(DOCS[best]))
    return {"context": DOCS[best] if score else "", "source": best if score else "",
            "attempts": state["attempts"] + 1}

def grade(state: RagState) -> str:
    # a rule standing in for a model grader: at least two query words must match
    shared = words(state["query"]) & words(state["context"])
    return "relevant" if len(shared) >= 2 else "not_relevant"

def generate(state: RagState) -> dict:
    return {"answer": f"{state['context']} [{state['source']}]"}

def give_up(state: RagState) -> dict:
    return {"answer": "I could not find that in the documents."}

def route_after_retrieve(state: RagState) -> str:
    return grade(state)

g = StateGraph(RagState)
g.add_node("retrieve", retrieve)
g.add_node("generate", generate)
g.add_node("give_up", give_up)
g.add_edge(START, "retrieve")
g.add_conditional_edges("retrieve", route_after_retrieve,
                        {"relevant": "generate", "not_relevant": "give_up"})
g.add_edge("generate", END)
g.add_edge("give_up", END)
rag = g.compile()

print(rag.invoke({"question": "how long do refunds take", "query": "how long do refunds take",
                  "context": "", "source": "", "attempts": 0, "answer": ""})["answer"])''',
            'expect': 'The refund sentence, followed by `[policy.md]`. The grader passed on the first try, so there was no rewrite.',
            'checks': [
                'Ask "is shipping free?". Confirm the answer cites shipping.md. Then ask a question with one matching word, and see the grader reject it.',
            ],
        },
        {
            'title': 'Step 2: Rewrite and retry',
            'do': 'Add the loop. When the grader rejects the context, a rewriter changes the query and the graph goes back to retrieve. A synonym table stands in for a model rewriter.',
            'code': '''SYNONYMS = {"money back": "refunds take days", "send": "shipping", "password": "password reset"}  # expand with the words the documents use

def rewrite(state: RagState) -> dict:
    query = state["query"].lower()
    for phrase, replacement in SYNONYMS.items():
        if phrase in query:
            return {"query": query.replace(phrase, replacement)}
    return {"query": state["question"]}

MAX_ATTEMPTS = 3

def route_after_grade(state: RagState) -> str:
    if grade(state) == "relevant":
        return "generate"
    if state["attempts"] >= MAX_ATTEMPTS:
        return "give_up"
    return "rewrite"

g2 = StateGraph(RagState)
g2.add_node("retrieve", retrieve)
g2.add_node("rewrite", rewrite)
g2.add_node("generate", generate)
g2.add_node("give_up", give_up)
g2.add_edge(START, "retrieve")
g2.add_conditional_edges("retrieve", route_after_grade,
                         {"generate": "generate", "rewrite": "rewrite", "give_up": "give_up"})
g2.add_edge("rewrite", "retrieve")
g2.add_edge("generate", END)
g2.add_edge("give_up", END)
rag2 = g2.compile()

start = {"question": "what is the money back policy", "query": "what is the money back policy",
         "context": "", "source": "", "attempts": 0, "answer": ""}
final = rag2.invoke(start)
print(final["answer"], "| attempts:", final["attempts"], "| query:", final["query"])
assert final["attempts"] == 2 and "[policy.md]" in final["answer"]''',
            'expect': 'The refund answer with `[policy.md]`, after two attempts. The first query missed; the rewrite found it.',
            'checks': [
                'Predict the number of attempts for "where is my password reset" before you run it. The answer is 1, because account.md matches on password and reset.',
            ],
        },
        {
            'title': 'Step 3: Give up after the limit',
            'do': 'Ask a question the documents cannot answer. Without a limit, LangGraph stops the run with a `GraphRecursionError`. With the limit, the graph says it could not find the answer.',
            'code': '''nothing = rag2.invoke({"question": "what is the weather in Lisbon", "query": "what is the weather in Lisbon",
                       "context": "", "source": "", "attempts": 0, "answer": ""})
print(nothing["answer"], "| attempts:", nothing["attempts"])
assert nothing["attempts"] == MAX_ATTEMPTS
assert nothing["answer"] == "I could not find that in the documents."''',
            'expect': '`I could not find that in the documents. | attempts: 3`. The loop stopped at the limit, with an honest answer.',
            'checks': [
                'Set the attempt limit to 1, then run again. Explain what changed, and whether the answer is still acceptable.',
            ],
        },
        {
            'title': 'Step 4: Break it: a rewrite that makes things worse',
            'do': 'Add a rewrite rule that changes "refunds" into "returns". The documents say "refunds", so the rewritten query finds nothing. Watch the loop, and decide what should happen.',
            'code': '''BAD_SYNONYMS = {"refunds": "returns"}

def bad_rewrite(state: RagState) -> dict:
    query = state["query"].lower()
    for phrase, replacement in BAD_SYNONYMS.items():
        if phrase in query:
            return {"query": query.replace(phrase, replacement)}
    return {"query": state["question"]}

g3 = StateGraph(RagState)
g3.add_node("retrieve", retrieve)
g3.add_node("rewrite", bad_rewrite)
g3.add_node("generate", generate)
g3.add_node("give_up", give_up)
g3.add_edge(START, "retrieve")
g3.add_conditional_edges("retrieve", route_after_grade,
                         {"generate": "generate", "rewrite": "rewrite", "give_up": "give_up"})
g3.add_edge("rewrite", "retrieve")
g3.add_edge("generate", END)
g3.add_edge("give_up", END)
bad = g3.compile()

out = bad.invoke({"question": "how long do refunds take", "query": "how long do refunds take",
                  "context": "", "source": "", "attempts": 0, "answer": ""})
print(out["answer"], "| attempts:", out["attempts"])''',
            'expect': 'The question succeeds on the first try, so the bad rule never runs. Run the next check to see the damage.',
            'checks': [
                'Predict the attempts for the query `refunds` alone, then run it. The grader rejects it, the rewrite changes it to `returns`, and the loop gives up after 3 attempts. Write down what a rewrite should be checked against.',
            ],
        },
        {
            'title': 'Step 5: Retrieval as a tool, graded by a model',
            'do': 'Offer retrieval to the model **as a tool**, so it decides when to search, and let a model grade what comes back. Not relevant: rewrite the question and search again, up to a limit. This is the corrective loop from steps 1 to 3, with models instead of rules. Install `langchain` and a provider package (for example `langchain-anthropic`), set your key, and put a model name from your provider’s list in place of `your-model-name`. No key yet? Swap in the workshop’s `ScriptedModel`.',
            'code': snip('ai16/retrieval_tool.py'),
            'expect': '“When do I get my money back?” finds nothing at first (the documents say “refunds”). The grader says no, the rewrite asks for refunds, the second search hits `policy.md`, and the answer cites it. A question the documents cannot answer ends with “I could not find that in the documents.” after three searches.',
            'checks': [
                'Ask “hello”. The model answers without searching: retrieval as a tool means it can choose not to.',
                'Self-RAG goes one step further: grade the **answer** too (is it supported by the text?) and regenerate if not. Add that check after `answer`.',
            ],
        },
    ],
    'done': [
        'Your graph retrieves, grades, and answers only from relevant context.',
        'Your loop has a limit, and the limit produces an honest answer.',
        'You have seen a rewrite that makes the query worse, and can say how to guard against it.',
        'You can say which decision (grade, rewrite or limit) a model should make, and which can be a rule.',
    ],
    'cheat': [
        ('The loop never stops', 'Add the attempt counter and the limit check in the conditional edge (AI12)'),
        ('Bad context gets answered confidently', 'The grader is too lenient. Tighten it, and test it on known bad matches'),
        ('A good question is rejected every time', 'The grader is too strict, or the document uses other words. Check the retrieved text by eye'),
        ('A rewrite makes results worse', 'Keep the original query as one of the tries, and fuse the results (AI11)'),
        ('Latency doubles', 'Each loop is another search and another grade. Cap the attempts at two or three'),
    ],
    'quiz': [
        ('Why does the grader judge the retrieved text rather than the answer?', 'The answer does not exist yet at that point. The grader decides whether the context is good enough to answer from.'),
        ('What does the attempt limit protect against?', 'A question the documents cannot answer, which would otherwise run until LangGraph’s recursion limit stops it with an error. The limit ends the loop with an honest answer.'),
        ('Why keep the original query when rewriting?', 'A rewrite can make the query worse, as step 4 shows. The code as written replaces the query without trying the original again, so a bad rewrite can hide a good match. Keeping the original as one of the tries is the fix.'),
        ('Which parts of this loop could be a model call, and which should stay rules?', 'The grader and the rewriter can be models. The limit and the routing should stay in code, because they guarantee the loop ends.'),
    ],
    'sources': 'Sources: the corrective RAG and agentic RAG patterns in the LangGraph documentation. The grader and rewriter are rule-based stand-ins so the loop runs offline.',
}
