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
                    'Declares each tool with a name, a description and an input schema',
                    'Runs the tool and returns text or structured results',
                ]),
                ('Client', [
                    'Lists the server’s tools, then calls them by name',
                    'Does not need to know what the tool does inside',
                ]),
            ]),
            ('ul', [
                '**stdio** runs the server as a local process, and talks over its standard input and output. Simple, and only for local use.',
                '**Streamable HTTP** runs the server as a web service, for remote or shared tools. Check the current docs for setup.',
                'Standard input and output belong to the protocol on stdio. Write logs to stderr, not stdout.',
            ]),
        ]),
    ],
    'build_intro': 'Install the packages first: `pip install "mcp" langchain-mcp-adapters`. Create one folder with `orders_server.py` and `client_check.py`. Steps 1 to 4 need no API key; step 5 uses a model.',
    'steps': [
        {
            'title': 'Step 1: A server with one tool',
            'do': 'Create `orders_server.py`. The decorator turns a function into an MCP tool. Its docstring becomes the description the client sees, and its type hints become the input schema.',
            'code': '''from mcp.server.fastmcp import FastMCP

mcp = FastMCP("orders")
ORDERS = {"1042": "shipped, arriving Thursday", "1043": "processing, ships in 2 days"}

@mcp.tool()
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    return ORDERS.get(order_id, f"error: no order with id {order_id}")

if __name__ == "__main__":
    mcp.run()  # stdio transport by default''',
            'expect': 'Nothing is printed. The server is waiting for a client on its standard input. Stop it with Ctrl+C.',
            'checks': [
                'Run `python orders_server.py`, see that it waits, then stop it.',
            ],
        },
        {
            'title': 'Step 2: Call the server with the official client',
            'do': 'Create `client_check.py`. It starts the server as a child process, lists its tools, and calls one. This is the protocol with no framework on top.',
            'code': '''import asyncio, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command=sys.executable, args=["orders_server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])
            result = await session.call_tool("get_order_status", {"order_id": "1042"})
            print("result:", result.content[0].text)

asyncio.run(main())''',
            'expect': '`tools: [\'get_order_status\']` and `result: shipped, arriving Thursday`.',
            'checks': [
                'Call the tool with `"9999"`. Confirm the error text comes back as a normal result, not as an exception.',
                'Print `tools.tools[0].inputSchema`. Find the `order_id` field and check that its type comes from your type hint.',
            ],
        },
        {
            'title': 'Step 3: Use the same server from LangChain',
            'do': 'Use `langchain-mcp-adapters` to turn the server’s tools into LangChain tools. An agent can then bind them to a model like any other tool (AI4).',
            'code': '''import asyncio, sys
from langchain_mcp_adapters.client import MultiServerMCPClient

async def main():
    client = MultiServerMCPClient({
        "orders": {"command": sys.executable, "args": ["orders_server.py"], "transport": "stdio"},
    })
    tools = await client.get_tools()
    print("tools:", [t.name for t in tools])
    print("call:", await tools[0].ainvoke({"order_id": "1042"}))

asyncio.run(main())''',
            'expect': 'The tool name, then the call result. The adapter returns the content as a list of blocks, so the text sits inside the first block.',
            'checks': [
                'Print the `description` of the tool, and confirm it matches the docstring in step 1.',
                'Explain what the adapter does that the raw client in step 2 did not: it converts the tools into the form a LangChain agent expects.',
            ],
        },
        {
            'title': 'Step 4: Add a second tool that validates input',
            'do': 'Add a tool that checks its input before it touches any data. The server is the right place for that check, because every client gets it.',
            'code': '''@mcp.tool()
def cancel_order(order_id: str) -> str:
    """Cancel a customer order if it has not shipped yet. Use only with a numeric order ID."""
    if not order_id.isdigit():
        return "error: order IDs are numbers, for example 1042"
    status = ORDERS.get(order_id)
    if status is None:
        return f"error: no order with id {order_id}"
    if status.startswith("shipped"):
        return "error: this order has already shipped and cannot be cancelled"
    return f"order {order_id} cancelled"''',
            'expect': 'After adding this to `orders_server.py`, `tools` lists two names. Calling `cancel_order` with `1043` cancels it; with `1042` it refuses, because it shipped.',
            'checks': [
                'Call `cancel_order` with `"abc"`. Confirm the server refuses it before any lookup.',
                'Write the description so a model would use this tool only when the user really wants a cancellation. Explain why the description is part of the safety.',
            ],
        },
        {
            'title': 'Step 5: Let a model choose the tools',
            'do': 'Bind the adapter’s tools to a model and ask a question that needs one. This needs an API key and a model name from your provider’s list. Install the provider package, such as `langchain-anthropic`, and set the key.',
            'code': '''import asyncio, sys
from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient

async def main():
    client = MultiServerMCPClient({
        "orders": {"command": sys.executable, "args": ["orders_server.py"], "transport": "stdio"},
    })
    tools = await client.get_tools()
    model = init_chat_model("anthropic:your-model-name", temperature=0).bind_tools(tools)
    reply = await model.ainvoke("Where is order 1042?")
    print(reply.tool_calls)

asyncio.run(main())''',
            'expect': 'A tool call naming `get_order_status` with `order_id` set to 1042. The model asked; the server ran the tool.',
            'checks': [
                'Ask a question no tool can answer. Confirm the model answers in text, with no tool call.',
            ],
        },
        {
            'title': 'Step 6: Break it: print to standard output',
            'do': 'Add a debugging print inside a tool, and run the client again. Read the result, then decide where logs should go.',
            'code': '''@mcp.tool()
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    print("debug: looking up", order_id)     # on stdio, this goes into the protocol stream
    return ORDERS.get(order_id, f"error: no order with id {order_id}")''',
            'expect': 'In the version tested for this lesson, the client still got the right result, which hides the problem. The print shares the stream the protocol uses, so it can corrupt messages in other clients or versions.',
            'checks': [
                'Change the print to `print(..., file=sys.stderr)` (import `sys`), and confirm the logs still appear without touching the protocol stream.',
                'Explain why a silent problem is worse than a crash in a protocol like this.',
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
    'sources': 'Sources: the Model Context Protocol specification and the official Python SDK (FastMCP, stdio client); the langchain-mcp-adapters package. Versions tested: mcp 1.30 and langchain-mcp-adapters 0.3. Check current package versions before you install. Community guides warn that the MCP Python SDK v2 may change the import path for FastMCP, so confirm the version you install matches the import.',
}
