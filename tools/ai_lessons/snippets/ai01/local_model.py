# once, in a terminal:  ollama pull qwen3      (Ollama serves it at http://localhost:11434)
# then:                 pip install langchain langchain-ollama
from langchain.chat_models import init_chat_model

model = init_chat_model("ollama:qwen3", temperature=0)      # same interface as any hosted model
reply = model.invoke("In one sentence, what is a token?")
print(reply.content)
print(reply.usage_metadata)                                 # tokens are counted locally too
