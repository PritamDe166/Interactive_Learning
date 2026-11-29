LESSON = {
    'crumb': 'AI27, Phase 8: Build, a capstone project',
    'summary': 'Build a portfolio assistant in .NET: an ASP.NET Core API that streams a model answer over an IChatClient, one MCP tool, an Angular chat screen, and deployment to AWS. Each milestone has a check you can run.',
    'lede': [
        'The second capstone shows the same skills in the stack many teams use: .NET on the server, Angular in the browser, AWS to run it.',
        'You will build it in four milestones. The first is tested in this roadmap (AI18). The others name what to verify, because they depend on your accounts and tools.',
        'Each milestone ends with a check. Do not move on until it passes.',
    ],
    'flow_title': 'The portfolio assistant, in four milestones',
    'flow': [
        ('M1: Stream', 'ASP.NET Core endpoint over IChatClient, streaming as SSE (AI18).'),
        ('M2: Tool', 'One MCP tool the assistant can call (AI17).'),
        ('M3: Chat screen', 'Angular page that shows the stream as it arrives (AI18, AI22).'),
        ('M4: Deploy', 'Container on AWS, secrets in the store, health check (AI24).'),
    ],
    'concepts': [
        ('What to build, and what to show', [
            ('cols', [
                ('Must have', [
                    'A chat that streams the answer word by word',
                    'A provider behind IChatClient, swappable without changing the endpoint',
                    'One tool, with validation in the server',
                ]),
                ('Must show', [
                    'A README with the architecture and the run steps',
                    'The checks from each milestone, as tests or scripts',
                    'A short write-up of one trade-off you made',
                ]),
                ('Not in scope', [
                    'Accounts, payments, or many users',
                    'Fine-tuning a model',
                ]),
            ]),
            ('p', 'A portfolio piece is judged on what runs and how you explain it. Keep it small, working, and documented.'),
        ]),
    ],
    'build_intro': 'Install the .NET SDK (8 or 9). Create the solution with `dotnet new web -n PortfolioApi`. Milestone 1 is verified in this roadmap, and its code is below. Milestones 2 to 4 name what to verify: their packages and services change, so check the current docs and run the check before you rely on them.',
    'steps': [
        {
            'title': 'M1: Stream from ASP.NET Core',
            'do': 'Add `Microsoft.Extensions.AI` (version 9), copy the fake client from AI18 into `FakeChat.cs`, and register it. Then serve the stream at `/chat` as server-sent events. This exact code was built and called with curl for this roadmap. Replace the fake with a real provider client later, without touching the endpoint.',
            'code': '''using Microsoft.Extensions.AI;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<IChatClient>(new FakeChat());
var app = builder.Build();

app.MapGet("/chat", async (string q, IChatClient client, HttpContext http, CancellationToken ct) =>
{
    http.Response.ContentType = "text/event-stream";
    http.Response.Headers.CacheControl = "no-cache";
    var messages = new[] { new ChatMessage(ChatRole.User, q) };
    await foreach (var update in client.GetStreamingResponseAsync(messages, cancellationToken: ct))
    {
        await http.Response.WriteAsync($"data: {update.Text}\\n\\n", ct);
        await http.Response.Body.FlushAsync(ct);
    }
    await http.Response.WriteAsync("data: [DONE]\\n\\n", ct);
});

app.Run("http://localhost:5199");''',
            'expect': '`curl -N "http://localhost:5199/chat?q=refunds"` prints one `data:` event per word, then `data: [DONE]`. The content type is `text/event-stream`.',
            'checks': [
                'Swap `FakeChat` for a second fake that answers differently. Confirm the endpoint code did not change.',
            ],
        },
        {
            'title': 'M2: One MCP tool',
            'do': 'Expose one tool to the assistant over MCP, as in AI17. Use the official C# MCP SDK for your version of .NET, and validate the tool input in the server. This milestone is not tested in this roadmap: check the current MCP C# SDK docs for the package and the attribute names before you write the code.',
            'code': None,
            'expect': 'The MCP client lists your tool, and calling it with a bad argument returns an error message from the server, not an exception that crashes it.',
            'checks': [
                'Call the tool with a valid argument and an invalid one, using a client you write or an MCP inspector. Record both results in the README.',
            ],
        },
        {
            'title': 'M3: Angular chat screen',
            'do': 'Build an Angular page with a text box and a message list. Read the `/chat` stream in the browser and append each event as it arrives. This milestone is not tested in this roadmap, and the browser side depends on your Angular version: check the current docs for reading a streamed response.',
            'code': None,
            'expect': 'You type a question, and the answer appears word by word. If nothing appears until the end, check the content type and the blank line after each event, as in AI18.',
            'checks': [
                'Stop the server in the middle of an answer. Decide what the screen shows, and make it show that, not a frozen half-answer.',
            ],
        },
        {
            'title': 'M4: Deploy to AWS',
            'do': 'Containerise the API as in AI24, store the provider key in AWS Secrets Manager or SSM Parameter Store, and run it on ECS or Lambda, whichever you chose and can justify. This milestone is not tested in this roadmap: it needs an AWS account, and each service has its own setup steps and limits.',
            'code': None,
            'expect': 'A public URL where the chat works, the key is not in the image, and `/health` answers.',
            'checks': [
                'Check the image history for secrets. The count should be zero.',
                'Write one paragraph for the README on what the deployment costs per month at your expected traffic.',
            ],
        },
    ],
    'done': [
        'The streaming endpoint works from curl, and the provider can be swapped behind IChatClient.',
        'Your MCP tool validates its input in the server, and you can show a valid and an invalid call.',
        'The Angular screen shows the answer as it arrives, and handles an interrupted stream.',
        'The deployed service has no secrets in its image, and answers its health check.',
    ],
    'cheat': [
        ('The reply arrives all at once', 'Stream from GetStreamingResponseAsync, and flush after each write'),
        ('The browser shows nothing until the end', 'Check the content type and the blank line after each event'),
        ('The endpoint names a vendor', 'Move the provider behind IChatClient and register it once'),
        ('The deployed service cannot reach the model', 'Check the network rules and the key source for the task or function'),
        ('The portfolio is hard to follow', 'Put the architecture diagram and the run steps at the top of the README'),
    ],
    'quiz': [
        ('Why build the streaming endpoint before the Angular screen?', 'The endpoint is the part the screen depends on. Testing it with curl first shows whether a browser problem is really a server problem.'),
        ('Why validate MCP tool input in the server?', 'Every client that calls the tool gets the check, including ones you did not write.'),
        ('What should an interrupted stream show to the user?', 'A clear message that the answer is incomplete, and a way to retry. A frozen half-answer looks like a finished one.'),
        ('What makes this a portfolio piece rather than a demo?', 'A README that explains the design, checks that run, and a written trade-off with its reason.'),
    ],
    'sources': 'M1 was built and tested with .NET 8 and 9 and curl, using Microsoft.Extensions.AI 9. M2 to M4 are not tested here: check the MCP C# SDK, Angular and AWS documentation for the current versions and steps before you rely on them.',
}
