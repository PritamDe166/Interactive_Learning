import boto3, pytest
from botocore.stub import Stubber, ANY
from bedrock_agent import ask, SAFE

GUARD = {"guardrailIdentifier": "gr-1", "guardrailVersion": "1"}
USAGE = {"usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2}, "metrics": {"latencyMs": 1}}

def msg(*content): return {"output": {"message": {"role": "assistant", "content": list(content)}}}

@pytest.fixture
def bedrock(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "x"); monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "x")
    client = boto3.client("bedrock-runtime", region_name="us-east-1")
    with Stubber(client) as st:
        yield client, st
        st.assert_no_pending_responses()

def expect(st, body, stop):
    st.add_response("converse", {**body, "stopReason": stop, **USAGE},
                    {"modelId": "m", "messages": ANY, "toolConfig": ANY, "guardrailConfig": GUARD})

def test_answers_every_tool_request_in_one_message(bedrock):
    client, st = bedrock
    expect(st, msg({"toolUse": {"toolUseId": "a", "name": "get_order_status", "input": {"order_id": "1042"}}},
                   {"toolUse": {"toolUseId": "b", "name": "get_order_status", "input": {"order_id": "9"}}}), "tool_use")
    expect(st, msg({"text": "1042 shipped; 9 not found."}), "end_turn")
    assert ask(client, "Where are 1042 and 9?", "m", GUARD) == "1042 shipped; 9 not found."

def test_guardrail_returns_the_safe_message(bedrock):
    client, st = bedrock
    expect(st, msg({"text": "blocked"}), "guardrail_intervened")
    assert ask(client, "my card is 4111...", "m", GUARD) == SAFE

def test_stops_after_max_steps(bedrock):
    client, st = bedrock
    for i in range(2):
        expect(st, msg({"toolUse": {"toolUseId": f"t{i}", "name": "get_order_status", "input": {"order_id": "1042"}}}), "tool_use")
    with pytest.raises(RuntimeError):
        ask(client, "loop", "m", GUARD, max_steps=2)
