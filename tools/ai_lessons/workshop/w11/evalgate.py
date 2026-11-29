import re
from dataclasses import dataclass

@dataclass
class Report:
    hit_rate: float
    correct_rate: float
    cited_rate: float
    failures: list

def evaluate(system, dataset: list[dict]) -> Report:
    """system(question) -> {"answer": str, "sources": [names]}; each case: question, source, must_contain."""
    hits = correct = cited = 0
    failures = []
    for case in dataset:
        out = system(case["question"])
        hit = case["source"] in out["sources"]
        ok = case["must_contain"].lower() in out["answer"].lower()
        cite = bool(re.search(r"\[\d+\]", out["answer"])) and bool(out["sources"])
        hits, correct, cited = hits + hit, correct + ok, cited + cite
        if not (hit and ok and cite):
            failures.append({"question": case["question"], "hit": hit, "correct": ok, "cited": cite})
    n = len(dataset)
    return Report(hits / n, correct / n, cited / n, failures)

def gate(report: Report, minimum: dict) -> tuple[bool, list[str]]:
    reasons = [f"{name} {getattr(report, name):.0%} < {need:.0%}"
               for name, need in minimum.items() if getattr(report, name) < need]
    return (not reasons, reasons)
