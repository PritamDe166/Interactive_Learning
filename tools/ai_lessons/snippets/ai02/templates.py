from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate

examples = [
    {"ticket": "I was charged twice this month", "label": "billing"},
    {"ticket": "The app crashes when I log in", "label": "technical"},
]
shot = ChatPromptTemplate.from_messages([("human", "{ticket}"), ("ai", "{label}")])

prompt = ChatPromptTemplate.from_messages([
    ("system", "Classify the ticket as billing, technical, account or other. Reply with the label only."),
    FewShotChatMessagePromptTemplate(examples=examples, example_prompt=shot),   # the few-shot pairs
    ("human", "{ticket}"),
])

messages = prompt.invoke({"ticket": "I can't reset my password"}).to_messages()
for m in messages:
    print(f"{m.type:6} | {m.content}")

# chain = prompt | init_chat_model("anthropic:your-model-name", temperature=0)
# print(chain.invoke({"ticket": "I can't reset my password"}).content)
