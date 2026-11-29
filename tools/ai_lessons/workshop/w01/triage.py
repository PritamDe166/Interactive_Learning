from typing import Literal
from pydantic import BaseModel, Field, ValidationError

class Ticket(BaseModel):
    category: Literal["billing", "technical", "account", "other"]
    urgency: int = Field(ge=1, le=5)
    summary: str = Field(max_length=120)

PROMPT = """Classify this support ticket. Reply with JSON only, like
{{"category": "billing|technical|account|other", "urgency": 1-5, "summary": "one line"}}

Ticket: {ticket}"""

def triage(ticket: str, model, max_attempts: int = 2) -> Ticket:
    messages = [("system", "You triage support tickets. Output JSON only."),
                ("user", PROMPT.format(ticket=ticket))]
    for attempt in range(max_attempts):
        reply = model.invoke(messages).content
        text = reply.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return Ticket.model_validate_json(text)
        except ValidationError as e:
            messages += [("ai", reply), ("user", f"That was not valid: {e.errors()[0]['msg']} "
                                                 f"at {e.errors()[0]['loc']}. Reply with corrected JSON only.")]
    raise ValueError(f"no valid ticket after {max_attempts} attempts")
