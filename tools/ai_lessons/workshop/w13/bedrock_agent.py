SAFE = "Sorry, I can't help with that. A colleague will contact you."

TOOL_SPEC = {"toolSpec": {
    "name": "get_order_status",
    "description": "Look up the shipping status of a customer order by its order ID.",
    "inputSchema": {"json": {"type": "object", "properties": {"order_id": {"type": "string"}},
                             "required": ["order_id"]}}}}

def get_order_status(order_id: str) -> str:
    return {"1042": "shipped"}.get(order_id, f"error: no order with id {order_id}")

def ask(client, question: str, model_id: str, guardrail: dict, max_steps: int = 4) -> str:
    """client: a boto3 bedrock-runtime client. guardrail: {"guardrailIdentifier": ..., "guardrailVersion": ...}."""
    messages = [{"role": "user", "content": [{"text": question}]}]
    for _ in range(max_steps):
        reply = client.converse(modelId=model_id, messages=messages, toolConfig={"tools": [TOOL_SPEC]},
                                guardrailConfig=guardrail)
        if reply["stopReason"] == "guardrail_intervened":
            return SAFE
        message = reply["output"]["message"]
        messages.append(message)
        if reply["stopReason"] != "tool_use":
            return "".join(b.get("text", "") for b in message["content"])
        messages.append({"role": "user", "content": [
            {"toolResult": {"toolUseId": b["toolUse"]["toolUseId"],
                            "content": [{"text": get_order_status(**b["toolUse"]["input"])}]}}
            for b in message["content"] if "toolUse" in b]})
    raise RuntimeError("stopped: max_steps reached")
