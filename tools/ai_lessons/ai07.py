LESSON = {
    'crumb': 'AI7, Phase 2: Agents with LangChain, a code guide',
    'summary': 'Decide what goes into the context window, in what order, within a token budget. Build a context builder that prioritises sections, prunes old tool output, and reports what it dropped.',
    'lede': [
        'The context window is the only thing the model sees. Engineering it means deciding, every turn, what earns a place in it.',
        'The usual failures are not bad prompts. They are a tool dump that buries the instructions, or a history that pushes out the facts.',
        'You will build a small context builder that works offline, then use it inside an agent turn.',
    ],
    'flow_title': 'What goes into one turn',
    'flow': [
        ('Instructions', 'The rules. Highest priority: they must always be present.'),
        ('Facts', 'Stored user facts (AI6). Small, and important.'),
        ('Retrieved text', 'Documents or tool output for this question (AI8 to AI10).'),
        ('Recent history', 'The latest messages, after old tool output is pruned.'),
        ('Budget check', 'Everything fits, or the builder says what it dropped.'),
    ],
    'concepts': [
        ('The window is a budget', [
            ('p', 'Everything in the window costs tokens, every turn. Input is billed, slows the answer, and can push out what matters.'),
            ('ul', [
                'The answer needs room too. Reserve tokens for it before you fill the rest.',
                'A window that is nearly full can make the model less reliable, even when the text technically fits.',
                'Budget per section, not only for the whole window. Otherwise one section takes everything.',
            ]),
        ]),
        ('Order and priority', [
            ('ul', [
                'Priority decides what survives a tight budget. Instructions first, then facts, then retrieved text, then history.',
                'Order decides how the model reads it. Keep the rules at the top, and the question close to the end.',
                'Those are two different choices. Make both on purpose.',
            ]),
            ('p', 'Tool output is the usual culprit. A tool that returns a 20-page document puts all 20 pages into every later turn. Return the fields the model needs, and prune older tool results once they have been used.'),
            ('cols', [
                ('Raw tool output', [
                    '20 pages of policy text',
                    'Sent again on every later turn',
                ]),
                ('Pruned tool output', [
                    'The first few hundred characters of the result, then a marker that the tool ran',
                    'Small enough that the next answer still has room',
                ]),
            ]),
        ]),
        ('What a builder must report', [
            ('ul', [
                'What it kept, and in what order',
                'What it dropped, by name, so you can tune the priorities',
                'How much of the budget is used, before the call and not after',
            ]),
        ]),
    ],
    'build_intro': 'Build `context.py`, one step at a time. Every step is offline and ends with a self-check. Use the `estimate_tokens` rule from AI1: about four characters per token.',
    'steps': [
        {
            'title': 'Step 1: A builder that respects priorities',
            'do': 'Create `context.py`. Each section has a name, a priority (lower number wins) and text. The builder adds sections in priority order while they fit, then restores the order you wrote them in.',
            'code': '''import math

def estimate_tokens(text):
    return math.ceil(len(text) / 4)

def build_context(sections, budget):
    """sections: (name, priority, text). Lower priority number is more important.
    Returns (text, dropped_names). Sections are added in priority order while they fit."""
    used, included, dropped = 0, [], []
    for name, prio, text in sorted(sections, key=lambda s: s[1]):
        cost = estimate_tokens(text)
        if used + cost <= budget:
            included.append((name, text))
            used += cost
        else:
            dropped.append(name)
    written = {name: i for i, (name, _, _) in enumerate(sections)}
    included.sort(key=lambda p: written[p[0]])
    return "\\n\\n".join(text for _, text in included), dropped

# self-checks
sections = [
    ("rules", 0, "Answer in one sentence. Use only the tools."),
    ("history", 2, "x" * 800),          # 200 tokens, least important
    ("facts", 1, "Name: Asha."),
]
text, dropped = build_context(sections, budget=60)
assert "Answer in one sentence" in text and "Name: Asha." in text
assert dropped == ["history"]
assert text.index("Answer") < text.index("Name")   # written order, not priority order
print("builder checks passed; dropped:", dropped)''',
            'expect': '`builder checks passed; dropped: [\'history\']`. The rules and facts stay; the long history is dropped.',
            'checks': [
                'Make `history` priority 0 and shorten it to 200 characters. Now the rules are dropped, because history fills the budget first. Explain why that is a bad outcome.',
                'Explain the difference between the priority number and the position of a section in the final text.',
            ],
        },
        {
            'title': 'Step 2: Prune old tool output',
            'do': 'Add `prune_tool_results`. It keeps the newest tool results whole, and cuts the older ones to a short prefix. The conversation still shows that a tool ran, so the model does not repeat the call for no reason.',
            'code': '''def prune_tool_results(messages, keep_last=2, max_chars=200):
    tool_index = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    old = set(tool_index[:-keep_last]) if keep_last else set(tool_index)
    out = []
    for i, m in enumerate(messages):
        if i in old and len(m["content"]) > max_chars:
            m = {**m, "content": m["content"][:max_chars] + " [pruned]"}
        out.append(m)
    return out

# self-check: four big tool results, keep the last two
msgs = [{"role": "tool", "content": "y" * 1000} for _ in range(4)]
pruned = prune_tool_results(msgs, keep_last=2, max_chars=200)
assert pruned[0]["content"].endswith("[pruned]") and pruned[1]["content"].endswith("[pruned]")
assert len(pruned[2]["content"]) == 1000 and len(pruned[3]["content"]) == 1000
print("prune checks passed")''',
            'expect': '`prune checks passed`. The two older results are short and marked; the two newest are whole.',
            'checks': [
                'Set `keep_last=0`. Every result is pruned. Decide which tool results an agent must never lose, and say what you would keep instead of a prefix.',
            ],
        },
        {
            'title': 'Step 3: Share the budget across sections',
            'do': 'Add `allocate`. It splits the budget by share, and reserves room for the answer before anything else. Shares are a design decision, so write them down next to the code.',
            'code': '''RESERVE_FOR_ANSWER = 0.2  # keep 20 percent of the window free for the reply

SHARES = {"rules": 0.15, "facts": 0.10, "retrieved": 0.35, "history": 0.40}

def allocate(window, shares=SHARES, reserve=RESERVE_FOR_ANSWER):
    usable = int(window * (1 - reserve))
    return {name: int(usable * share) for name, share in shares.items()}

# self-checks
budgets = allocate(10_000)
assert sum(budgets.values()) <= 10_000 * 0.8
assert budgets["history"] > budgets["facts"]
print("allocation:", budgets)''',
            'expect': 'A dictionary of four budgets that add up to at most 80 percent of 10,000, with history the largest share.',
            'checks': [
                'Change the shares so they add up to more than 1.0. Explain what the builder should do, and add a check that refuses it.',
                'Write one sentence justifying the 0.35 for retrieved text. If you cannot, change it.',
            ],
        },
        {
            'title': 'Step 4: Measure before you send',
            'do': 'Add `report`. It counts tokens per section against the budget, and returns a warning before the call, not after. Use it in your tests, and in production logs.',
            'code': '''def report(sections_text, budgets):
    lines, total = [], 0
    for name, text in sections_text.items():
        used = estimate_tokens(text)
        total += used
        flag = "OVER" if used > budgets.get(name, 0) else "ok"
        lines.append(f"{name}: {used} of {budgets.get(name, 0)} tokens [{flag}]")
    lines.append(f"total: {total}")
    return "\\n".join(lines)

print(report({"rules": "Answer briefly.", "history": "z" * 900}, {"rules": 50, "history": 100}))''',
            'expect': 'Two section lines, one marked OVER because the history exceeds its share, and a total.',
            'checks': [
                'Add a `window` parameter to `report` and a warning line when the total is above 80 percent of `window`.',
            ],
        },
        {
            'title': 'Step 5: One agent turn with the builder',
            'do': 'Add `agent_turn`. It prunes tool results, builds the context from named sections under their budgets, and calls the model with the built context as one system message, with the rules at the top. The reply function is passed in, so you can test it offline. Pruning only changes messages whose role is tool, so it has an effect only when history contains tool results.',
            'code': '''def agent_turn(facts, retrieved, history, reply_fn, window=4000):
    budgets = allocate(window)
    rules = "Answer in one sentence. Use only the tools you are given."
    sections = [
        ("rules", 0, rules),
        ("facts", 1, "Known facts: " + "; ".join(f"{k} = {v}" for k, v in facts.items())),
        ("retrieved", 2, retrieved),
        ("history", 3, "\\n".join(f"{m['role']}: {m['content']}" for m in prune_tool_results(history))),
    ]
    # enforce each section's own share, then fill the window in priority order
    capped = [(n, p, t[: budgets[n] * 4]) for n, p, t in sections]
    text, dropped = build_context(capped, budget=sum(budgets.values()))
    answer = reply_fn([{"role": "system", "content": text}])
    return answer, dropped

answer, dropped = agent_turn(
    facts={"name": "Asha"},
    retrieved="Order 1042 shipped on Monday.",
    history=[{"role": "user", "content": "Where is my order?"}],
    reply_fn=lambda msgs: f"(context was {len(msgs[0]['content'])} characters)",
)
print(answer, "dropped:", dropped)''',
            'expect': 'A line showing the context size, and `dropped: []` for this small input.',
            'checks': [
                'Make `retrieved` a 40,000-character string. Confirm it is capped by its share, and that the rules and facts are still present.',
                'Replace the reply function with a real call from AI3. Ask a question whose answer is only in `retrieved`.',
            ],
        },
        {
            'title': 'Step 6: Break it: a document that eats the window',
            'do': 'Remove each section’s own cap, so one document can use the whole budget. Watch what the builder reports, and what it would have lost.',
            'code': '''def agent_turn_uncapped(facts, retrieved, history, window=4000):
    budgets = allocate(window)
    sections = [
        ("rules", 0, "Answer in one sentence. Use only the tools you are given."),
        ("facts", 1, "Known facts: " + "; ".join(f"{k} = {v}" for k, v in facts.items())),
        ("retrieved", 2, retrieved),
        ("history", 3, "\\n".join(f"{m['role']}: {m['content']}" for m in history)),
    ]
    return build_context(sections, budget=sum(budgets.values()))

big_doc = "Shipping policy paragraph. " * 3000
text, dropped = agent_turn_uncapped(
    facts={"name": "Asha", "tier": "gold"},
    retrieved=big_doc,
    history=[{"role": "user", "content": "Am I entitled to free returns?"}],
)
print("dropped:", dropped)
assert dropped == ["retrieved"]
assert "Am I entitled" in text and "Known facts" in text
print("the document was reported, not silently lost")''',
            'expect': '`dropped: [\'retrieved\']`, then the second line. The rules, facts and question stay; the document is reported, not silently lost.',
            'checks': [
                'Move `facts` to priority 3, the same as history, and make the document a little smaller. Predict which section is dropped before you run it.',
                'Explain why capping a section by its share is safer than a single global limit.',
            ],
        },
    ],
    'done': [
        'Your builder keeps the highest-priority sections when the budget is tight, and reports what it dropped.',
        'Your pruning keeps the newest tool output whole and shortens the rest.',
        'Your shares add up to less than the whole window, and the answer always has room.',
        'You can explain why priority and position are separate decisions.',
    ],
    'cheat': [
        ('The answer ignores the instructions', 'The rules were dropped or pushed down. Give them priority 0 and check the report'),
        ('A fact disappears when a document is added', 'The document took its budget. Lower the retrieved share, or raise the facts share'),
        ('Each turn costs more and answers get vaguer', 'History and tool output are not pruned. Prune before every call'),
        ('Nothing is dropped, but the answer is poor', 'The window is nearly full. Reserve more for the answer, or retrieve less'),
        ('The builder reports the wrong totals', 'The token estimate is rough. Replace it with the provider’s count before you tune budgets'),
    ],
    'quiz': [
        ('What does a priority decide, and what does position decide?', 'Priority decides what is kept when the budget is tight. Position decides the order the model reads the text in. They are separate choices.'),
        ('Why cap each section by its own share, not only the whole window?', 'Without shares, one large section, such as a document, can take the whole window and push out the rules and facts.'),
        ('Why keep the newest tool results whole?', 'The newest results are usually the ones the next answer depends on. Older results have been used, so a short summary is enough.'),
        ('Why reserve room for the answer before filling the context?', 'If the context fills the window, the model has no space to write its answer, and the call fails or cuts the answer short.'),
    ],
    'sources': 'Sources: the AI1 token rule, the AI6 memory sections, and standard context budgeting practice. The builder is a teaching version: production code should use the provider’s token counter and the LangChain or LangGraph state tools from AI12.',
}
