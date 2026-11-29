import re
from collections import Counter
from pydantic import BaseModel
from rank_bm25 import BM25Okapi
from langchain.chat_models import init_chat_model

DOCS = {"sku.md": "SKU-4471 has a special refund exception for damaged screens.",
        "refunds.md": "Refunds take 5 working days to reach the original card.",
        "returns.md": "You can return most items within 30 days of delivery.",
        "shipping.md": "Shipping is free on orders over Rs 500."}
names = list(DOCS)
tokenize = lambda t: re.findall(r"[a-z0-9-]+", t.lower())
bm25 = BM25Okapi([tokenize(DOCS[n]) for n in names])           # the standard keyword ranker

def keyword_search(query: str, k: int = 3) -> list[str]:
    scores = bm25.get_scores(tokenize(query))
    return [names[i] for i in sorted(range(len(names)), key=lambda i: -scores[i])[:k] if scores[i] > 0]

def rrf(rankings, k=60):
    total = Counter()
    for ranking in rankings:
        for rank, name in enumerate(ranking, 1):
            total[name] += 1 / (k + rank)
    return [n for n, _ in total.most_common()]

model = init_chat_model("anthropic:your-model-name", temperature=0)

class Queries(BaseModel):
    queries: list[str]

def multi_query(question: str) -> list[str]:
    """Ask for rewrites, plus a hypothetical answer (HyDE): search with all of them, fuse the results."""
    alts = model.with_structured_output(Queries).invoke(
        f"Write 3 different search queries for: {question}").queries
    hyde = model.invoke(f"Write one sentence a policy document might contain that answers: {question}").content
    return rrf([keyword_search(q) for q in [question, *alts, hyde]])

class Ranked(BaseModel):
    best_first: list[str]

def rerank(question: str, candidates: list[str], top: int = 2) -> list[str]:
    """Re-rank: let a model read question and candidates together, which retrieval scores cannot."""
    listing = "\n".join(f"{n}: {DOCS[n]}" for n in candidates)
    order = model.with_structured_output(Ranked).invoke(
        f"Order these documents by how well they answer '{question}'. Return names only.\n{listing}").best_first
    return [n for n in order if n in candidates][:top]

print("bm25:", keyword_search("When do I get my money back?"))
found = multi_query("When do I get my money back?")
print("multi-query + HyDE:", found)
print("re-ranked:", rerank("When do I get my money back?", found))
