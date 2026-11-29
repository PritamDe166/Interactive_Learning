import re
from collections import Counter

def keyword_rank(query: str, docs: dict[str, str]) -> list[str]:
    """Rank by how many query terms each document contains; exact tokens like SKU-4471 count."""
    terms = set(re.findall(r"[a-z0-9-]+", query.lower()))
    scores = {name: sum(1 for t in terms if t in text.lower()) for name, text in docs.items()}
    return [n for n, s in sorted(scores.items(), key=lambda kv: -kv[1]) if s > 0]

def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: each list gives 1 / (k + rank), ranks start at 1."""
    total = Counter()
    for ranking in rankings:
        for rank, name in enumerate(ranking, 1):
            total[name] += 1 / (k + rank)
    return sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))

def hybrid_search(query: str, docs: dict[str, str], vector_ranking: list[str], top: int = 3, k: int = 60):
    return [name for name, _ in rrf([keyword_rank(query, docs), vector_ranking], k)[:top]]
