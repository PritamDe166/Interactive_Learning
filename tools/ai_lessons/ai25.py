LESSON = {
    'crumb': 'AI25, Phase 7: Production & AI system design, a code guide',
    'summary': 'Answer an AI system design question in order: requirements, data, retrieval, evaluation, guardrails, cost, and the trade-offs you chose. Practise with a timer, a rubric and a capacity estimate.',
    'lede': [
        'AI design questions are judged on structure. A strong answer names the requirement first, then the parts, then how you would know it works.',
        'The model is one box in the design. Most of the real decisions are data, retrieval, evaluation, guardrails and cost.',
        'You will practise one question, "design a RAG support bot", in order, with a capacity estimate you can check with code.',
    ],
    'flow_title': 'The order of a strong answer',
    'flow': [
        ('1. Requirements', 'Who asks, what counts as good, what must never happen.'),
        ('2. Data', 'Sources, freshness, ingestion pipeline (AI9).'),
        ('3. Retrieval and answer', 'Search, grading, citations (AI10, AI11, AI16).'),
        ('4. Evaluation and guardrails', 'How you measure quality and block harm (AI19, AI20).'),
        ('5. Cost, latency, operations', 'Capacity, routing, caching, monitoring (AI21, AI23).'),
        ('6. Trade-offs', 'What you chose, what you gave up, and what you would change first.'),
    ],
    'concepts': [
        ('What the interviewer is checking', [
            ('cols', [
                ('Structure', [
                    'You clarify before you design',
                    'You go in order, and say which step you are on',
                ]),
                ('Judgement', [
                    'You name trade-offs, with numbers where you can',
                    'You know when not to use a model at all',
                ]),
                ('Operations', [
                    'You say how you would measure, alert and roll back',
                    'You plan for failure: a provider down, a bad index',
                ]),
            ]),
            ('ul', [
                'Ask three questions before you draw anything: the users and volume, the source of truth, and the cost of a wrong answer.',
                'A design with no evaluation plan is incomplete. Say how you would know it works.',
            ]),
        ]),
    ],
    'build_intro': 'Practise with `capacity.py`. The estimate is the part you can check with code. Then write the design in the six sections above, on one page, under a timer of 35 minutes. No API key is needed.',
    'steps': [
        {
            'title': 'Step 1: Requirements, in numbers',
            'do': 'Write the requirements before any component. Users, questions per day, the answer time you need, the cost you can bear, and the failures you must never allow (for example, an answer that quotes a policy that no longer exists). These numbers drive every later decision.',
            'code': None,
            'expect': 'A short list: 20,000 users, 3 questions per user per day, answers under 5 seconds, and a rule that answers must cite a current source or say they cannot find one.',
            'checks': [
                'Write three questions you would ask the interviewer before designing. Say what each answer would change.',
            ],
        },
        {
            'title': 'Step 2: Estimate the daily load and cost',
            'do': 'Create `capacity.py`. It turns the requirements into a daily number of model calls, tokens and cost. Put every assumption in a named constant, so the interviewer can change one and see the result. The prices are placeholders: use your provider’s current prices.',
            'code': '''USERS = 20_000
QUESTIONS_PER_USER = 3
INPUT_TOKENS = 3_000        # prompt, retrieved chunks, history
OUTPUT_TOKENS = 300
PRICE_IN, PRICE_OUT = 3.0, 15.0   # USD per million tokens, placeholders

def daily_cost(users, per_user, tin, tout, p_in, p_out):
    calls = users * per_user
    return calls, calls * (tin * p_in + tout * p_out) / 1_000_000

calls, cost = daily_cost(USERS, QUESTIONS_PER_USER, INPUT_TOKENS, OUTPUT_TOKENS, PRICE_IN, PRICE_OUT)
print(f"{calls:,} calls per day, about ${cost:,.2f} per day")
assert calls == 60_000
# a cache that answers 30 percent of questions for free cuts the model bill by the same share
print(f"with a 30% cache: about ${cost * 0.7:,.2f} per day")''',
            'expect': '`60,000 calls per day`, then a cost line in dollars, then the cost with a 30 percent cache, which is 70 percent of the first number.',
            'checks': [
                'Change the input tokens to 10,000 and predict the new cost before you run it. Then run it.',
                'Say which assumption you would check first in a real interview, and why.',
            ],
        },
        {
            'title': 'Step 3: Draw the six sections',
            'do': 'Write the design on one page under the six headings from the flow above. Each heading gets at most a short paragraph or a list. Put the data pipeline and the retrieval path in one diagram, with the evaluation loop beside it.',
            'code': None,
            'expect': 'A page with six headings, each filled, and one diagram that shows where data enters, where it is searched, and where answers are checked.',
            'checks': [
                'Check the page against the requirements from step 1. Every requirement should map to a section. Mark any that do not.',
            ],
        },
        {
            'title': 'Step 4: Practise the trade-offs out loud',
            'do': 'Pick three decisions from your design and say, out loud, what you chose, what you gave up, and what would make you change it. Examples: a small model for most traffic, a vector store that is simple to run, a grader that is a rule before it is a model.',
            'code': None,
            'expect': 'Three short statements, each with a what, a gave-up and a change-if. Interviewers listen for the second part most.',
            'checks': [
                'Record yourself for two minutes on one trade-off. Listen back: did you name a cost?',
            ],
        },
        {
            'title': 'Step 5: Score yourself with a rubric',
            'do': 'Score your design from 0 to 2 on each line: clarified requirements; ordered design; retrieval and grounding; evaluation plan; guardrails; cost estimate; failure handling; trade-offs named. Then fix the lowest two.',
            'code': None,
            'expect': 'A total out of 16, and two named weaknesses with a fix for each.',
            'checks': [
                'Repeat the exercise on a different question: "design a summariser for long meeting notes". Notice which sections change and which stay the same.',
            ],
        },
    ],
    'done': [
        'You clarify requirements in numbers before you design.',
        'Your capacity estimate changes when one assumption changes, and you can say why.',
        'Your design has an evaluation plan and a failure plan, not only components.',
        'You can name three trade-offs, each with what you gave up.',
    ],
    'cheat': [
        ('The interviewer asks about scale and you have no numbers', 'Make assumptions out loud, label them, and show how the answer changes'),
        ('The design is only boxes', 'Add data, evaluation, guardrails and cost. A model box alone is not a design'),
        ('You go straight to the model', 'Ask whether a rule, a search or a cache could answer most requests first'),
        ('You skip failure', 'Name the failures: provider down, index stale, bad answer. Say what the user sees for each'),
        ('The trade-offs are vague', 'Attach a number to each: a cost, a latency, or an accuracy you measured'),
    ],
    'quiz': [
        ('What should you do before drawing a design?', 'Clarify the requirements in numbers: users, volume, latency, cost and the failures that must not happen.'),
        ('Why keep assumptions as named constants?', 'So the interviewer can change one and see the effect. It shows the design responds to the numbers, not to a guess.'),
        ('Why is an evaluation plan part of the design?', 'Without it you cannot tell whether the system works, or whether a change made it worse. It is a component, not an afterthought.'),
        ('What do interviewers listen for in a trade-off?', 'What you gave up and what would change your mind. Naming only the benefit sounds like a sales pitch.'),
    ],
    'sources': 'Sources: general AI system design practice (requirements, retrieval, evaluation, cost). The capacity numbers are assumptions for practice. Use the current prices from your provider when you estimate a real system.',
}
