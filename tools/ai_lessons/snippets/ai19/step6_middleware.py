import re
from langchain.agents import create_agent
from langchain.agents.middleware import PIIMiddleware

INDIAN_MOBILE = r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}"   # 98450 12345, +91-9845012345

agent = create_agent(
    model="anthropic:your-model-name",
    tools=[],
    system_prompt="You are a support assistant.",
    middleware=[
        PIIMiddleware("email", strategy="redact"),                            # built-in detector
        PIIMiddleware("credit_card", strategy="block"),                       # refuse the request outright
        PIIMiddleware("mobile", detector=INDIAN_MOBILE, strategy="mask"),     # your own pattern
    ],
)

result = agent.invoke({"messages": [{"role": "user",
    "content": "Email me at asha.k@example.test or call +91 98450 12345 about order 1042."}]})
print("the model saw:", result["messages"][0].content)
