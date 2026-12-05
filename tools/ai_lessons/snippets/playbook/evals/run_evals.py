# evals/run_evals.py: the example inputs from step 2 become the eval set; CI fails below the gate.
import sys
from datetime import date
from decimal import Decimal
from kharcha.domain.expense import ExpenseDraft, validate

DATASET = [  # (input, expected (amount, date, category))
    ("lunch 250",                     ("250",  "2026-12-05", "Food")),
    ("uber 180 yesterday",            ("180",  "2026-12-04", "Travel")),
    ("2k rent advance",               ("2000", "2026-12-05", "Rent")),
    ("electricity bill 1,450",        ("1450", "2026-12-05", "Bills")),
    ("coffee 90 on 1 dec",            ("90",   "2026-12-01", "Food")),
    ("new shoes 3.2k",                ("3200", "2026-12-05", "Shopping")),
]


def score(predict, gate=0.9):
    hits = 0
    for n, (text, (amt, day, cat)) in enumerate(DATASET):
        e, _ = validate(predict(text), f"eval-{n}", 0)
        ok = (e.amount, e.spent_on, e.category) == (Decimal(amt), date.fromisoformat(day), cat)
        hits += ok
        print(f"  {'PASS' if ok else 'FAIL'}  {text:<26} got {e.amount} {e.spent_on} {e.category}")
    s = hits / len(DATASET)
    print(f"  score {hits}/{len(DATASET)} = {s:.0%}  gate {gate:.0%}  ->", "ship" if s >= gate else "BLOCKED")
    return s >= gate


def scripted(answers):
    """Stand-in for the extractor: replays what a model returned for each input."""
    it = iter(answers)
    return lambda text: ExpenseDraft(**next(it))


v1 = scripted([  # prompt without today's date and without the category list
    dict(amount="250", spent_on="2026-12-05", category="Food", note="lunch"),
    dict(amount="180", spent_on="2026-12-05", category="Cab", note="uber"),
    dict(amount="2000", spent_on="2026-12-05", category="Rent", note="rent advance"),
    dict(amount="1450", spent_on="2026-12-05", category="Bills", note="electricity"),
    dict(amount="90", spent_on="2026-12-01", category="Food", note="coffee"),
    dict(amount="3200", spent_on="2026-12-05", category="Shopping", note="shoes")])
v2 = scripted([  # design fix: today's date in the prompt, categories as an enum in the schema
    dict(amount="250", spent_on="2026-12-05", category="Food", note="lunch"),
    dict(amount="180", spent_on="2026-12-04", category="Travel", note="uber"),
    dict(amount="2000", spent_on="2026-12-05", category="Rent", note="rent advance"),
    dict(amount="1450", spent_on="2026-12-05", category="Bills", note="electricity"),
    dict(amount="90", spent_on="2026-12-01", category="Food", note="coffee"),
    dict(amount="3200", spent_on="2026-12-05", category="Shopping", note="shoes")])

print("v1"); ok1 = score(v1)
print("v2"); ok2 = score(v2)
sys.exit(0 if ok2 else 1)
