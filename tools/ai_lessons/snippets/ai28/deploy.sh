pip install bedrock-agentcore bedrock-agentcore-starter-toolkit langchain langchain-aws
echo "bedrock-agentcore
langchain
langchain-aws" > requirements.txt

python agent.py                                            # 1. run it locally on port 8080
curl -X POST localhost:8080/invocations -H "Content-Type: application/json" \
     -d '{"prompt": "Where is order 1042?"}'

agentcore configure -e agent.py                            # 2. once: name, IAM role, ECR repository
agentcore deploy                                           # 3. build in CodeBuild, deploy to the runtime
agentcore invoke '{"prompt": "Where is order 1042?"}'     # 4. call the deployed agent
agentcore destroy                                          # 5. remove it when you are done
