from ai_lessons._snip import snip

"""Generated from the hand-built page; edit here, then run tools/build_ai.py."""
LESSON = {'crumb': 'AI1, Phase 1: LLM foundations',
 'summary': "What a large language model actually does, from an agent builder's point of view: tokens, the "
            'context window, next-token prediction, temperature and model trade-offs.',
 'lede': ['A model reads **tokens**, not words, and predicts **one next token at a time**. An agent is that '
          'loop with tools added.',
          'Everything the model can use must fit in its **context window**: your instructions, the '
          'conversation, tool results and its own answer.',
          '**Sampling** decides how the next token is picked. Temperature trades predictable for varied.'],
 'flow_title': 'Tokens, context and sampling',
 'flow': [('1. Text in',
           'Your prompt is plain text. Before the model sees it, it is split into tokens, chunks that are '
           'often a word or part of one.'),
          ('2. Tokens become ids',
           'Each token maps to a number from a fixed vocabulary. The model never sees letters, only these '
           'ids.'),
          ('3. The model scores',
           'The whole sequence passes through the network, which scores every possible next token.'),
          ('4. One is picked',
           'Sampling picks one token, using temperature, and appends it. The loop repeats until the answer '
           'ends.')],
 'concepts': [('What the model does, and what it does not',
               [('p',
                 'An LLM predicts the next token from the tokens before it. Chat, tools and reasoning are '
                 'built on that single step.'),
                ('ul',
                 ['Tokens, not words, are what the model counts and bills.',
                  'The context window is the model’s working memory: instructions, history, tool results and '
                  'the answer all share it.',
                  'Sampling decides how the next token is picked. Low temperature is repeatable; high '
                  'temperature is varied.'])]),
 ('Choosing a model', [('ul', ['**Closed-weight** families such as Claude (Anthropic), GPT (OpenAI) and Gemini (Google) are called over an API. **Open-weight** families such as Llama (Meta), Qwen and DeepSeek can also be downloaded and run on your own hardware.', 'Within a family, bigger models reason better but are slower and cost more. Many agent systems send easy steps to a small model and hard ones to a large one (AI23).', '**Ollama** runs open models on your own machine: free, private and offline, with speed and quality limited by your hardware.', '**Prompting** changes what you ask; **RAG** gives the model your facts at question time (Phase 3); **fine-tuning** changes the weights to learn a style or a format. Try them in that order: most problems that look like fine-tuning problems are prompt or retrieval problems.'])])],
 'build_intro': 'Build `budget.py` in one file. Each step runs offline, with no API key, and ends with a '
                'self-check.',
 'steps': [{'title': 'Step 1: Estimate tokens',
            'do': 'Create `budget.py`. The estimate is about four characters per token, rounded up. It is a '
                  'rule of thumb, not the provider’s real count.',
            'code': 'import math\n'
                    '\n'
                    'def estimate_tokens(text: str) -> int:\n'
                    '    # Rough rule for English: about four characters per token.\n'
                    '    return math.ceil(len(text) / 4)\n'
                    '\n'
                    'print(estimate_tokens("Refunds take 5 business days."))',
            'expect': 'A small number, roughly one quarter of the number of characters.',
            'checks': ['Estimate a paragraph from your own notes. Compare the estimate with the length of '
                       'the text in characters.']},
           {'title': 'Step 2: Check a budget',
            'do': 'Add `fits(messages, window, reserve)`. It sums the tokens of every message and returns '
                  'True only when the total plus the reserve for the answer fits the window.',
            'code': 'def fits(messages: list[dict], window: int, reserve: int) -> bool:\n'
                    '    used = sum(estimate_tokens(m["content"]) for m in messages)\n'
                    '    return used + reserve <= window',
            'expect': 'Nothing prints yet. The function is ready for the self-checks in step 3.',
            'checks': ['Explain why `reserve` is subtracted from the window before the messages are '
                       'counted.']},
           {'title': 'Step 3: Self-checks',
            'do': 'Add the three checks below. They cover an empty list, a message exactly at the limit, and '
                  'one token over.',
            'code': 'assert fits([], window=100, reserve=10) is True\n'
                    'assert fits([{"content": "a" * 40}], window=20, reserve=10) is True    # 10 + 10 = 20, '
                    'exactly at the limit\n'
                    'assert fits([{"content": "a" * 44}], window=20, reserve=10) is False   # 11 + 10 = 21, '
                    'one over\n'
                    'print("budget checks passed")',
            'expect': '`budget checks passed`, and no error.',
            'checks': ['Change the last check to 43 characters. Predict whether it passes, then run it.']},
           {'title': 'Step 4: Break it on purpose',
            'do': 'Build a list of messages with a system rule and two long documents. Shrink the window '
                  'until `fits` returns False, and note the window size where it flips.',
            'code': 'docs = [{"content": "policy text " * 200}, {"content": "faq text " * 200}]\n'
                    'rules = [{"content": "Answer in one sentence."}]\n'
                    'for window in range(3000, 0, -50):\n'
                    '    if not fits(rules + docs, window=window, reserve=100):\n'
                    '        print("first window that fails:", window)\n'
                    '        break',
            'expect': 'The first window size, going down from 3,000 in steps of 50, where the messages no longer fit. With this text it is around 1,150 tokens.',
            'checks': ['Decide which message you would trim first, and write down why.']},
 {'title': 'Step 5: Run a model on your own machine', 'do': 'Install Ollama from ollama.com, pull a small open model, and call it through the same LangChain interface you will use with hosted models in AI3. Nothing leaves your machine and nothing is billed.', 'code': snip('ai01/local_model.py'), 'expect': 'One sentence about tokens, then a dictionary of token counts. It is slower than a hosted model on most laptops, and the first call waits while the model loads.', 'checks': ['Ask the same question at temperature 0 and at 1 three times each. Compare with the sampling demo above.', 'Change `qwen3` to a larger model your machine can hold and compare the answer and the time taken.']}],
 'cheat': [['The agent ignores a rule from early in the chat',
            'Check the window: old text may have been cut or pushed out'],
           ['Two runs of the same prompt give different answers',
            'Sampling. Lower the temperature for steps that must be consistent'],
           ['The request is too big for the model',
            'Count tokens first; summarise or retrieve instead of pasting everything'],
           ['Simple steps are slow and costly',
            'Use a smaller, faster model for them; keep the large one for hard reasoning'],
           ['The model states something false with confidence',
            'It predicts plausible text; give it the facts (tools or retrieval) rather than trusting '
            'memory']],
 'quiz': [['Why does an agent count tokens, not words or characters?',
           'The model reads and bills in tokens, and its window is measured in tokens. A word can be one '
           'token or several, so word counts are only a rough guide.'],
          ['The window is 128k tokens and the prompt uses 120k. Can the model still answer a long question?',
           'Probably not well. The answer also needs room in the same window, so the prompt must leave space '
           'for the output. Trim history or retrieve less.'],
          ['Temperature is 0. Is the output guaranteed to be the same every time?',
           'Close to it, not guaranteed. Provider-side batching and hardware can still change results '
           'slightly. Treat low temperature as “more consistent”, not “deterministic”.'],
          ['Why do agents need tools if the model already “knows” a lot?',
           'Its knowledge is frozen at training time and it can be wrong. Tools let it fetch current data, '
           'run code or act in a system, and the result goes back into the context so the answer is '
           'grounded.']],
 'done': ['The three self-checks pass.',
          'You can explain the difference between a token and a word.',
          'You know the window is shared by instructions, history, tool results and the answer.'],
 'sources': 'Concepts follow the usual '
            'tokenisation, context-window and sampling descriptions in provider documentation; the '
            'probabilities on this page are invented for teaching.'}
