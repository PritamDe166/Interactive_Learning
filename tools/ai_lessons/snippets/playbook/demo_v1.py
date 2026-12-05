# Rung 2: one structured-output call; code does everything exact.
from scripted import ScriptedModel, tool_call
from kharcha.domain.expense import ExpenseDrafts, validate
from kharcha.services.sheets import FakeSheets

model = ScriptedModel(replies=[tool_call("ExpenseDrafts", expenses=[
    {"amount": "180", "spent_on": "2026-12-04", "category": "Cab", "note": "uber"},
    {"amount": "90", "spent_on": "2026-12-04", "category": "food", "note": "coffee"}])])

extract = model.with_structured_output(ExpenseDrafts)
drafts = extract.invoke("Today is 2026-12-05. Message: uber 180 and coffee 90 yesterday")
print(type(drafts).__name__, len(drafts.expenses), "drafts")

sheet = FakeSheets()
for attempt in (1, 2):                                  # the second run is a retry of the same message
    for n, d in enumerate(drafts.expenses):
        e, warn = validate(d, message_id="msg-41", n=n)
        ok = sheet.append(e)
        print(f"attempt {attempt}: {e.category:<5} {e.amount:>4} -> tab {e.month_tab} id {e.entry_id}",
              "added" if ok else "duplicate, skipped", f"({warn})" if warn else "")
print("rows in 2026-12:", len(sheet.rows("2026-12")))
