import anyio, pytest
from mcp import Client
import clinic_server as cs

def setup_function():
    cs.BOOKED.clear()

def call(name, args):
    async def go():
        async with Client(cs.mcp) as client:          # in memory: no process, no network
            r = await client.call_tool(name, args)
            return [c.text for c in r.content]
    return anyio.run(go)

def test_tools_are_listed_with_descriptions():
    async def go():
        async with Client(cs.mcp) as client:
            return {t.name: t.description for t in (await client.list_tools()).tools}
    tools = anyio.run(go)
    assert set(tools) == {"list_free_slots", "book_slot"} and all(tools.values())

def test_lists_free_slots_for_a_day():
    assert call("list_free_slots", {"day": "2026-12-01"}) == ["S1 09:00", "S2 09:30"]

def test_booking_removes_the_slot_and_cannot_double_book():
    assert call("book_slot", {"slot_id": "S1", "patient_id": "P-1001"}) == ["booked S1 for P-1001"]
    assert call("list_free_slots", {"day": "2026-12-01"}) == ["S2 09:30"]
    assert "already booked" in call("book_slot", {"slot_id": "S1", "patient_id": "P-1002"})[0]

def test_bad_input_is_refused_in_the_server():
    assert call("book_slot", {"slot_id": "S2", "patient_id": "1001"})[0].startswith("error")
    assert call("list_free_slots", {"day": "next monday"})[0].startswith("error")

def test_hours_resource():
    async def go():
        async with Client(cs.mcp) as client:
            return (await client.read_resource("clinic://hours")).contents[0].text
    assert "Closed on Sundays" in anyio.run(go)
