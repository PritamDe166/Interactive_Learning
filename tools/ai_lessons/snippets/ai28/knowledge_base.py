import boto3

kb = boto3.client("bedrock-agent-runtime", region_name="us-east-1")
KB_ID = "your-knowledge-base-id"                         # created in the console, pointing at an S3 bucket

# Retrieve only: the chunks and their sources, for your own prompt (AI10)
hits = kb.retrieve(knowledgeBaseId=KB_ID,
                   retrievalQuery={"text": "How long do refunds take?"},
                   retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 3}})
for r in hits["retrievalResults"]:
    print(round(r["score"], 2), r["location"]["s3Location"]["uri"], "|", r["content"]["text"][:60])

# Retrieve and generate: Bedrock runs the whole RAG chain and returns citations
answer = kb.retrieve_and_generate(
    input={"text": "How long do refunds take?"},
    retrieveAndGenerateConfiguration={
        "type": "KNOWLEDGE_BASE",
        "knowledgeBaseConfiguration": {"knowledgeBaseId": KB_ID, "modelArn": "your-model-arn"},
    },
)
print(answer["output"]["text"])
for c in answer["citations"]:
    print("cited:", c["retrievedReferences"][0]["location"]["s3Location"]["uri"])
