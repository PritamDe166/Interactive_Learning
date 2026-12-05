# Rung 4: the agent chooses tools; delete pauses for approval.
from langgraph.types import Command
from scripted import ScriptedModel, tool_call
from kharcha.agent.build import build_agent
from kharcha.tools.expense_tools import add_expenses, store

add_expenses.invoke({"message_id": "msg-43", "expenses": [
    {"amount": "250", "spent_on": "2026-12-05", "category": "Food", "note": "lunch"}]})
last_id = store.rows("2026-12")[-1].entry_id

model = ScriptedModel(replies=[tool_call("delete_expense", entry_id=last_id), "Deleted your lunch entry of ₹250."])
agent = build_agent(model)
cfg = {"configurable": {"thread_id": "user-7:thread-1"}}

out = agent.invoke({"messages": [("user", "delete the last one")]}, cfg)
req = out["__interrupt__"][0].value
print("paused:", [a["name"] for a in req["action_requests"]], req["action_requests"][0]["args"])
print("rows before approval:", len(store.rows("2026-12")))

out = agent.invoke(Command(resume={"decisions": [{"type": "approve"}]}), cfg)
print("reply:", out["messages"][-1].content)
print("rows after approval:", len(store.rows("2026-12")))
