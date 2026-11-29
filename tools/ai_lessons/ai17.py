LESSON = {
    'crumb': 'AI17, Phase 5: Tools & integration, a code guide',
    'summary': 'Expose your tools through the Model Context Protocol: a server that lists and runs tools, a client that calls them, and an agent that uses them through LangChain.',
    'lede': [
        'MCP is a standard way for a model host to discover tools and call them. A tool written once works in any MCP client.',
        'It separates two roles: a server owns the tools and their data; a client connects, lists the tools, and calls them.',
        'You will build a small server in Python, call it with the official client, then use it from LangChain. Everything runs on your machine.',
    ],
    'flow_title': 'One tool, three layers',
    'flow': [
        ('Server', 'Defines the tool and runs it. Speaks MCP over a transport.'),
        ('Transport', 'The pipe between them: stdio for a local process, HTTP for a remote one.'),
        ('Client', 'Connects, lists the tools, and sends calls.'),
        ('Agent', 'Gets the tools from the client and lets the model choose them.'),
    ],
    'concepts': [
        ('What MCP standardises', [
            ('cols', [
                ('Server', [
                    'Declares **tools** (actions), **resources** (read-only data, by URI) and **prompts** (ready-made templates)',
                    'Runs the tool and returns text or structured results',
                ]),
                ('Client', [
                    'Lists the server’s tools, resources and prompts, then uses them by name',
                    'Does not need to know what the tool does inside',
                ]),
            ]),
            ('ul', [
                '**stdio** runs the server as a local process and talks over its standard input and output. Simple, and only for local use.',
                '**Streamable HTTP** runs the server as a web service at a URL such as `/mcp`, for remote or shared tools. Put authentication in front of it.',
                'Standard input and output belong to the protocol on stdio. Write logs to stderr, never stdout.',
            ]),
        ]),
        ('Servers you can plug in today', [
            ('ul', [
                'Ready-made servers exist for **GitHub** (issues, pull requests), **Slack** (read and post messages), browsers (**Playwright**: open pages, click, read), file systems and databases. Add one to the client config the same way as your own.',
                'Treat a third-party server like any dependency: it runs with your credentials, and its tool descriptions go straight into your model’s context. Install only servers you trust, pin their versions, and give them the least access that works.',
                'Two SDK lines exist. The **MCP Python SDK v2** (July 2026) renamed `FastMCP` to `MCPServer` and replaced the client with one `Client` object. The LangChain adapter still needs v1, so in this lesson the server and the agent live in separate environments, as separate programs usually do.',
            ]),
        ]),
    ],
    'build_intro': 'Make two folders, each with its own virtual environment. `orders-server/`: `python -m venv .venv`, then `.venv/bin/pip install "mcp>=2,<3"` (on Windows `.venv\\Scripts\\pip`). `agent/`: `python -m venv .venv`, then `.venv/bin/pip install langchain langchain-mcp-adapters` (this pulls in MCP SDK v1, which the adapter needs). Steps 1 to 5 and 7 to 8 need no API key; step 6 uses a model.',
    'steps': [
        {
            'title': 'Step 1: A server with one tool',
            'do': 'In `orders-server/`, create `orders_server.py`. The decorator turns a function into an MCP tool. Its docstring becomes the description clients see, and its type hints become the input schema.',
            'code': """from mcp.server import MCPServer

mcp = MCPServer("orders")
ORDERS = {"1042": "shipped, arriving Thursday", "1043": "processing, ships in 2 days"}

@mcp.tool()
def get_order_status(order_id: str) -> str:
    \"\"\"Look up the shipping status of a customer order by its order ID.\"\"\"
    return ORDERS.get(order_id, f"error: no order with id {order_id}")

if __name__ == "__main__":
    mcp.run()  # stdio by default""",
            'expect': 'Nothing is printed. The server is waiting for a client on its standard input. Stop it with Ctrl+C.',
            'checks': [
                'Run `.venv/bin/python orders_server.py`, see that it waits, then stop it.',
                'If you see `No module named \'mcp.server.fastmcp\'` in older examples, that is the v1 import. v2 uses `from mcp.server import MCPServer`.',
            ],
        },
        {
            'title': 'Step 2: Call the server with the official client',
            'do': 'Still in `orders-server/`, create `client_check.py`. The v2 `Client` starts the server as a child process, lists its tools and calls one. This is the protocol with no framework on top.',
            'code': """import sys, anyio
from mcp import Client, StdioServerParameters

async def main():
    server = StdioServerParameters(command=sys.executable, args=["orders_server.py"])
    async with Client(server) as client:
        tools = await client.list_tools()
        print("tools:", [t.name for t in tools.tools])
        result = await client.call_tool("get_order_status", {"order_id": "1042"})
        print("result:", result.content[0].text)

anyio.run(main)""",
            'expect': "`tools: ['get_order_status']` and `result: shipped, arriving Thursday`.",
            'checks': [
                'Call the tool with `"9999"`. Confirm the error text comes back as a normal result, not as an exception.',
                'Print `tools.tools[0].inputSchema`. Find the `order_id` field and check that its type comes from your type hint.',
            ],
        },
        {
            'title': 'Step 3: Add a resource and a prompt',
            'do': 'Tools are actions. A **resource** is read-only data a client can load into context by URI; a **prompt** is a template the server offers. Add both to `orders_server.py`, above the `if __name__` line, then read them from the client.',
            'code': """# orders_server.py
@mcp.resource("orders://policy/refunds")
def refund_policy() -> str:
    \"\"\"The refund policy, as plain text.\"\"\"
    return "Refunds are paid within 5 working days of the return arriving."

@mcp.prompt()
def order_help(order_id: str) -> str:
    \"\"\"A ready-made prompt for asking about one order.\"\"\"
    return f"Check the status of order {order_id} with get_order_status and answer in one sentence."

# client_check.py, inside the async with block
res = await client.read_resource("orders://policy/refunds")
print("resource:", res.contents[0].text)
p = await client.get_prompt("order_help", {"order_id": "1042"})
print("prompt:", p.messages[0].content.text)""",
            'expect': 'The policy text and the filled-in prompt. The client did not run any of your code to get them; it asked the server.',
            'checks': [
                'Decide which fits each case: the current price list (resource), “cancel order 1043” (tool), a standard “summarise this ticket” instruction (prompt).',
            ],
        },
        {
            'title': 'Step 4: Add a second tool that validates input',
            'do': 'Add a tool that checks its input before it touches any data. The server is the right place for that check, because every client gets it.',
            'code': """@mcp.tool()
def cancel_order(order_id: str) -> str:
    \"\"\"Cancel a customer order if it has not shipped yet. Use only with a numeric order ID.\"\"\"
    if not order_id.isdigit():
        return "error: order IDs are numbers, for example 1042"
    status = ORDERS.get(order_id)
    if status is None:
        return f"error: no order with id {order_id}"
    if status.startswith("shipped"):
        return "error: this order has already shipped and cannot be cancelled"
    return f"order {order_id} cancelled\"""",
            'expect': '`list_tools` now shows two names. Calling `cancel_order` with `1043` cancels it; with `1042` it refuses, because it shipped.',
            'checks': [
                'Call `cancel_order` with `"abc"`. Confirm the server refuses it before any lookup.',
                'Write the description so a model would use this tool only when the user really wants a cancellation. Explain why the description is part of the safety.',
            ],
        },
        {
            'title': 'Step 5: Use the same server from LangChain',
            'do': 'In `agent/`, create `mcp_tools.py`. The adapter starts the server with the **server’s own** Python, so each side keeps its own SDK version, then turns the MCP tools into LangChain tools.',
            'code': """import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient

SERVER = {"command": "../orders-server/.venv/bin/python",   # the server's environment
          "args": ["../orders-server/orders_server.py"], "transport": "stdio"}

async def main():
    client = MultiServerMCPClient({"orders": SERVER})
    tools = await client.get_tools()
    print("tools:", [t.name for t in tools])
    print("call:", await tools[0].ainvoke({"order_id": "1042"}))

asyncio.run(main())""",
            'expect': 'The two tool names, then a list with one text block: `shipped, arriving Thursday`. The adapter keeps MCP’s content blocks, so the text sits inside the first block.',
            'checks': [
                'Print `tools[0].description` and confirm it matches the docstring in step 1.',
                'Explain what the adapter adds over the raw client: it converts MCP tools into the form a LangChain agent can bind.',
            ],
        },
        {
            'title': 'Step 6: An agent that uses the MCP tools',
            'do': 'Hand the tools to `create_agent` (AI5). The model chooses; the server runs. Install your provider package (for example `langchain-anthropic`), set its key, and put a model name from your provider’s list in place of `your-model-name`.',
            'code': """import asyncio
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from mcp_tools import SERVER

async def main():
    tools = await MultiServerMCPClient({"orders": SERVER}).get_tools()
    agent = create_agent(
        model="anthropic:your-model-name",
        tools=tools,
        system_prompt="You answer order questions. Use the tools; never guess a status.",
    )
    result = await agent.ainvoke({"messages": [{"role": "user", "content": "Where is order 1042?"}]})
    for m in result["messages"]:
        print(type(m).__name__, "|", m.content)

asyncio.run(main())""",
            'expect': 'Four messages: your question, the model’s tool call, the tool result from the server, and the final answer that uses it.',
            'checks': [
                'Ask “Cancel order 1042.” Confirm the model calls `cancel_order` and passes the server’s refusal on to you.',
                'No key yet? Replace the model with the scripted model from the workshop (`ScriptedModel`) and script the two replies.',
            ],
        },
        {
            'title': 'Step 7: Serve it over streamable HTTP',
            'do': 'Run the same server as a web service, then point the adapter at its URL. This is how a shared tool server runs for a team.',
            'code': """# orders-server/http_server.py
from orders_server import mcp

if __name__ == "__main__":
    mcp.run("streamable-http")      # serves http://localhost:8000/mcp

# agent/: replace SERVER with
SERVER = {"url": "http://localhost:8000/mcp", "transport": "streamable_http"}""",
            'expect': 'Start `http_server.py` in one terminal. Run step 5 again in another: the same tools, now over HTTP. The server log shows a `POST /mcp` for each request.',
            'checks': [
                'Stop the server and run the client. Read the connection error, so you recognise it later.',
                'List what an HTTP server needs that a stdio one did not: authentication, TLS, rate limits.',
            ],
        },
        {
            'title': 'Step 8: Break it: print to standard output',
            'do': 'Back on stdio, add a debugging print inside a tool, and run `client_check.py` again. Read the error, then decide where logs should go.',
            'code': """@mcp.tool()
def get_order_status(order_id: str) -> str:
    \"\"\"Look up the shipping status of a customer order by its order ID.\"\"\"
    print("debug: looking up", order_id)     # on stdio, this goes into the protocol stream
    return ORDERS.get(order_id, f"error: no order with id {order_id}")""",
            'expect': "The client fails with a validation error: `Invalid JSON ... input_value='debug: looking up 1042'`. The print landed in the stream that carries protocol messages.",
            'checks': [
                'Change the print to `print(..., file=sys.stderr)` (import `sys`), and confirm the client works again while the log still appears.',
            ],
        },
    ],
    'done': [
        'Your server lists its tools and runs them, and the official client calls them.',
        'Your LangChain agent gets the same tools through the adapter.',
        'Input checks live in the server, so every client gets them.',
        'You know to write logs to stderr on a stdio server.',
    ],
    'cheat': [
        ('The client sees no tools', 'The tool is not registered, or the server exited at start. Run the server by itself and read its error'),
        ('The tool is called with the wrong arguments', 'The type hints and the docstring define the schema. Print the input schema from step 2'),
        ('The client hangs on a call', 'The server printed to stdout, or a tool is blocked. Log to stderr, and add timeouts in the tool'),
        ('The model never calls the tool', 'The description is too vague, or the question does not need the tool. Improve the description first'),
        ('The tool does something dangerous', 'Validate inputs in the server, and require confirmation for actions that change data'),
    ],
    'quiz': [
        ('What does the server define, and what does the client do?', 'The server defines and runs the tools. The client connects, lists them, and calls them by name.'),
        ('Why does MCP matter for a team with several agents?', 'A tool written once as an MCP server works in any client that speaks MCP. You do not rewrite it per agent.'),
        ('Why put input validation in the server rather than in the agent?', 'The server is shared by every client. A check there protects all of them, including clients you have not written yet.'),
        ('Why is stdout special on a stdio server?', 'It carries the protocol messages. Anything else written there can corrupt the stream, so logs go to stderr.'),
    ],
    'sources': 'Sources: the Model Context Protocol specification; the official MCP Python SDK v2 documentation and migration guide (MCPServer, Client); the langchain-mcp-adapters package. Versions tested: server mcp 2.3.0; agent langchain 1.5, langchain-mcp-adapters 0.3.2 with mcp 1.30 (the adapter requires mcp below 2). Every step was run, with a scripted model in place of the real one in step 6.',
}
