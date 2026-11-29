LESSON = {
    'crumb': 'AI24, Phase 7: Production & AI system design, a code guide',
    'summary': 'Package the AI22 service in a container, keep secrets out of the image, call a model through Amazon Bedrock, and choose between Lambda and ECS for hosting.',
    'lede': [
        'Your service runs on your laptop. Deploying it means packaging it so it runs the same everywhere, and giving it the secrets it needs at run time only.',
        'Docker builds the package. Bedrock gives you models without managing their servers. Lambda or ECS runs the container.',
        'You will build and run the container locally, check that no secret reached the image, and call Bedrock with a request shape checked offline. The cloud steps need an AWS account, and are marked as such.',
    ],
    'flow_title': 'From code to a running service',
    'flow': [
        ('Image', 'The service, its libraries and its runtime, packaged by a Dockerfile.'),
        ('Config', 'Keys and settings come in at run time, not from the image.'),
        ('Model', 'Bedrock serves the model. Your code calls it with a standard request.'),
        ('Host', 'Lambda for short requests, ECS for long-running services.'),
    ],
    'concepts': [
        ('Image, secrets, model, host', [
            ('cols', [
                ('Image', [
                    'Everything the service needs, nothing it does not',
                    'Built once, run many times, the same on every machine',
                ]),
                ('Secrets', [
                    'Passed at run time, from a secret store in the cloud',
                    'Anything written into the image stays in its history',
                ]),
                ('Host', [
                    'Lambda: pay per request, short calls, scales to zero',
                    'ECS: a long-running service, steady traffic, more control',
                ]),
            ]),
            ('ul', [
                'Bedrock is a managed service: your code calls a model by name, and AWS runs the model. You pay per token.',
                'Check current quotas, regional availability and model access in the AWS console before you design around them.',
            ]),
        ]),
    ('Going further on AWS', [('ul', ['Bedrock Knowledge Bases (managed RAG), Guardrails, and AgentCore (managed hosting, memory, gateway and identity for agents you write yourself) are covered in **AI28: Agents on AWS**.'])]),
    ],
    'build_intro': 'Install Docker Desktop (or another container runtime). Use the service from AI22 in its own folder, with `service.py`, `requirements.txt` and the Dockerfile below. Steps 1, 3 and 5 run locally. Steps 2 and 4 need AWS, and say so.',
    'steps': [
        {
            'title': 'Step 1: Package the service',
            'do': 'Create the Dockerfile next to `service.py` and `requirements.txt`. The base image is small, the dependencies are installed before the code is copied (so rebuilds are fast), and the server listens on all interfaces inside the container.',
            'code': '''FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY service.py .
EXPOSE 8000
CMD ["uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8000"]''',
            'expect': 'Build with `docker build -t ai-service:local .`, run with `docker run -d --rm -p 8000:8000 ai-service:local`, then curl the `/ask` endpoint from AI22. You get the same JSON answer as on your laptop.',
            'checks': [
                'Change one line of `service.py` and rebuild. Confirm the dependency layer is reused, and say why the order of the Dockerfile lines matters.',
            ],
        },
        {
            'title': 'Step 2: Call Bedrock with the Converse request',
            'do': 'Needs an AWS account with model access enabled and credentials set up (for example `aws configure`). Install `boto3`. The Converse call takes a model ID, the messages, and an inference configuration. Replace the model ID with one you have access to in your region. Before you spend anything, the stubbed check below validates the request shape with no network.',
            'code': '''import boto3
from botocore.stub import Stubber

client = boto3.client("bedrock-runtime", region_name="us-east-1")

# offline check of the request shape: no network, no charge
stub = Stubber(client)
stub.add_response("converse", {
    "output": {"message": {"role": "assistant", "content": [{"text": "ok"}]}},
    "stopReason": "end_turn",
    "usage": {"inputTokens": 5, "outputTokens": 1, "totalTokens": 6},
    "metrics": {"latencyMs": 10},
})
stub.activate()
reply = client.converse(
    modelId="your-model-id",
    messages=[{"role": "user", "content": [{"text": "How long do refunds take?"}]}],
    inferenceConfig={"maxTokens": 300},
)
print(reply["output"]["message"]["content"][0]["text"])
stub.deactivate()

# live call (needs credentials and model access): remove the stub lines and run again''',
            'expect': 'The stubbed run prints `ok`, which proves the request shape is valid. The live run, with access, returns a model answer.',
            'checks': [
                'Remove `stub.activate()` and run with no credentials. Read the error: it should be about credentials, not about the request shape.',
                'Look up the current Converse API reference for the response fields you use, and check them against the stubbed response above.',
            ],
        },
        {
            'title': 'Step 3: Keep secrets out of the image',
            'do': 'A secret must come in at run time. Build a deliberately bad image that passes a key as a build argument, then look at its history. The key is there, for anyone who can pull the image.',
            'code': '''docker build -q --build-arg SECRET_KEY=sk-demo-123 -t ai-service:secret -f - . <<'EOF'
FROM python:3.12-slim
ARG SECRET_KEY
ENV ANTHROPIC_API_KEY=$SECRET_KEY
CMD ["true"]
EOF
docker history --no-trunc ai-service:secret | grep -c "sk-demo-123"''',
            'expect': 'A number greater than zero: the value appears in the image history. Build-time values are not secret.',
            'checks': [
                'Fix the image: remove the ARG and ENV, and pass the key at run time with `docker run -e ANTHROPIC_API_KEY=...`. Rebuild and check that the count is zero.',
                'In AWS, name the service that stores secrets for ECS or Lambda, and say how the task reads them at start.',
            ],
        },
        {
            'title': 'Step 4: Add a health endpoint',
            'do': 'Add a `/health` route that answers without calling the model. The host uses it to decide whether the container is alive, and a failing health check is a signal to restart the container.',
            'code': '''@app.get("/health")
async def health():
    return {"status": "ok"}''',
            'expect': 'After rebuilding and running the container, `curl localhost:8000/health` returns `{"status":"ok"}` at once, even if the model were slow.',
            'checks': [
                'Explain why a health check must not call the model. What does the host conclude if it does and the model is slow?',
            ],
        },
        {
            'title': 'Step 5: Break it: a server that listens only inside the container',
            'do': 'Change the host in the CMD to 127.0.0.1, rebuild, and test the published port from your machine. Then explain the result. On Linux, a server bound to 127.0.0.1 inside a container cannot be reached through a published port. On Docker Desktop for Mac, the test in this lesson still answered, so the behaviour depends on the runtime.',
            'code': '''CMD ["uvicorn", "service:app", "--host", "127.0.0.1", "--port", "8000"]''',
            'expect': 'On a Linux host the request fails. On Docker Desktop for Mac, the request may still succeed. Either way, the lesson is the same: bind to 0.0.0.0 in a container, and test from outside it.',
            'checks': [
                'Run the test on whatever runtime you use. Write down what you saw, and what that tells you about testing a container from the host.',
            ],
        },
        {
            'title': 'Step 6: Lambda or ECS',
            'do': 'No code runs here. Choose a host by the shape of the work. Lambda suits short requests with spiky traffic, and it can run a container image. ECS suits a long-running service with steady traffic and needs a load balancer in front. Check the current limits (duration, memory, payload size) in the AWS docs for the option you pick.',
            'code': None,
            'expect': 'A one-paragraph decision you can defend: which host, what traffic you expect, and what limit would make you switch.',
            'checks': [
                'Estimate the monthly cost of your service on each host, using the request volume you expect. Write both numbers down.',
            ],
        },
    ],
    'done': [
        'Your image builds and runs locally, and answers the same way as before.',
        'You have seen that a secret passed at build time is in the image history, and fixed it.',
        'You have a health endpoint that does not call the model.',
        'You can choose between Lambda and ECS, with a reason.',
    ],
    'cheat': [
        ('The image is huge', 'Use a slim base image, install dependencies in their own layer, and do not copy build tools'),
        ('A secret is in the repository or the image', 'Remove it, rotate the key, and move it to a secret store'),
        ('The container is running but unreachable', 'Bind to 0.0.0.0 inside the container, and check the port mapping'),
        ('Bedrock returns an access error', 'Check model access is enabled in the region you call, and that the credentials allow the call'),
        ('The host keeps restarting the container', 'The health check fails or the process exits. Read the container logs first'),
    ],
    'quiz': [
        ('Why must secrets not be passed as build arguments?', 'Build arguments and environment values are recorded in the image history, so anyone who can pull the image can read them.'),
        ('Why install dependencies before copying the code?', 'Docker reuses cached layers. Dependencies change rarely, so putting them first avoids reinstalling them on every code change.'),
        ('What should a health check never do?', 'Call the model. A slow model would make the host think the container is dead, and it would restart a working service.'),
        ('When is Lambda the wrong choice?', 'For long-running work or steady high traffic, where per-request pricing and short time limits make it costly or unsuitable. ECS fits those better.'),
    ],
    'sources': 'Sources: the Docker documentation (build arguments and image history, EXPOSE and port publishing); the Amazon Bedrock Converse API reference; the AWS Lambda and Amazon ECS documentation (limits and pricing change: check them). Tested here: the Dockerfile build and run with Docker 29, the Converse request shape with botocore Stubber. Not tested here: a live Bedrock call and an AWS deployment.',
}
