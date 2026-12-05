# services/sheets.py: the system of record, behind an interface.
from typing import Protocol
from kharcha.domain.expense import Expense


class ExpenseStore(Protocol):
    def append(self, e: Expense) -> bool: ...
    def rows(self, month_tab: str) -> list[Expense]: ...
    def delete(self, entry_id: str) -> bool: ...


class FakeSheets:
    """In-memory stand-in for Google Sheets, used by unit tests and the CLI demo."""
    def __init__(self):
        self.tabs: dict[str, dict[str, Expense]] = {}

    def append(self, e: Expense) -> bool:
        tab = self.tabs.setdefault(e.month_tab, {})   # "get or create the month tab" is plumbing, not a tool
        if e.entry_id in tab:
            return False                               # idempotent: a retry cannot double-post
        tab[e.entry_id] = e
        return True

    def rows(self, month_tab: str) -> list[Expense]:
        return list(self.tabs.get(month_tab, {}).values())

    def delete(self, entry_id: str) -> bool:
        for tab in self.tabs.values():
            if tab.pop(entry_id, None):
                return True
        return False
