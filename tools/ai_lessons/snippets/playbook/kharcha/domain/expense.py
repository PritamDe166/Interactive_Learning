# domain/expense.py: schemas and pure rules. No LLM, no I/O.
import hashlib
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, Field

CATEGORIES = ["Food", "Travel", "Rent", "Bills", "Shopping", "Other"]   # really: config/rules/categories.yaml


class ExpenseDraft(BaseModel):
    """What the LLM proposes for one expense (fuzzy work)."""
    amount: Decimal = Field(gt=0, description="Amount in INR, e.g. 2k -> 2000")
    spent_on: date = Field(description="Resolve 'yesterday' using today's date from the prompt")
    category: str = Field(description=f"One of: {', '.join(CATEGORIES)}")
    note: str


class ExpenseDrafts(BaseModel):
    expenses: list[ExpenseDraft]


class Expense(BaseModel):
    """What code accepts after validation (exact work)."""
    entry_id: str
    amount: Decimal
    spent_on: date
    category: str
    note: str

    @property
    def month_tab(self) -> str:
        return self.spent_on.strftime("%Y-%m")


def validate(draft: ExpenseDraft, message_id: str, n: int) -> tuple[Expense, str | None]:
    """The LLM proposes, code validates: unknown categories fall back to Other."""
    warning = None
    category = draft.category.strip().title()
    if category not in CATEGORIES:
        warning = f"category '{draft.category}' not allowed; used Other"
        category = "Other"
    entry_id = hashlib.sha256(f"{message_id}:{n}".encode()).hexdigest()[:10]   # same message, same IDs
    return Expense(entry_id=entry_id, amount=draft.amount, spent_on=draft.spent_on,
                   category=category, note=draft.note), warning
