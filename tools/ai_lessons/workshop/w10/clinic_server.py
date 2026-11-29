from datetime import date
from mcp.server import MCPServer

mcp = MCPServer("clinic")
SLOTS = {"S1": ("2026-12-01", "09:00"), "S2": ("2026-12-01", "09:30"), "S3": ("2026-12-02", "10:00")}
BOOKED: dict[str, str] = {}

@mcp.tool()
def list_free_slots(day: str) -> list[str]:
    """List free appointment slots on a day, given as YYYY-MM-DD."""
    try:
        date.fromisoformat(day)
    except ValueError:
        return ["error: day must be YYYY-MM-DD"]
    return [f"{sid} {t}" for sid, (d, t) in SLOTS.items() if d == day and sid not in BOOKED]

@mcp.tool()
def book_slot(slot_id: str, patient_id: str) -> str:
    """Book one free slot for a patient. Patient IDs look like P-1234."""
    if slot_id not in SLOTS:
        return f"error: no slot {slot_id}"
    if not (patient_id.startswith("P-") and patient_id[2:].isdigit()):
        return "error: patient IDs look like P-1234"
    if slot_id in BOOKED:
        return f"error: {slot_id} is already booked"
    BOOKED[slot_id] = patient_id
    return f"booked {slot_id} for {patient_id}"

@mcp.resource("clinic://hours")
def opening_hours() -> str:
    """Clinic opening hours."""
    return "Mon to Sat, 09:00 to 17:00. Closed on Sundays."

if __name__ == "__main__":
    mcp.run()
