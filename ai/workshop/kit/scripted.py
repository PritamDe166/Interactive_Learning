"""A scripted chat model for offline tests: it replies with the next message from a list.

Use it wherever a lesson says init_chat_model(...), so code and tests run with no key:
    model = ScriptedModel(replies=[tool_call("get_order_status", order_id="1042"), "Order 1042 has shipped."])
Each reply is either text or an AIMessage with tool calls (built with tool_call()).
bind_tools() and with_structured_output() are supported, so it drops into create_agent and LangGraph.
"""
from typing import Any
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult


def tool_call(name: str, call_id: str | None = None, **args) -> AIMessage:
    """An AI message asking for one tool call."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id or f"call_{name}"}])


def tool_calls(*calls: tuple[str, dict]) -> AIMessage:
    """An AI message asking for several tool calls at once: tool_calls(("a", {...}), ("b", {...}))."""
    return AIMessage(content="", tool_calls=[{"name": n, "args": a, "id": f"call_{i}_{n}"} for i, (n, a) in enumerate(calls)])


class ScriptedModel(BaseChatModel):
    replies: list[Any]
    seen: list[list] = []      # every message list the model was called with, for assertions
    i: int = 0

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.seen.append(list(messages))
        if self.i >= len(self.replies):
            raise RuntimeError(f"ScriptedModel ran out of replies after {self.i} calls")
        r = self.replies[self.i]
        self.i += 1
        msg = r if isinstance(r, AIMessage) else AIMessage(content=str(r))
        return ChatResult(generations=[ChatGeneration(message=msg)])

    def bind_tools(self, tools, **kwargs):
        return self
