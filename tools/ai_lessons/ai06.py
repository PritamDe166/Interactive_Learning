from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI6, Phase 2: Agents with LangChain, a code guide',
    'summary': 'Give an agent memory: keep the conversation in a database, trim and summarise it to fit the window, and store durable facts that survive every trim.',
    'lede': [
        'A model remembers nothing between calls. Every turn, your code sends the history again. "Memory" is the code that decides what to send.',
        'Short-term memory is the conversation. Long-term memory is facts you store on purpose, outside the conversation.',
        'You will build both in one small file, then break it by trimming too hard and see what the agent forgets.',
    ],
    'flow_title': 'Where memory lives',
    'flow': [
        ('Conversation store', 'Every message, saved in a database, per session.'),
        ('Trim or summarise', 'Old messages shrink so the newest ones fit the budget.'),
        ('Facts store', 'Durable facts, stored by key, always included.'),
        ('Context', 'Facts plus trimmed history: what the model actually reads.'),
        ('Reply saved', 'The answer goes back into the conversation store.'),
    ],
    'concepts': [
        ('Two kinds of memory, and how to keep them small', [
            ('cols', [
                ('Short-term', [
                    'The message history for one session',
                    'Lives in the window, so it must be trimmed or summarised',
                    'Lost when the session is deleted, unless you save it',
                ]),
                ('Long-term', [
                    'Facts you choose to keep: a name, a preference, an account type',
                    'Stored by key in a database, read every turn',
                    'Must be deliberate. Storing everything stores mistakes too',
                ]),
            ]),
            ('ul', [
                '**Trim**: drop the oldest messages until the rest fit. Cheap, but the dropped messages are gone.',
                '**Summarise**: ask the model to condense old messages into one message. Keeps the gist, costs one extra model call.',
                'Keep the system message in every case, and the newest messages whenever they fit. Those carry the rules and the current task.',
            ]),
        ]),
        ('What a trim can break, and what to store', [
            ('p', 'If the user said "my name is Asha" early on, and that message is trimmed, the agent no longer knows her name.'),
            ('ul', [
                'A fact stored on purpose survives the trim, because facts are sent every turn.',
                'Keep facts short, so you can check them by reading them.',
                'Never store secrets: passwords, API keys or tokens. Refuse them in code, not just in the prompt.',
            ]),
        ]),
    ],
    'build_intro': 'Build one file, `memory_app.py`, one step at a time. Each step adds a function and a self-check. Everything runs offline; the summary step has a fake summariser first and a real one to swap in.',
    'steps': [
        {
            'title': 'Step 1: Save the conversation in a database',
            'do': 'Create `memory_app.py`. A SQLite file keeps every message per session. The check opens a second connection, to prove the data survives a restart.',
            'code': '''import math
import sqlite3

def connect(path="chat.db"):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL)""")
    return db

def save_message(db, session_id, role, content):
    db.execute("INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
               (session_id, role, content))
    db.commit()

def load_messages(db, session_id):
    rows = db.execute(
        "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id", (session_id,)
    ).fetchall()
    return [{"role": r, "content": c} for r, c in rows]

if __name__ == "__main__":
    db = connect()
    save_message(db, "s1", "user", "My name is Asha.")
    save_message(db, "s1", "assistant", "Nice to meet you, Asha.")
    print(load_messages(connect(), "s1"))  # a new connection: the data survived''',
            'expect': 'Two messages, in order, printed from a second connection. Delete `chat.db` before you run it again, or the messages repeat.',
            'checks': [
                'Run it twice without deleting `chat.db`. Count the messages, and explain why there are four.',
            ],
        },
        {
            'title': 'Step 2: Trim to a token budget',
            'do': 'Add `trim_messages`. It keeps the system message, then the newest messages that fit. Tokens are estimated with the rule from AI1: about four characters per token.',
            'code': '''def estimate_tokens(text):
    return math.ceil(len(text) / 4)

def trim_messages(messages, max_tokens):
    """Keep the system message, then the newest messages that fit in max_tokens."""
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]
    budget = max_tokens - sum(estimate_tokens(m["content"]) for m in system)
    kept = []
    for m in reversed(rest):
        cost = estimate_tokens(m["content"])
        if cost > budget:
            break
        kept.append(m)
        budget -= cost
    return system + list(reversed(kept))

# self-checks
history = [{"role": "system", "content": "Be brief."}] + [{"role": "user", "content": "x" * 400} for _ in range(10)]
trimmed = trim_messages(history, max_tokens=300)
assert trimmed[0]["role"] == "system"
assert len(trimmed) < len(history)
assert sum(estimate_tokens(m["content"]) for m in trimmed) <= 300
print("trim checks passed:", len(history), "->", len(trimmed))''',
            'expect': '`trim checks passed: 11 -> 3`. The system message plus the two newest user messages.',
            'checks': [
                'Change the budget to 50. Explain what the result contains now, and whether the agent could still answer a follow-up question.',
            ],
        },
        {
            'title': 'Step 3: Summarise the old messages',
            'do': 'Add `summarise_old`. It replaces everything except the newest messages with one summary message. The first version uses a fake summariser so it runs offline. The second version calls a model: it needs an API key, and a model name from your provider’s list.',
            'code': '''def summarise_old(messages, keep_last=4, summariser=None):
    """Replace all but the newest keep_last messages with one summary message."""
    if len(messages) <= keep_last + 1:
        return messages
    old, recent = messages[:-keep_last], messages[-keep_last:]
    text = summariser(old) if summariser else "; ".join(m["content"][:40] for m in old)
    return [{"role": "user", "content": f"Summary of the earlier conversation: {text}"}] + recent

# offline check with the fake summariser
convo = [{"role": "user", "content": f"message number {i}"} for i in range(10)]
short = summarise_old(convo, keep_last=4)
assert len(short) == 5 and short[0]["content"].startswith("Summary")
print("summary check passed:", len(convo), "->", len(short))

# with a real model, pass a summariser that asks for a short summary (needs an API key):
from anthropic import Anthropic

client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment

def model_summary(old):
    prompt = "Summarise this conversation in three bullet points. Keep names and numbers.\\n" + \
             "\\n".join(f"{m['role']}: {m['content']}" for m in old)
    reply = client.messages.create(model="your-model-name", max_tokens=300,
                                   messages=[{"role": "user", "content": prompt}])
    return reply.content[0].text''',
            'expect': '`summary check passed: 10 -> 5`. The five messages are one summary and the four newest.',
            'checks': [
                'Replace the fake summary with the real call from AI3. Compare what each version keeps: the fake one keeps 40 characters of each message, the real one keeps meaning.',
                'Explain why the summary message is marked as a user message here, and what would change if your provider wanted a system message.',
            ],
        },
        {
            'title': 'Step 4: Store facts that must survive the trim',
            'do': 'Add a facts table. Facts are stored by key, and the save function refuses anything that looks like a secret. The refusal is in code, so it holds even if a prompt asks for the secret.',
            'code': '''SECRET_WORDS = ("password", "api_key", "token", "secret")

def save_fact(db, key, value):
    text = f"{key} {value}".lower()
    if any(word in text for word in SECRET_WORDS):
        raise ValueError("refusing to store a secret")
    db.execute("CREATE TABLE IF NOT EXISTS facts (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("INSERT OR REPLACE INTO facts (key, value) VALUES (?, ?)", (key, value))
    db.commit()

def get_facts(db):
    db.execute("CREATE TABLE IF NOT EXISTS facts (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    return dict(db.execute("SELECT key, value FROM facts").fetchall())

# self-checks on an in-memory database
mem = sqlite3.connect(":memory:")
save_fact(mem, "name", "Asha")
save_fact(mem, "name", "Asha K.")          # INSERT OR REPLACE: the newer value wins
assert get_facts(mem) == {"name": "Asha K."}
try:
    save_fact(mem, "api_key", "sk-123")
    raise SystemExit("FAIL: the secret was stored")
except ValueError:
    pass
try:
    save_fact(mem, "login", "password: hunter2")   # the secret is in the value, not the key
    raise SystemExit("FAIL: a secret in the value was stored")
except ValueError:
    print("fact checks passed")''',
            'expect': '`fact checks passed`. The name is updated, and the secret is refused.',
            'checks': [
                'Save a fact whose key repeats a secret word in capitals (type the word in upper case). The check should still refuse it, because the comparison ignores case. Explain why.',
                'Name one secret the list does not cover. Decide whether to add it, and say why a list is never complete.',
            ],
        },
        {
            'title': 'Step 5: One turn of chat with memory',
            'do': 'Add `chat_turn`. It saves the user message, loads the history, puts the facts in a system message, trims everything to the budget, calls the model, and saves the reply. The reply function is passed in, so you can test with a fake one.',
            'code': '''def chat_turn(db, session_id, user_text, reply_fn, budget=2000):
    save_message(db, session_id, "user", user_text)
    facts = get_facts(db)
    system = {"role": "system",
              "content": "Known facts: " + "; ".join(f"{k} = {v}" for k, v in facts.items())}
    history = load_messages(db, session_id)
    messages = trim_messages([system] + history, budget)
    answer = reply_fn(messages)
    save_message(db, session_id, "assistant", answer)
    return answer

# offline check with a fake reply function
mem2 = sqlite3.connect(":memory:")
mem2.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT, content TEXT)")
save_fact(mem2, "name", "Asha")
print(chat_turn(mem2, "s1", "What is my name?", lambda msgs: f"(read {len(msgs)} messages)"))''',
            'expect': 'A line such as `(read 2 messages)`: the system message with the facts, and the user message.',
            'checks': [
                'Replace the fake reply function with a real call from AI3. Ask "what is my name?" in a new session. The answer should use the stored fact.',
            ],
        },
        {
            'title': 'Step 6: Break it: trim too hard',
            'do': 'Set the budget very low and ask the agent for a name it was told only in the conversation. Then store the same detail as a fact, and check that it now survives.',
            'code': '''mem3 = sqlite3.connect(":memory:")
mem3.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT, content TEXT)")

chat_turn(mem3, "s2", "My name is Asha and I need help with order 1042.", lambda m: "noted")
for i in range(20):
    chat_turn(mem3, "s2", "a long question about shipping " + "x" * 200, lambda m: "ok")

seen = chat_turn(mem3, "s2", "What is my name?", lambda m: " ".join(x["content"] for x in m), budget=300)
print("name still visible:", "Asha" in seen)

save_fact(mem3, "name", "Asha")
seen = chat_turn(mem3, "s2", "What is my name?", lambda m: " ".join(x["content"] for x in m), budget=300)
print("name after storing a fact:", "Asha" in seen)''',
            'expect': 'The first line prints `False`: the trim removed the name. The second prints `True`: the fact survives every trim.',
            'checks': [
                'Explain in one sentence why the fact works where the message did not.',
                'Decide what a good fact looks like, and write it in one line of your own notes.',
            ],
        },
        {
            'title': 'Step 7: The same memory with LangChain',
            'do': 'Steps 1 to 5 built memory by hand so you can see it. In LangChain 1.x the same three pieces are parameters of `create_agent`: a **checkpointer** saves the conversation per `thread_id`, **summarisation middleware** shrinks old turns, and a **store** keeps long-term facts that tools read through `runtime`.',
            'code': snip('ai06/step7_langchain.py'),
            'expect': 'The agent calls `get_user_fact`, the store returns Gold, and it answers. Ask more questions on `chat-1`: once 8 messages pile up, the oldest are replaced by one summary message and the newest 4 stay word for word. A new `thread_id` starts empty, but the store still knows the plan. A Pydantic warning about `context` may appear; it comes from inside LangGraph and is harmless.',
            'checks': [
                'Map each parameter to your hand-written step: checkpointer (step 1), middleware (steps 2 and 3), store (step 4).',
                'Swap `InMemorySaver` for a database checkpointer (for example the Postgres one) and explain what that buys you after a restart.',
            ],
        },
    ],
    'done': [
        'You can explain the difference between the conversation store and the facts store.',
        'Your trim keeps the system message and never exceeds the budget. Your self-checks pass.',
        'Your facts store refuses secrets in code, and you have tested the refusal.',
        'You have seen a fact survive a trim that dropped the message it came from.',
    ],
    'cheat': [
        ('The agent forgets something said earlier', 'It was trimmed. Store it as a fact if it must survive'),
        ('The answer is worse after summarising', 'The summary lost detail. Keep names and numbers in the summary prompt, or keep the recent messages intact'),
        ('Costs grow with every turn', 'The history is not trimmed. Set a budget and trim before every model call'),
        ('The memory holds something it should not', 'Add the rule in code (a check on save), not only in the prompt'),
        ('Old and new facts disagree', 'Keep the newest value (INSERT OR REPLACE does this). Add a date column if you need to know when it was set'),
    ],
    'quiz': [
        ('Why does the model need the history sent again every turn?', 'The model keeps no state between calls. Each request is a fresh read of whatever you send, so memory is your code’s job.'),
        ('What does trimming lose that summarising keeps?', 'Trimming removes old messages entirely. Summarising keeps their gist in one short message, at the cost of an extra model call.'),
        ('Why keep facts in a database instead of in the conversation?', 'Facts are included every turn no matter how the history is trimmed, so the important details survive.'),
        ('Why refuse secrets in code instead of only telling the model not to store them?', 'A prompt is a request, and a request can be ignored or overridden. A check in code cannot be talked around.'),
    ],
    'sources': 'Memory patterns follow standard chat-history and summarisation practice. LangChain 1.x middleware, checkpointers and stores (step 7) are the production version; tested with langchain 1.5 and langgraph 1.2 using a scripted model. LangGraph’s checkpointers (AI12) persist the whole state between turns, which is the production version of step 1.',
}
