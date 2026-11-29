from scripted import ScriptedModel, tool_call
from support_bot import build_bot, chat

def test_the_conversation_continues_within_a_thread():
    bot = build_bot(ScriptedModel(replies=["Hi Asha.", "You said your name is Asha."]))
    chat(bot, "I'm Asha", "u1", "t1")
    r = chat(bot, "What's my name?", "u1", "t1")
    assert any("I'm Asha" in str(m.content) for m in r["messages"]), "the second turn must see the first"

def test_a_new_thread_starts_empty():
    bot = build_bot(ScriptedModel(replies=["Hi.", "Hello."]))
    chat(bot, "I'm Asha", "u1", "t1")
    r = chat(bot, "hello", "u1", "t2")
    assert len(r["messages"]) == 2

def test_facts_survive_across_threads_for_the_same_user():
    m = ScriptedModel(replies=[tool_call("remember", key="plan", value="Gold"), "Saved.",
                               tool_call("recall", key="plan"), "You are on Gold."])
    bot = build_bot(m)
    chat(bot, "I'm on the Gold plan", "u1", "t1")
    r = chat(bot, "Which plan am I on?", "u1", "t2")
    assert [x.content for x in r["messages"] if x.type == "tool"] == ["Gold"]

def test_facts_do_not_leak_between_users():
    m = ScriptedModel(replies=[tool_call("remember", key="plan", value="Gold"), "Saved.",
                               tool_call("recall", key="plan"), "I don't know your plan."])
    bot = build_bot(m)
    chat(bot, "I'm on Gold", "u1", "t1")
    r = chat(bot, "Which plan am I on?", "u2", "t9")
    assert [x.content for x in r["messages"] if x.type == "tool"] == ["unknown"]
