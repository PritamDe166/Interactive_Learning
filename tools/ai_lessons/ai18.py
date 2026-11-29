LESSON = {
    'crumb': 'AI18, Phase 5: Tools & integration, a code guide',
    'summary': 'Build a .NET chat backend with Microsoft.Extensions.AI: one IChatClient interface, streamed to the browser as server-sent events, and ready to swap in a real provider.',
    'lede': [
        'Microsoft.Extensions.AI gives .NET one interface, IChatClient, for any model provider. Your code depends on the interface, not the vendor.',
        'Streaming matters for chat: the first words should reach the user before the whole answer exists.',
        'You will build a fake chat client, stream it, serve it from ASP.NET Core as server-sent events, and check it with curl. The steps need only the .NET SDK.',
    ],
    'flow_title': 'From model to browser',
    'flow': [
        ('IChatClient', 'The interface your code calls. Any provider can sit behind it.'),
        ('Streaming updates', 'Small pieces of text, yielded as the model produces them.'),
        ('ASP.NET Core endpoint', 'Writes each piece as an event, and flushes it at once.'),
        ('Browser', 'Reads the events and shows the text as it arrives (Angular, AI27).'),
    ],
    'concepts': [
        ('IChatClient, and why streaming needs its own path', [
            ('cols', [
                ('GetResponseAsync', [
                    'Returns the full answer in one value',
                    'Simple, but the user waits for the whole reply',
                ]),
                ('GetStreamingResponseAsync', [
                    'Yields updates as an IAsyncEnumerable',
                    'Your endpoint writes each one to the response right away',
                ]),
            ]),
            ('ul', [
                'Use the same messages for both. Only the delivery differs.',
                'Keep provider code in one place, behind the interface, so the endpoint never names a vendor.',
                'Server-sent events are one-way, text-based, and supported by browsers without a library.',
            ]),
        ]),
    ],
    'build_intro': 'Install the .NET SDK (version 8 or 9). Each step creates a project with `dotnet new`. No key is needed: the fake client answers offline. The real provider is covered at the end, as a step to take later.',
    'steps': [
        {
            'title': 'Step 1: A fake client behind the interface',
            'do': 'Create a console project, add the package, and write a fake `IChatClient`. It answers with a fixed sentence, split into words so streaming has something to stream. Keep it in its own file, so the top-level statements in `Program.cs` come first.',
            'code': '''dotnet new console -n AiProbe
cd AiProbe
dotnet add package Microsoft.Extensions.AI --version "9.*"

// FakeChat.cs
using Microsoft.Extensions.AI;

sealed class FakeChat : IChatClient
{
    public ChatClientMetadata Metadata => new("fake");
    public Task<ChatResponse> GetResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null, CancellationToken cancellationToken = default)
        => Task.FromResult(new ChatResponse(new ChatMessage(ChatRole.Assistant, "Refunds take 5 business days.")));
    public async IAsyncEnumerable<ChatResponseUpdate> GetStreamingResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null, [System.Runtime.CompilerServices.EnumeratorCancellation] CancellationToken cancellationToken = default)
    {
        foreach (var word in "Refunds take 5 business days.".Split(' '))
        {
            yield return new ChatResponseUpdate(ChatRole.Assistant, word + " ");
            await Task.Delay(10, cancellationToken);
        }
    }
    public object? GetService(Type serviceType, object? serviceKey = null) => null;
    public void Dispose() { }
}

// Program.cs
using Microsoft.Extensions.AI;

IChatClient client = new FakeChat();
var messages = new List<ChatMessage> { new(ChatRole.User, "How long do refunds take?") };
var reply = await client.GetResponseAsync(messages);
Console.WriteLine("full: " + reply.Text);
await foreach (var update in client.GetStreamingResponseAsync(messages))
    Console.Write(update.Text);
Console.WriteLine();''',
            'expect': 'A line starting `full:` with the whole sentence, then the same sentence streamed word by word on the next line.',
            'checks': [
                'Run `dotnet run`. Explain why the streamed output is the same text as the full reply.',
                'Change the fake to yield its words with no delay. Confirm the output is identical, and explain what the delay was for.',
            ],
        },
        {
            'title': 'Step 2: Serve the stream as server-sent events',
            'do': 'Create an ASP.NET Core project. Register the fake client, and add a `/chat` endpoint that writes each update as an SSE event and flushes it. The `data:` prefix and the blank line after each event are what the SSE format requires.',
            'code': '''dotnet new web -n AiServer
cd AiServer
dotnet add package Microsoft.Extensions.AI --version "9.*"
# copy FakeChat.cs from step 1 into this project

// Program.cs
using Microsoft.Extensions.AI;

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
            'expect': 'Run `dotnet run`, then in a second terminal: `curl -N "http://localhost:5199/chat?q=refunds"`. You see one `data:` line per word, then `data: [DONE]`. The content type is `text/event-stream`.',
            'checks': [
                'Run the curl command with `-v` and find the Content-Type header. Explain why the browser needs it.',
                'Remove the `FlushAsync` line and run again. Note whether the words still arrive one at a time, and what that tells you about buffering.',
            ],
        },
        {
            'title': 'Step 3: Break it: a missing blank line',
            'do': 'Change the `$"data: {update.Text}\\n\\n"` line so the event ends with a single newline. The SSE format ends an event with a blank line. Check how the client reads it.',
            'code': '''// inside the loop, replace the write with a single newline
await http.Response.WriteAsync($"data: {update.Text}\\n", ct);''',
            'expect': 'The client receives no separate events: the words run together until the blank line, which never comes. A browser EventSource would show nothing until the stream closes.',
            'checks': [
                'Restore the blank line. Explain why the format uses a blank line rather than a length or a counter.',
            ],
        },
        {
            'title': 'Step 4: Swap in a real provider',
            'do': 'This step is not run here. Replace `FakeChat` with a client for a real provider, using a package from the Microsoft.Extensions.AI family for that provider. Keep the endpoint unchanged: it depends only on `IChatClient`. Set the key in configuration or user secrets, never in the code.',
            'code': None,
            'expect': 'The same endpoint now streams a real model answer. Nothing in the endpoint changed, which is the point of the interface.',
            'checks': [
                'Find the provider package in the NuGet docs for your provider. Note its version, and whether it targets the same Microsoft.Extensions.AI version as your project.',
                'Write down where the API key is read from, and confirm it is not in source control.',
            ],
        },
        {
            'title': 'Step 5: Consume it from the browser',
            'do': 'This step is not run here, because no Angular project is part of this lesson. The browser side needs one line for a GET stream: `new EventSource(url)`, with a handler that appends each `data` event. Angular wraps this in a service in AI27. Test the URL with curl first, as in step 2.',
            'code': None,
            'expect': 'The text appears in the browser word by word. If it does not, check the content type and the blank lines first, not the browser.',
            'checks': [
                'Explain why EventSource only works for GET requests, and how that shapes the endpoint design.',
            ],
        },
    ],
    'done': [
        'Your endpoint depends only on IChatClient, not on a vendor.',
        'You can stream a reply and see each event with curl.',
        'You can explain the SSE format: the data prefix, the blank line, and the content type.',
        'You know which step needs a real key, and where the key should live.',
    ],
    'cheat': [
        ('The reply arrives all at once', 'Use GetStreamingResponseAsync and flush after each write'),
        ('The browser shows nothing until the end', 'Check the content type is text/event-stream, and each event ends with a blank line'),
        ('The events run together', 'The blank line after each event is missing'),
        ('The endpoint names a vendor', 'Move the provider behind IChatClient, and register it once in the builder'),
        ('The key appears in the repository', 'Move it to configuration or user secrets, and add the file to .gitignore'),
    ],
    'quiz': [
        ('What does IChatClient let your endpoint avoid knowing?', 'The vendor and its SDK. The endpoint calls the interface, so a provider change does not touch it.'),
        ('Why flush after each event?', 'Without a flush the server may hold the bytes in a buffer, so the user sees nothing until the buffer fills or the reply ends.'),
        ('What ends an SSE event?', 'A blank line after the data. Without it, the client keeps reading the same event.'),
        ('Why is the streaming path separate from GetResponseAsync?', 'Streaming delivers the first words early, which makes a chat feel responsive. The full-response call is simpler when nothing needs to be shown early.'),
    ],
    'sources': 'Tested in this lesson: Microsoft.Extensions.AI 9.x (IChatClient, ChatMessage, ChatResponseUpdate) and an ASP.NET Core minimal API on .NET 8 and 9, with curl. Not run here: a real provider client and the browser side. Check current package versions before you install.',
}
