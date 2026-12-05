# Tools without an LLM: unit-test them first.
from kharcha.tools.expense_tools import add_expenses, query_spend

msg = {"message_id": "msg-42", "expenses": [
    {"amount": "250", "spent_on": "2026-12-05", "category": "Food", "note": "lunch"},
    {"amount": "2000", "spent_on": "2026-12-05", "category": "Rent", "note": "rent advance"}]}
print(add_expenses.invoke(msg))
print(add_expenses.invoke(msg))                     # retry: nothing new is written
print(query_spend.invoke({"month": "2026-12", "category": "Food"}))
print(query_spend.invoke({"month": "2026-12", "category": "Groceries"}))   # error as data
