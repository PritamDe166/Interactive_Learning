from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI28, Phase 7: Production & AI system design, a code guide',
    'summary': 'Build and run agents on AWS: call Bedrock models with tools, add managed RAG with Knowledge Bases and safety checks with Guardrails, then host your own LangGraph agent on Bedrock AgentCore with its memory, gateway, identity and observability services.',
    'lede': [
        '**Amazon Bedrock** serves models from several providers behind one API, **Converse**, with tool use built in.',
        '**Knowledge Bases** run the RAG pipeline for you (ingest, embed, store, retrieve, cite); **Guardrails** check input and output against your rules.',
        '**Bedrock AgentCore** hosts the agent you wrote, in any framework: one isolated session per user, plus managed memory, a gateway that turns APIs into MCP tools, identity and tracing.',
        'Everything here was checked against the AWS SDKs offline. Running it for real needs an AWS account, model access in Bedrock, and costs money: delete what you create.',
    ],
    'flow_title': 'One agent on AWS, piece by piece',
    'flow': [
        ('Bedrock model', 'Your code calls Converse. The model may ask for a tool instead of answering.'),
        ('Your tools', 'Your code runs the tool and sends the result back, exactly as in AI4 and AI5.'),
        ('Knowledge Base', 'A managed RAG pipeline over documents in S3: retrieve chunks, or retrieve and generate with citations.'),
        ('Guardrail', 'Checks the input and the answer against your rules: denied topics, PII, harmful content.'),
        ('AgentCore Runtime', 'Hosts your LangGraph agent. Each user session gets its own isolated microVM.'),
        ('AgentCore services', 'Memory keeps facts across sessions; Gateway exposes your APIs as MCP tools; Identity and Observability secure and trace it.'),
    ],
    'concepts': [
        ('Which AWS piece does what', [
            ('cols', [
                ('Bedrock', [
                    '**Converse**: one request shape for every model, with tools, streaming and guardrails',
                    '**Knowledge Bases**: S3 documents in, cited answers out; you choose the vector store',
                    '**Guardrails**: denied topics, word filters, PII redaction, grounding checks; also callable on its own with ApplyGuardrail',
                    '**Bedrock Agents**: a fully managed, configured agent. Less code, less control; AgentCore is the choice when you write the agent yourself',
                ]),
                ('AgentCore', [
                    '**Runtime**: hosts your agent (LangGraph, Strands, CrewAI, your own), each session in its own microVM, up to 8 hours',
                    '**Memory**: short-term events per session, and long-term records extracted per user',
                    '**Gateway**: turns REST APIs and Lambda functions into MCP tools behind one endpoint',
                    '**Identity**: who may call the agent, and OAuth tokens for the third-party APIs it calls',
                    '**Observability**: traces, latency and token use in CloudWatch, through OpenTelemetry',
                ]),
            ]),
            ('ul', [
                'Session state in the runtime is temporary: a session ends after 15 minutes idle or 8 hours in total. Anything that must survive goes to AgentCore Memory or your own database.',
                'Compare with AI24: Lambda stops at 15 minutes and keeps no session; ECS runs as long as you like but you manage it. AgentCore is built for agent sessions.',
                'Model IDs differ per region, and newer models are often called through an inference profile ID. Copy the ID from the Bedrock console rather than guessing it.',
            ]),
        ]),
    ],
    'build_intro': 'Install `boto3` (and for steps 2, 5 and 6 also `langchain langchain-aws bedrock-agentcore bedrock-agentcore-starter-toolkit`). Configure AWS credentials (`aws configure`), pick a region where Bedrock is available, and enable access to a model in the Bedrock console. Replace every `your-...-id` with a real value. Steps 3 and 4 need a Knowledge Base and a Guardrail created in the console first.',
    'steps': [
        {
            'title': 'Step 1: Call a Bedrock model with a tool',
            'do': 'Create `converse_tools.py`. Converse takes the conversation and a tool list; when the reply’s `stopReason` is `tool_use`, run every requested tool and send the results back with their `toolUseId`. It is the loop from AI5, in Bedrock’s message shape.',
            'code': snip('ai28/converse_tools.py'),
            'expect': '“Order 1042 has shipped and arrives Thursday.” Two Converse calls: the first ends with `tool_use`, the second with `end_turn`.',
            'checks': [
                'Print `reply["usage"]` on each call and work out the cost with your model’s price (AI3).',
                'Change `MODEL_ID` to a model from a different provider in the catalogue. Confirm nothing else changes: that is the point of Converse.',
            ],
        },
        {
            'title': 'Step 2: The same agent with LangChain',
            'do': '`langchain-aws` wraps Converse as a chat model, so `create_agent`, LangGraph and everything from Phases 2 to 4 work on Bedrock unchanged. Only the model line differs.',
            'code': snip('ai28/langchain_bedrock.py'),
            'expect': 'The same answer as step 1, with LangChain running the tool loop.',
            'checks': [
                'Take the LangGraph agent from AI12 step 7 and swap its model line for this one.',
                'If you see a warning that streaming is disabled for your model ID, read it: some IDs are not yet known to the package, and calls fall back to the non-streaming API.',
            ],
        },
        {
            'title': 'Step 3: Managed RAG with a Knowledge Base',
            'do': 'Create a Knowledge Base in the console over an S3 folder of documents. Then either **retrieve** chunks for your own prompt (AI10), or **retrieve and generate**, where Bedrock runs the whole chain and returns citations.',
            'code': snip('ai28/knowledge_base.py'),
            'expect': 'A scored chunk from `s3://.../policy.md`, then a generated answer with a citation pointing at the same file.',
            'checks': [
                'Compare with your own pipeline from AI8 to AI10: which steps did the Knowledge Base take over, and which choices did you lose (chunking, re-ranking, prompt)?',
                'Wrap `retrieve` in a `@tool` and give it to the agent from step 2. That is agentic RAG (AI16) on AWS.',
            ],
        },
        {
            'title': 'Step 4: Guardrails on input and output',
            'do': 'Create a Guardrail in the console (for example: block card numbers, deny the topic “other customers’ data”). Check text on its own with `apply_guardrail`, or attach it to a Converse call so Bedrock checks both the prompt and the answer.',
            'code': snip('ai28/guardrails.py'),
            'expect': '`action: GUARDRAIL_INTERVENED` with your configured message, then `stop reason: guardrail_intervened`. The model never saw the blocked request.',
            'checks': [
                'Run tool results through `apply_guardrail` with `source="OUTPUT"` before the model reads them. Which attack from AI19 does that help with?',
                'List what a Guardrail cannot know, such as whether this user may refund this order. Those checks stay in your code (AI19 step 3).',
            ],
        },
        {
            'title': 'Step 5: Host the agent on AgentCore Runtime',
            'do': 'Wrap the agent in `BedrockAgentCoreApp`. Four lines turn it into the HTTP service AgentCore expects: `/invocations` for requests and `/ping` for health. Run it locally first; the deployed version behaves the same.',
            'code': snip('ai28/agentcore_agent.py'),
            'expect': 'Run `python agent.py`. `curl localhost:8080/ping` returns `{"status":"Healthy",...}`; a POST to `/invocations` with `{"prompt": "Where is order 1042?"}` returns `{"answer": "..."}`.',
            'checks': [
                'Once deployed, invoke twice with the same `--session-id`. Explain what the session keeps between the two calls and what it loses after 15 idle minutes.',
            ],
        },
        {
            'title': 'Step 6: Deploy, invoke and clean up',
            'do': 'The starter toolkit builds the container in CodeBuild (no local Docker needed), creates the IAM role and ECR repository, and deploys to the runtime. `deploy` was called `launch` in older guides.',
            'code': snip('ai28/deploy.sh'),
            'expect': '`deploy` prints the agent’s ARN; `invoke` returns the same JSON as the local run; traces appear in CloudWatch under GenAI Observability.',
            'checks': [
                'Run `agentcore deploy --local` first to test the container on your machine.',
                'Find the agent’s IAM role and add only the permissions it needs, for example `bedrock:InvokeModel` on one model.',
            ],
        },
        {
            'title': 'Step 7: Memory that outlives the session',
            'do': 'Runtime sessions are temporary, so keep conversation and facts in **AgentCore Memory**. Save each turn as an event; a semantic strategy extracts long-term facts per user, which you search later and add to the prompt (AI6, AI7).',
            'code': snip('ai28/agentcore_memory.py'),
            'expect': 'The memory is created and becomes ACTIVE, the turn is saved, and a later search returns an extracted fact such as “The user is on the Gold plan and prefers email.” Extraction runs in the background, so a brand-new fact can take a little while to appear.',
            'checks': [
                'Put the `retrieve_memories` call inside the entrypoint from step 5, before the agent runs, and add the facts to the system prompt.',
                'Decide which namespace each fact belongs in (per user, per session, shared). What would leak if you chose wrong?',
            ],
        },
    ],
    'done': [
        'You called a Bedrock model with tools through Converse and through LangChain.',
        'You know when to use a Knowledge Base and when to keep your own RAG pipeline.',
        'Your agent has a Guardrail on input and output, and you know what it cannot check.',
        'Your LangGraph agent runs on AgentCore Runtime with Memory, and you deleted what you created.',
    ],
    'cheat': [
        ('AccessDeniedException on a model', 'Enable the model in the Bedrock console for this region, and give the role bedrock:InvokeModel'),
        ('ValidationException about the model ID', 'Copy the ID or inference profile ID from the console; IDs differ per region'),
        ('Need RAG fast over S3 documents', 'A Knowledge Base; keep your own pipeline when you need custom chunking or re-ranking'),
        ('Must block topics or PII in and out', 'A Guardrail on Converse, plus apply_guardrail on tool results'),
        ('Agent sessions longer than 15 minutes', 'AgentCore Runtime (up to 8 hours per session), not Lambda'),
        ('Facts must survive a new session', 'AgentCore Memory or your own database; runtime state is temporary'),
        ('Agent needs your internal APIs as tools', 'AgentCore Gateway exposes them as MCP tools, with Identity for auth'),
    ],
    'quiz': [
        ('What does Converse give you over each provider’s own API?', 'One request and response shape for every Bedrock model, with tools, streaming and guardrails, so switching models is a one-line change.'),
        ('When would you choose retrieve over retrieve_and_generate?', 'When you want your own prompt, re-ranking, grading or agent loop around the chunks. retrieve_and_generate is the fastest path when the built-in chain is good enough.'),
        ('What does a Guardrail not protect you from?', 'Business rules it cannot see, such as whether this user may refund this order. Those stay in your tool checks.'),
        ('Why is AgentCore Runtime session state not enough for memory?', 'Sessions end after 15 minutes idle or 8 hours, and the microVM is wiped. Durable facts go to AgentCore Memory or a database.'),
        ('AgentCore or Bedrock Agents?', 'AgentCore when you write the agent yourself in any framework and want managed hosting and services; Bedrock Agents when a configured, fully managed agent is enough.'),
    ],
    'sources': 'Sources: Amazon Bedrock User Guide (Converse API, tool use, Knowledge Bases, Guardrails, ApplyGuardrail); Amazon Bedrock AgentCore Developer Guide (Runtime, sessions and limits, Memory, Gateway, Identity, Observability); bedrock-agentcore SDK and starter toolkit. Tested offline: every boto3 request was validated against the AWS service definitions with botocore’s Stubber (boto3 1.44), the AgentCore app was run locally with a scripted model (bedrock-agentcore 1.28, starter toolkit 0.3), and the LangChain step used langchain-aws 1.10. Nothing was run against a real AWS account; IDs, prices and limits change, so check the console and the docs.',
}
