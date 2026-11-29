import math, re
from collections import Counter

def embed(text: str) -> Counter:
    """Stand-in embedding (word counts) so this runs offline. Use your embedding model from AI8 instead."""
    return Counter(re.findall(r"[a-z]+", text.lower()))

def cosine(a: Counter, b: Counter) -> float:
    dot = sum(a[w] * b[w] for w in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)

def semantic_chunks(text: str, threshold: float = 0.1) -> list[str]:
    """Start a new chunk wherever a sentence is unlike the one before it."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks, current = [], [sentences[0]]
    for prev, sent in zip(sentences, sentences[1:]):
        if cosine(embed(prev), embed(sent)) < threshold:      # the topic changed
            chunks.append(" ".join(current))
            current = []
        current.append(sent)
    chunks.append(" ".join(current))
    return chunks

DOC = ("Refunds go back to the original card. Refunds take 5 working days to arrive. "
       "Shipping is free on orders over Rs 500. Shipping to Kerala takes 4 days. "
       "Reset your password from the login page.")
for i, chunk in enumerate(semantic_chunks(DOC), 1):
    print(i, chunk)
