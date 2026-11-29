from ai_lessons._snip import snip

"""Generated from the hand-built page; edit here, then run tools/build_ai.py."""
LESSON = {'crumb': 'AI2, Phase 1: LLM foundations',
 'summary': 'Write prompts a model follows: system and user messages, few-shot examples, and JSON output '
            'checked against a schema. Then build a triage classifier in Python with LangChain and Pydantic.',
 'lede': ['A prompt is a list of **messages** with roles. The system message sets the rules; the user '
          'message carries the task.',
          'Ask for **JSON** and check it against a **schema**. Never trust a string you have not parsed and '
          'validated.',
          'You will build a ticket **triage classifier** that returns a typed Python object, and test it '
          'against tricky input.'],
 'flow_title': 'From messages to a checked object',
 'flow': [('1. Messages in',
           'A system message holds the rules and the output format. A user message holds the ticket.'),
          ('2. The model replies',
           'Without a schema, the reply is free text. It may be fenced or have a sentence in front.'),
          ('3. The reply is checked',
           'The schema tests each field: the type, the allowed values and the range.'),
          ('4. A typed object', 'Only a reply that passes becomes an object your code can use.')],
 'concepts': [('Roles, examples and schemas',
               [('p',
                 'A prompt is a list of messages with roles. The system message holds the rules; the user '
                 'message holds the task.'),
                ('ul',
                 ['Few-shot examples show where one label ends and another begins, which a written rule '
                  'often describes poorly.',
                  'A free-text reply can be fenced or padded. A schema makes the shape a contract.',
                  'A schema checks shape and allowed values. It does not check whether the answer is '
                  'true.'])]),
 ('The other sampling knob: top-p', [('ul', ['**Temperature** reshapes the probabilities: low for repeatable answers, higher for variety.', '**top-p** (nucleus sampling) keeps only the smallest set of likely tokens whose probabilities add up to p, for example 0.9, and samples from those.', 'Adjust one of the two, not both. For structured output and agents, keep temperature low and leave top-p at its default.'])])],
 'build_intro': 'Build `triage.py` one step at a time. Steps 1, 2 and 4 run offline with Pydantic. Step 3 '
                'calls a model and needs an API key.',
 'steps': [{'title': 'Step 1: Define the shape',
            'do': 'Create `triage.py`. Each field is a type, with limits. The descriptions are what a model '
                  'reads when it fills the fields.',
            'code': 'from typing import Literal\n'
                    'from pydantic import BaseModel, Field\n'
                    '\n'
                    'class Triage(BaseModel):\n'
                    '    category: Literal["billing", "bug", "feature"]\n'
                    '    urgency: int = Field(ge=1, le=5, description="1 = low, 5 = service is down")\n'
                    '    summary: str = Field(max_length=120, description="one sentence, no names")\n'
                    '    needs_human: bool = Field(description="true if a person must act today")\n'
                    '\n'
                    'print(Triage.model_validate_json(\'{"category": "billing", "urgency": 4, "summary": '
                    '"Charged twice", "needs_human": true}\'))',
            'expect': "The model prints as a typed object: `category='billing' urgency=4 ...`.",
            'checks': ['Print `Triage.model_json_schema()` and find the field descriptions in it.']},
           {'title': 'Step 2: Check replies against the shape',
            'do': 'Feed the model four replies: a good one, a fenced one, one with an invented category, and '
                  'one with urgency 9. Read each result.',
            'code': 'from pydantic import ValidationError\n'
                    '\n'
                    'replies = [\n'
                    '    \'{"category": "billing", "urgency": 4, "summary": "x", "needs_human": true}\',\n'
                    '    \'```json\\n{"category": "billing", "urgency": 4, "summary": "x", "needs_human": '
                    "true}\\n```',\n"
                    '    \'{"category": "refund", "urgency": 2, "summary": "x", "needs_human": true}\',\n'
                    '    \'{"category": "bug", "urgency": 9, "summary": "x", "needs_human": false}\',\n'
                    ']\n'
                    'for text in replies:\n'
                    '    try:\n'
                    '        Triage.model_validate_json(text)\n'
                    '        print("accepted")\n'
                    '    except ValidationError as e:\n'
                    '        print("rejected:", e.errors()[0]["type"])',
            'expect': 'accepted, then rejected for the fence, the invented category and the urgency of 9. '
                      'The fenced reply is not valid JSON, so it fails.',
            'checks': ['Send the string "four" as urgency, then the string "4". Pydantic converts "4" to the '
                       'number 4; explain why "four" is rejected.']},
           {'title': 'Step 3: Call the model with structured output',
            'do': 'Needs an API key. The model is asked to fill the Triage shape, so the reply arrives '
                  'already checked. Install the provider package, such as `langchain-anthropic`, and replace '
                  'the model name.',
            'code': 'from langchain.chat_models import init_chat_model\n'
                    '\n'
                    'model = init_chat_model("anthropic:your-model-name", temperature=0)\n'
                    'classifier = model.with_structured_output(Triage)\n'
                    'result = classifier.invoke("I was charged twice this month and nothing works in the '
                    'app.")\n'
                    'print(type(result).__name__, result.category, result.urgency)',
            'expect': 'A `Triage` object, with a category and an urgency as numbers.',
            'checks': ['Run five tickets: a billing one, an outage, a feature wish, a vague "it\'s broken" '
                       'and a sarcastic one. Note which fields the model gets wrong.']},
           {'title': 'Step 4: A valid shape can still be wrong',
            'do': 'Build a Triage object with the wrong category. Pydantic accepts it, because the shape is '
                  'right. Only tests against known answers catch this.',
            'code': 'wrong = Triage(category="billing", urgency=5, summary="App crashes on login", '
                    'needs_human=False)\n'
                    'print("accepted, but wrong:", wrong.category)',
            'expect': 'The object is accepted. The shape is valid, the label is not.',
            'checks': ['Write one test that would catch this: a ticket with a known category, and the '
                       'expected answer.']},
 {'title': 'Step 5: Prompt templates and few-shot examples', 'do': 'Hard-coded strings get messy once a prompt has a system message, examples and a variable. A `ChatPromptTemplate` keeps them in one place, and `FewShotChatMessagePromptTemplate` turns a list of examples into human and AI turns. Pipe the template into a model to make a chain.', 'code': snip('ai02/templates.py'), 'expect': 'Six messages: the system rule, two example pairs (human then ai), and your ticket last. The examples teach the format better than another sentence of instructions.', 'checks': ['Add an example for “account” and check that it appears in the right place.', 'Uncomment the two chain lines with your model and classify five tickets.']}],
 'cheat': [['The model ignores a rule in the system message',
            'Move the rule to the top, make it specific, and show one example of it'],
           ['The output has a code fence or a sentence before the JSON',
            'Use structured output (a schema) instead of asking nicely for raw JSON'],
           ['A label is wrong for a kind of input',
            'Add a few-shot example of that input with the right label'],
           ['The same input gets different fields across runs',
            'Set temperature to 0 for extraction and classification'],
           ['A field is valid JSON but wrong',
            'A schema checks shape, not truth. Test the values with real examples']],
 'quiz': [['Why put the rules in the system message and the ticket in the user message?',
           'The system message sets standing instructions for every turn. The user message carries the input '
           'that changes each time. Keeping them apart makes the rules easy to change and the input easy to '
           'swap.'],
          ['The model returns a valid JSON string wrapped in a code fence. What is the fix?',
           'Use structured output so the provider returns an object that matches the schema. Stripping the '
           'fence in your code works too, but it is a patch. Validate whichever you use.'],
          ['Why are few-shot examples useful for a classifier?',
           'They show the boundary between labels with real inputs, which a written rule often describes '
           'poorly. Each example costs tokens, so keep them few and pick the confusing cases.'],
          ['A schema says urgency is an integer from 1 to 5. The model returns 4.5. What happens?',
           'A correct schema rejects it, because 4.5 is not a whole number. Your code must then decide: '
           'retry with the error message, fall back to a default, or send the ticket to a person.']],
 'done': ['Your schema rejects a reply with an invented category or an urgency of 9.',
          'You can explain why a valid shape does not prove a correct answer.',
          'You know which step needs a key and which runs offline.'],
 'sources': 'The Python uses '
            'LangChain’s `init_chat_model` and `with_structured_output` with Pydantic models; check the '
            'current LangChain docs for the exact provider string before you run it.'}
