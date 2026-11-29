from scripted import ScriptedModel, tool_call
from router_graph import build_graph, run

def test_routes_and_accepts_a_good_first_draft():
    m = ScriptedModel(replies=[tool_call("Route", team="billing"), "We will refund the extra charge.",
                               tool_call("Review", approved=True)])
    out = run(build_graph(m), "I was charged twice")
    assert out["team"] == "billing" and out["rounds"] == 1

def test_rewrites_once_after_feedback():
    m = ScriptedModel(replies=[tool_call("Route", team="technical"), "Restart it.",
                               tool_call("Review", approved=False, feedback="Give the steps"),
                               "1. Log out. 2. Clear the cache. 3. Log in.", tool_call("Review", approved=True)])
    out = run(build_graph(m), "The app crashes")
    assert out["rounds"] == 2 and out["draft"].startswith("1.")
    assert "Give the steps" in str(m.seen[3]), "the rewrite must receive the feedback"

def test_round_limit_stops_a_picky_critic():
    m = ScriptedModel(replies=[tool_call("Route", team="general"), "v1", tool_call("Review", approved=False, feedback="no"),
                               "v2", tool_call("Review", approved=False, feedback="still no")])
    out = run(build_graph(m, max_rounds=2), "Hello?")
    assert out["rounds"] == 2 and m.i == 5
