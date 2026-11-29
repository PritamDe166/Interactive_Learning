import math, re
from collections import Counter

def embed(text: str) -> Counter:
    """Stand-in embedding so this runs offline; use your embedding model (AI8) in practice."""
    return Counter(re.findall(r"[a-z]+", text.lower()))

def cosine(a, b) -> float:
    dot = sum(a[w] * b[w] for w in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)

class SemanticCache:
    """Return a stored answer when a new question means the same as an old one."""
    def __init__(self, threshold: float = 0.75):
        self.threshold, self.entries = threshold, []          # [(vector, question, answer)]

    def get(self, question: str):
        q = embed(question)
        best = max(self.entries, key=lambda e: cosine(q, e[0]), default=None)
        if best and cosine(q, best[0]) >= self.threshold:
            return best[2], best[1]
        return None

    def put(self, question: str, answer: str):
        self.entries.append((embed(question), question, answer))

cache = SemanticCache()
cache.put("How long do refunds take?", "Refunds take 5 working days.")
for q in ["how long do refunds take", "How long does a refund take?", "How long does shipping take?"]:
    hit = cache.get(q)
    print(f"{q!r}: {'HIT ' + repr(hit[1]) if hit else 'miss, call the model'}")
