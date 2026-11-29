import re

STOP = {"the", "a", "an", "is", "to", "how", "do", "i", "my", "what", "of", "on", "for", "in", "and", "when", "can"}

def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}

def retrieve(question: str, docs: dict[str, str], k: int = 3) -> list[tuple[str, str]]:
    q = words(question)
    scored = sorted(((len(q & words(text)), name, text) for name, text in docs.items()), reverse=True)
    return [(name, text) for score, name, text in scored[:k] if score > 0]

REFUSAL = "I can't find that in the documents."

def answer(question: str, docs: dict[str, str], model) -> dict:
    hits = retrieve(question, docs)
    if not hits:
        return {"answer": REFUSAL, "sources": []}               # no model call when nothing matches
    numbered = "\n".join(f"[{i}] ({name}) {text}" for i, (name, text) in enumerate(hits, 1))
    reply = model.invoke([
        ("system", "Answer only from the numbered sources. Cite each claim like [1]. "
                   "If the sources do not answer it, say you can't find it."),
        ("user", f"Sources:\n{numbered}\n\nQuestion: {question}"),
    ]).content
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", reply)}
    if not cited or not cited <= set(range(1, len(hits) + 1)):
        return {"answer": REFUSAL, "sources": []}               # missing or invented citation
    return {"answer": reply, "sources": [hits[n - 1][0] for n in sorted(cited)]}
