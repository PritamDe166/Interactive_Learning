LESSON = {'crumb': 'AI18, Phase 5: Tools & integration, a code guide',
 'summary': 'Build agents in .NET: one IChatClient interface for any provider, tools with automatic function calling, '
            'an agent with Microsoft Agent Framework, tools from any MCP server, and a reply streamed to the browser '
            'as server-sent events.',
 'lede': ['**Microsoft.Extensions.AI** gives .NET one interface, `IChatClient`, for any model provider, plus '
          'middleware such as automatic tool calling.',
          '**Microsoft Agent Framework** (1.0, April 2026) builds agents on top of it: instructions, tools and '
          'sessions. It replaces Semantic Kernel and AutoGen.',
          'The **MCP C# SDK** lets the same agent use tools from any MCP server, including the Python one from AI17.',
          'Steps 1 to 3 run offline with a fake client; steps 4 to 6 use a free local model through Ollama.'],
 'flow_title': 'From model to browser',
 'flow': [('IChatClient', 'The interface your code calls. Ollama, OpenAI or any other provider sits behind it.'),
          ('Streaming to the browser',
           'The endpoint writes each update as a server-sent event and flushes it at once.'),
          ('Tools', 'UseFunctionInvocation runs the tool calls the model asks for and sends the results back.'),
          ('Agent',
           'AsAIAgent wraps the client with instructions, tools and a session that remembers the conversation.'),
          ('MCP tools', 'The MCP C# client lists a server’s tools; they plug into the agent like your own.'),
          ('Browser', 'Reads the events and shows the text as it arrives (Angular, AI27).')],
 'concepts': [('Three layers, one interface',
               [('cols',
                 [('Microsoft.Extensions.AI',
                   ['`IChatClient`: `GetResponseAsync` and `GetStreamingResponseAsync`',
                    '`AIFunctionFactory.Create` turns a C# method into a tool',
                    '`ChatClientBuilder` adds middleware: function invocation, caching, telemetry']),
                  ('Microsoft Agent Framework',
                   ['`AsAIAgent` turns any `IChatClient` into an `AIAgent`',
                    '`AgentSession` keeps one conversation; `RunAsync` takes a message and a session',
                    'Also: workflows, multi-agent orchestration, memory providers'])]),
                ('ul',
                 ['Semantic Kernel and AutoGen are the predecessors. New .NET agent code starts on Agent Framework; '
                  'Microsoft publishes migration guides.',
                  'Keep provider code in one place, behind the interface, so endpoints and agents never name a vendor.',
                  'Server-sent events are one-way, text-based, and supported by browsers without a library.'])])],
 'build_intro': 'Install the .NET SDK (8 or later; 10 is the current long-term release). Steps 1 to 3 need nothing '
                'else. For steps 4 to 6 install Ollama from ollama.com and pull a model that supports tools, for '
                'example `ollama pull qwen3`. Package versions move quickly: if a name below is not found, check the '
                'package page on NuGet.',
 'steps': [{'title': 'Step 1: A fake client behind the interface',
            'do': 'Create a console project, add the package, and write a fake `IChatClient`. It answers with a fixed '
                  'sentence, split into words so streaming has something to stream. Keep it in its own file, so the '
                  'top-level statements in `Program.cs` come first.',
            'code': 'dotnet new console -n AiProbe\n'
                    'cd AiProbe\n'
                    'dotnet add package Microsoft.Extensions.AI --version "9.*"\n'
                    '\n'
                    '// FakeChat.cs\n'
                    'using Microsoft.Extensions.AI;\n'
                    '\n'
                    'sealed class FakeChat : IChatClient\n'
                    '{\n'
                    '    public ChatClientMetadata Metadata => new("fake");\n'
                    '    public Task<ChatResponse> GetResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? '
                    'options = null, CancellationToken cancellationToken = default)\n'
                    '        => Task.FromResult(new ChatResponse(new ChatMessage(ChatRole.Assistant, "Refunds take 5 '
                    'business days.")));\n'
                    '    public async IAsyncEnumerable<ChatResponseUpdate> '
                    'GetStreamingResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null, '
                    '[System.Runtime.CompilerServices.EnumeratorCancellation] CancellationToken cancellationToken = '
                    'default)\n'
                    '    {\n'
                    '        foreach (var word in "Refunds take 5 business days.".Split(\' \'))\n'
                    '        {\n'
                    '            yield return new ChatResponseUpdate(ChatRole.Assistant, word + " ");\n'
                    '            await Task.Delay(10, cancellationToken);\n'
                    '        }\n'
                    '    }\n'
                    '    public object? GetService(Type serviceType, object? serviceKey = null) => null;\n'
                    '    public void Dispose() { }\n'
                    '}\n'
                    '\n'
                    '// Program.cs\n'
                    'using Microsoft.Extensions.AI;\n'
                    '\n'
                    'IChatClient client = new FakeChat();\n'
                    'var messages = new List<ChatMessage> { new(ChatRole.User, "How long do refunds take?") };\n'
                    'var reply = await client.GetResponseAsync(messages);\n'
                    'Console.WriteLine("full: " + reply.Text);\n'
                    'await foreach (var update in client.GetStreamingResponseAsync(messages))\n'
                    '    Console.Write(update.Text);\n'
                    'Console.WriteLine();',
            'expect': 'A line starting `full:` with the whole sentence, then the same sentence streamed word by word '
                      'on the next line.',
            'checks': ['Run `dotnet run`. Explain why the streamed output is the same text as the full reply.',
                       'Change the fake to yield its words with no delay. Confirm the output is identical, and explain '
                       'what the delay was for.']},
           {'title': 'Step 2: Serve the stream as server-sent events',
            'do': 'Create an ASP.NET Core project. Register the fake client, and add a `/chat` endpoint that writes '
                  'each update as an SSE event and flushes it. The `data:` prefix and the blank line after each event '
                  'are what the SSE format requires.',
            'code': 'dotnet new web -n AiServer\n'
                    'cd AiServer\n'
                    'dotnet add package Microsoft.Extensions.AI --version "9.*"\n'
                    '# copy FakeChat.cs from step 1 into this project\n'
                    '\n'
                    '// Program.cs\n'
                    'using Microsoft.Extensions.AI;\n'
                    '\n'
                    'var builder = WebApplication.CreateBuilder(args);\n'
                    'builder.Services.AddSingleton<IChatClient>(new FakeChat());\n'
                    'var app = builder.Build();\n'
                    '\n'
                    'app.MapGet("/chat", async (string q, IChatClient client, HttpContext http, CancellationToken ct) '
                    '=>\n'
                    '{\n'
                    '    http.Response.ContentType = "text/event-stream";\n'
                    '    http.Response.Headers.CacheControl = "no-cache";\n'
                    '    var messages = new[] { new ChatMessage(ChatRole.User, q) };\n'
                    '    await foreach (var update in client.GetStreamingResponseAsync(messages, cancellationToken: '
                    'ct))\n'
                    '    {\n'
                    '        await http.Response.WriteAsync($"data: {update.Text}\\n\\n", ct);\n'
                    '        await http.Response.Body.FlushAsync(ct);\n'
                    '    }\n'
                    '    await http.Response.WriteAsync("data: [DONE]\\n\\n", ct);\n'
                    '});\n'
                    '\n'
                    'app.Run("http://localhost:5199");',
            'expect': 'Run `dotnet run`, then in a second terminal: `curl -N "http://localhost:5199/chat?q=refunds"`. '
                      'You see one `data:` line per word, then `data: [DONE]`. The content type is '
                      '`text/event-stream`.',
            'checks': ['Run the curl command with `-v` and find the Content-Type header. Explain why the browser needs '
                       'it.',
                       'Remove the `FlushAsync` line and run again. Note whether the words still arrive one at a time, '
                       'and what that tells you about buffering.']},
           {'title': 'Step 3: Break it: a missing blank line',
            'do': 'Change the `$"data: {update.Text}\\n\\n"` line so the event ends with a single newline. The SSE '
                  'format ends an event with a blank line. Check how the client reads it.',
            'code': '// inside the loop, replace the write with a single newline\n'
                    'await http.Response.WriteAsync($"data: {update.Text}\\n", ct);',
            'expect': 'curl prints the lines without a break between events. A browser `EventSource` shows nothing at '
                      'all: an event is dispatched only at a blank line, and an unfinished event is thrown away when '
                      'the stream closes.',
            'checks': ['Restore the blank line. Explain why the format uses a blank line rather than a length or a '
                       'counter.']},
           {'title': 'Step 4: Tools with automatic function calling',
            'do': 'Create a console project. Wrap a real client in `ChatClientBuilder(...).UseFunctionInvocation()`: '
                  'when the model asks for a tool, this middleware runs the C# method and sends the result back, the '
                  'same loop you wrote by hand in AI5.',
            'code': 'dotnet new console -n OrdersTools\n'
                    'cd OrdersTools\n'
                    'dotnet add package Microsoft.Extensions.AI\n'
                    'dotnet add package OllamaSharp\n'
                    '\n'
                    '// Program.cs\n'
                    'using System.ComponentModel;\n'
                    'using Microsoft.Extensions.AI;\n'
                    'using OllamaSharp;\n'
                    '\n'
                    'IChatClient client = new ChatClientBuilder(\n'
                    '        new OllamaApiClient(new Uri("http://localhost:11434"), "qwen3"))\n'
                    '    .UseFunctionInvocation()          // runs tool calls and feeds the results back\n'
                    '    .Build();\n'
                    '\n'
                    'var options = new ChatOptions { Tools = [AIFunctionFactory.Create(Orders.GetOrderStatus)] };\n'
                    'var reply = await client.GetResponseAsync("Where is order 1042?", options);\n'
                    'Console.WriteLine(reply.Text);\n'
                    '\n'
                    'static class Orders\n'
                    '{\n'
                    '    [Description("Look up the shipping status of a customer order by its order ID.")]\n'
                    '    public static string GetOrderStatus(string orderId) => orderId switch\n'
                    '    {\n'
                    '        "1042" => "shipped, arriving Thursday",\n'
                    '        "1043" => "processing, ships in 2 days",\n'
                    '        _ => $"error: no order with id {orderId}",\n'
                    '    };\n'
                    '}',
            'expect': 'One sentence saying order 1042 has shipped and arrives Thursday. The model asked for '
                      '`GetOrderStatus`, the middleware ran it, and the model used the result.',
            'checks': ['Remove `.UseFunctionInvocation()` and run again. Read `reply.Messages`: the model asked for '
                       'the tool, but nothing ran it.',
                       'Swap Ollama for another provider (for example the `Microsoft.Extensions.AI.OpenAI` package). '
                       'Only the line that builds the client changes.']},
           {'title': 'Step 5: An agent with Microsoft Agent Framework',
            'do': 'Add the Agent Framework package and turn the client into an agent with instructions and tools. A '
                  'session keeps the conversation, so the second question can say “it”. The agent adds the '
                  'tool-calling loop itself.',
            'code': 'dotnet add package Microsoft.Agents.AI\n'
                    '\n'
                    '// Program.cs (keep the Orders class from step 4)\n'
                    'using Microsoft.Agents.AI;\n'
                    'using Microsoft.Extensions.AI;\n'
                    'using OllamaSharp;\n'
                    '\n'
                    'IChatClient chat = new OllamaApiClient(new Uri("http://localhost:11434"), "qwen3");\n'
                    '\n'
                    'AIAgent agent = chat.AsAIAgent(\n'
                    '    name: "OrdersAgent",\n'
                    '    instructions: "You answer order questions. Use the tools; never guess a status.",\n'
                    '    tools: [AIFunctionFactory.Create(Orders.GetOrderStatus)]);\n'
                    '\n'
                    'AgentSession session = await agent.CreateSessionAsync();\n'
                    'Console.WriteLine(await agent.RunAsync("Where is order 1042?", session));\n'
                    'Console.WriteLine(await agent.RunAsync("When will it arrive?", session));',
            'expect': 'Two answers. The second one knows “it” means order 1042, because both runs share the session.',
            'checks': ['Run the second question without the session. Explain the difference with AI6 (short-term '
                       'memory).',
                       'Map the parts to Python: `AsAIAgent` is `create_agent`, `AgentSession` is a `thread_id` with a '
                       'checkpointer.']},
           {'title': 'Step 6: Tools from an MCP server',
            'do': 'Add the MCP C# SDK and connect to the Python server you built in AI17 over stdio. MCP tools arrive '
                  'as `AIFunction` objects, so they go straight into the agent. The server’s language does not matter.',
            'code': 'dotnet add package ModelContextProtocol\n'
                    '\n'
                    '// Program.cs\n'
                    'using Microsoft.Agents.AI;\n'
                    'using Microsoft.Extensions.AI;\n'
                    'using ModelContextProtocol.Client;\n'
                    'using OllamaSharp;\n'
                    '\n'
                    'var transport = new StdioClientTransport(new StdioClientTransportOptions\n'
                    '{\n'
                    '    Name = "orders",\n'
                    '    Command = "../orders-server/.venv/bin/python",          // the server from AI17\n'
                    '    Arguments = ["../orders-server/orders_server.py"],\n'
                    '});\n'
                    'await using var mcp = await McpClient.CreateAsync(transport);\n'
                    '\n'
                    'IList<McpClientTool> tools = await mcp.ListToolsAsync();\n'
                    'Console.WriteLine("tools: " + string.Join(", ", tools.Select(t => t.Name)));\n'
                    '\n'
                    'IChatClient chat = new OllamaApiClient(new Uri("http://localhost:11434"), "qwen3");\n'
                    'AIAgent agent = chat.AsAIAgent(\n'
                    '    instructions: "You answer order questions. Use the tools; never guess a status.",\n'
                    '    tools: [.. tools]);\n'
                    'Console.WriteLine(await agent.RunAsync("Can you cancel order 1043?"));',
            'expect': '`tools: get_order_status, cancel_order`, then an answer that comes from the Python server’s '
                      '`cancel_order` tool.',
            'checks': ['Point the transport at a ready-made server (for example the GitHub one) and list its tools. '
                       'Decide which ones you would allow this agent to call.',
                       'Turn it around: build a C# server with '
                       '`AddMcpServer().WithStdioServerTransport().WithToolsFromAssembly()` and a '
                       '`[McpServerToolType]` class, then call it from the Python client in AI17.']},
           {'title': 'Step 7: Consume it from the browser',
            'do': 'This step is not run here, because no Angular project is part of this lesson. The browser side '
                  'needs one line for a GET stream: `new EventSource(url)`, with a handler that appends each `data` '
                  'event. Angular wraps this in a service in AI27. Test the URL with curl first, as in step 2.',
            'code': None,
            'expect': 'The text appears in the browser word by word. If it does not, check the content type and the '
                      'blank lines first, not the browser.',
            'checks': ['Explain why EventSource only works for GET requests, and how that shapes the endpoint '
                       'design.']}],
 'done': ['Your endpoint depends only on IChatClient, not on a vendor, and streams with correct SSE framing.',
          'You ran tools through UseFunctionInvocation and can say what it does for you.',
          'You built an Agent Framework agent with a session, and gave it tools from an MCP server.',
          'You can map each .NET piece to its Python counterpart from the earlier lessons.'],
 'cheat': [('The reply arrives all at once', 'Use GetStreamingResponseAsync and flush after each write'),
           ('The browser shows nothing until the end',
            'Check the content type is text/event-stream, and each event ends with a blank line'),
           ('The events run together', 'The blank line after each event is missing'),
           ('The endpoint names a vendor', 'Move the provider behind IChatClient, and register it once in the builder'),
           ('The key appears in the repository',
            'Move it to configuration or user secrets, and add the file to .gitignore'),
           ('The model asks for a tool but nothing happens',
            'Add .UseFunctionInvocation() to the client, or use an Agent Framework agent, which adds it'),
           ('The agent forgets the previous question', 'Pass the same AgentSession to every RunAsync call'),
           ('You need a tool another team wrote',
            'Connect to their MCP server with McpClient; its tools are AIFunctions'),
           ('Old samples use Semantic Kernel',
            'New code: Microsoft Agent Framework. The concepts map across; check the migration guide')],
 'quiz': [('What does IChatClient let your endpoint avoid knowing?',
           'The vendor and its SDK. The endpoint calls the interface, so a provider change does not touch it.'),
          ('Why flush after each event?',
           'Without a flush the server may hold the bytes in a buffer, so the user sees nothing until the buffer fills '
           'or the reply ends.'),
          ('What ends an SSE event?',
           'A blank line after the data. Without it, the client keeps reading the same event.'),
          ('Why is the streaming path separate from GetResponseAsync?',
           'Streaming delivers the first words early, which makes a chat feel responsive. The full-response call is '
           'simpler when nothing needs to be shown early.'),
          ('What does UseFunctionInvocation add to an IChatClient?',
           'The tool loop: it runs the tools the model asks for and sends the results back until the model answers.'),
          ('What does an AgentSession hold?',
           'One conversation, so later questions can refer to earlier ones. Without it each run starts fresh.')],
 'sources': 'Sources: Microsoft Learn, Microsoft.Extensions.AI (IChatClient, tool calling with OllamaSharp); Microsoft '
            'Agent Framework 1.0 documentation (AsAIAgent, sessions); MCP C# SDK getting-started guide. Steps 1 to 3 '
            'use only the Microsoft.Extensions.AI abstractions. The C# was written against these documents and not '
            'compiled for this page: check names against the package versions you install.'}
