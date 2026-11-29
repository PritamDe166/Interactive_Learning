import boto3

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "your-model-id"          # from the Bedrock console: Model catalog (or an inference profile id)

def get_order_status(order_id: str) -> str:
    return {"1042": "shipped, arriving Thursday"}.get(order_id, f"error: no order with id {order_id}")

TOOLS = {"toolSpec": {
    "name": "get_order_status",
    "description": "Look up the shipping status of a customer order by its order ID.",
    "inputSchema": {"json": {"type": "object",
                             "properties": {"order_id": {"type": "string"}},
                             "required": ["order_id"]}},
}}

def ask(question: str, max_steps: int = 5) -> str:
    messages = [{"role": "user", "content": [{"text": question}]}]
    for _ in range(max_steps):
        reply = bedrock.converse(modelId=MODEL_ID, messages=messages,
                                 toolConfig={"tools": [TOOLS]},
                                 inferenceConfig={"maxTokens": 400, "temperature": 0})
        message = reply["output"]["message"]
        messages.append(message)                                   # keep the model's turn
        if reply["stopReason"] != "tool_use":
            return "".join(block.get("text", "") for block in message["content"])
        results = []
        for block in message["content"]:                           # answer every tool request
            if "toolUse" in block:
                use = block["toolUse"]
                output = get_order_status(**use["input"])
                results.append({"toolResult": {"toolUseId": use["toolUseId"],
                                               "content": [{"text": output}]}})
        messages.append({"role": "user", "content": results})
    raise RuntimeError("stopped: max_steps reached")

if __name__ == "__main__":
    print(ask("Where is order 1042?"))
