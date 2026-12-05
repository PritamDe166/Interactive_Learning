# tools/expense_tools.py: thin tools over the service. The docstring is the prompt.
from decimal import Decimal
from langchain_core.tools import tool
from kharcha.domain.expense import CATEGORIES, ExpenseDraft, validate
from kharcha.services.sheets import FakeSheets

store = FakeSheets()


@tool
def add_expenses(message_id: str, expenses: list[ExpenseDraft]) -> dict:
    """Log one or more expenses the user just described. Use for 'lunch 250', 'uber 180 and coffee 90'."""
    added, skipped, warnings = [], 0, []
    for n, draft in enumerate(expenses):
        e, warn = validate(draft, message_id, n)
        if warn:
            warnings.append(warn)
        if store.append(e):
            added.append({"id": e.entry_id, "amount": str(e.amount), "category": e.category, "tab": e.month_tab})
        else:
            skipped += 1
    return {"added": added, "duplicates_skipped": skipped, "warnings": warnings}


@tool
def query_spend(month: str, category: str | None = None) -> dict:
    """Total spending for a month (YYYY-MM), optionally for one category. Use for 'what did I spend on food in Oct?'."""
    if category and category.title() not in CATEGORIES:
        return {"error": f"category '{category}' not found; valid: {', '.join(CATEGORIES)}"}
    rows = [r for r in store.rows(month) if not category or r.category == category.title()]
    return {"month": month, "category": category, "total": str(sum((r.amount for r in rows), Decimal(0))), "count": len(rows)}


@tool
def delete_expense(entry_id: str) -> dict:
    """Delete one logged expense by its id. Irreversible: always needs the user's approval."""
    return {"deleted": store.delete(entry_id)} if entry_id else {"error": "entry_id is required"}
