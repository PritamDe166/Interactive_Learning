from bedrock_agentcore.memory import MemoryClient

memory = MemoryClient(region_name="us-east-1")

# once, at setup: a memory that keeps raw turns and also extracts long-term facts per user
store = memory.create_memory_and_wait(
    name="SupportMemory",
    strategies=[{"semanticMemoryStrategy": {"name": "facts", "namespaceTemplates": ["/users/{actorId}/facts"]}}],
)
MEMORY_ID = store["id"]

# every turn: save what was said (short-term, by session)
memory.create_event(memory_id=MEMORY_ID, actor_id="u-17", session_id="chat-1",
                    messages=[("I'm on the Gold plan and I prefer email.", "USER"),
                              ("Noted. How can I help?", "ASSISTANT")])

# later, in any session: fetch the facts AgentCore extracted, and put them in the prompt (AI7)
for record in memory.retrieve_memories(memory_id=MEMORY_ID, namespace="/users/u-17/facts",
                                       query="contact preference"):
    print(record["content"]["text"])
