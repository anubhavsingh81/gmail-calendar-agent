import uuid

from guardrails.tool_call_limit_guardrail import ToolCallLimitGuardrail


class AgentService:
    """
    Runs a single turn of the inbox agent. Knows nothing about HTTP — that's
    the route's job (translating exceptions to status codes). This is where
    "how do you actually invoke the agent graph" logic lives, so routes stay
    thin adapters instead of owning orchestration logic.
    """

    @staticmethod
    def invoke(agent_graph, *, user_id: str, message: str, thread_id: str | None) -> tuple[str, str]:
        # No thread_id means "start a new conversation" — mint one and hand
        # it back, rather than silently reusing user_id as a single
        # ever-growing default thread shared by every context-less call.
        resolved_thread_id = thread_id or str(uuid.uuid4())

        config = {
            "configurable": {
                "thread_id": resolved_thread_id,
                "user_id": user_id,
            },
            "recursion_limit": ToolCallLimitGuardrail.MAX_STEPS,
        }

        result = agent_graph.invoke(
            {"messages": [("user", message)]},
            config=config,
        )

        reply = result["messages"][-1].content

        return resolved_thread_id, reply
