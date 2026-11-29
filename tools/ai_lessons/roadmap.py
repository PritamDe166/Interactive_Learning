"""The AI lessons, in build order, with the roadmap's phases. IDs are stable; AI28 was added later and sits in Phase 7."""

# id: (title, short description, page slug)
TITLES = {
    'AI1': ('How LLMs work', 'Tokens, context window, sampling, model trade-offs', 'llm-fundamentals'),
    'AI2': ('Prompting & structured output', 'System vs user prompts, few-shot, JSON with Pydantic', 'prompting-structured-output'),
    'AI3': ('Calling models in code', 'Provider SDK vs LangChain, streaming, retries, cost', 'calling-models-in-code'),
    'AI4': ('Tools & function calling', 'Tool schemas, @tool, handling tool errors and timeouts', 'tools-function-calling'),
    'AI5': ('The agent loop', 'A hand-rolled ReAct loop, then create_agent; stop conditions', 'agent-loop'),
    'AI6': ('Memory', 'Short-term (trimming, summarising), long-term stores, checkpoints', 'memory'),
    'AI7': ('Context engineering', 'What goes into the window and in what order; token budgets', 'context-engineering'),
    'AI8': ('Embeddings & vector stores', 'Similarity search; pgvector vs Qdrant vs Chroma', 'embeddings-vector-stores'),
    'AI9': ('Ingestion & chunking', 'Loaders, fixed, semantic and hierarchical chunking', 'ingestion-chunking'),
    'AI10': ('Basic RAG chain', 'Retrieve, prompt, answer with citations; failure modes', 'basic-rag-chain'),
    'AI11': ('Advanced retrieval', 'Hybrid search, re-ranking, query rewriting, HyDE', 'advanced-retrieval'),
    'AI12': ('LangGraph basics', 'State, nodes, edges, conditional routing, checkpointers', 'langgraph-basics'),
    'AI13': ('Agent design patterns', 'Router, reflection, plan-and-execute with recovery', 'agent-design-patterns'),
    'AI14': ('Human in the loop', 'Interrupts, approval gates, resuming a paused run', 'human-in-the-loop'),
    'AI15': ('Multi-agent systems', 'Supervisor and workers, handoffs, when not to split', 'multi-agent-systems'),
    'AI16': ('Agentic RAG', 'Retrieve, grade, rewrite, retry as a graph', 'agentic-rag'),
    'AI17': ('MCP', 'Servers, clients, transports, resources and prompts; MCP SDK v2 and LangChain', 'mcp'),
    'AI18': ('AI in .NET', 'Microsoft.Extensions.AI, Agent Framework, MCP C# SDK, streaming to Angular', 'ai-in-dotnet'),
    'AI19': ('Guardrails & security', 'Prompt injection, PII, output validation, tool permissions', 'guardrails-security'),
    'AI20': ('Evaluation', 'Eval datasets, LLM-as-judge, RAG metrics, evals in CI', 'evaluation'),
    'AI21': ('Observability', 'Tracing, cost and latency, token tracking', 'observability'),
    'AI22': ('Serving an AI app', 'Streaming, queues for long jobs, caching, rate limits', 'serving-ai-app'),
    'AI23': ('Cost & latency', 'Model routing, prompt caching, batching, fallbacks', 'cost-latency'),
    'AI24': ('Deploying on AWS', 'Docker, Bedrock, Lambda vs ECS', 'deploying-aws'),
    'AI28': ('Agents on AWS: Bedrock & AgentCore', 'Converse tools, Knowledge Bases, Guardrails, AgentCore Runtime and Memory', 'agents-on-aws'),
    'AI25': ('AI system design interview', 'Design a RAG support bot, end to end', 'ai-system-design-interview'),
    'AI26': ('Capstone 1 (Python)', 'Agentic RAG over your own notes, with evals and tracing', 'capstone-python'),
    'AI27': ('Capstone 2 (portfolio)', 'ASP.NET Core, one MCP tool, Angular streaming chat, AWS', 'capstone-portfolio'),
}

ORDER = [f'AI{n}' for n in range(1, 25)] + ['AI28'] + [f'AI{n}' for n in range(25, 28)]

PHASES = [
    ('Phase 1 · LLM foundations', 'The model you are calling: what it reads, what it returns, and how to call it.', ['AI1', 'AI2', 'AI3']),
    ('Phase 2 · Agents with LangChain', 'Give the model tools and a loop, then manage what it remembers.', ['AI4', 'AI5', 'AI6', 'AI7']),
    ('Phase 3 · RAG', 'Answer from your documents, and know why an answer is wrong when it is.', ['AI8', 'AI9', 'AI10', 'AI11']),
    ('Phase 4 · Orchestration with LangGraph', 'Replace the single loop with a graph you can read, pause, resume and test.', ['AI12', 'AI13', 'AI14', 'AI15', 'AI16']),
    ('Phase 5 · Tools & integration', 'Connect agents to the outside world through a standard protocol.', ['AI17', 'AI18']),
    ('Phase 6 · Safety, evals & observability', 'Know whether the agent is right, and what it cost.', ['AI19', 'AI20', 'AI21']),
    ('Phase 7 · Production & AI system design', 'Serve it, keep it affordable, and explain the design in an interview.', ['AI22', 'AI23', 'AI24', 'AI28', 'AI25']),
    ('Phase 8 · Build', 'Two projects that prove the skills, one in Python and one in .NET.', ['AI26', 'AI27']),
]

# Lessons whose hand-built page stays as it is (not generated).
HANDWRITTEN = {'AI1', 'AI2', 'AI3'}
