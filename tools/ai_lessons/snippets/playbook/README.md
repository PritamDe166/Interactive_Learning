# Kharcha: the worked example on ai/agent-builder-playbook.html

The code shown on the playbook page, exactly as it was run (Python 3.13, LangChain 1.5.2, LangGraph 1.2, Pydantic 2.13).
A scripted model stands in for a real one: copy `tools/ai_lessons/workshop/kit/scripted.py` next to these files.

    PYTHONPATH=. python demo_tools.py
    PYTHONPATH=. python demo_v1.py
    PYTHONPATH=. python demo_agent.py
    PYTHONPATH=. python evals/run_evals.py
