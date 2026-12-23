from typing import Annotated, Optional, TypedDict

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage, AIMessage
from langchain_core.runnables import RunnableConfig

from agents.email_tools.tools import EmailTools
from agents.calendar_tools.tools import CalendarTools
from infrastructure.llm_client import LlmClientProvider
from agents.prompt import SYSTEM_PROMPT
from guardrails.human_confirmation_guardrail import HumanConfirmationGuardrail
from guardrails.conversation_history_guardrail import ConversationHistoryGuardrail

from configurations.logger import AppLogger

logger = AppLogger.get_logger(__name__)


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    # draft_id shown in the most recent send confirmation. Lets route_after_llm
    # tell "this send_draft call was already confirmed" apart from "this is a
    # brand new attempt that still needs confirmation" for the SAME draft.
    pending_send_draft_id: Optional[str]


class InboxAgent:

    def __init__(self, checkpointer=None):
        self.email_tools = EmailTools()
        self.calendar_tools = CalendarTools()
        self.tools = self.email_tools.get_tools() + self.calendar_tools.get_tools()

        self.llm = LlmClientProvider().get_llm()
        self.llm_with_tools = self.llm.bind_tools(self.tools)

        self.tool_node = ToolNode(
            self.tools,
            handle_tool_errors=True,
        )

        # NEW
        self.guardrail = HumanConfirmationGuardrail()

        self.checkpointer = checkpointer

    def call_llm(self, state: AgentState) -> dict:
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            *ConversationHistoryGuardrail.trim(state["messages"]),
        ]

        response = self.llm_with_tools.invoke(messages)

        return {
            "messages": [response]
        }

    def await_confirmation(self, state: AgentState, config: RunnableConfig) -> dict:
        # Look up exactly who/what the pending send_draft call would email,
        # rather than trusting the LLM's own account of the draft it made —
        # this is the guardrail against sending to the wrong recipient.
        tool_call = state["messages"][-1].tool_calls[0]
        draft_id = tool_call["args"].get("draft_id")

        try:
            recipient, subject = self.email_tools.peek_draft(draft_id, config=config)
            confirmation_text = (
                "I'm ready to send this email:\n\n"
                f"**To:** {recipient}\n"
                f"**Subject:** {subject}\n\n"
                "Reply **'Yes, send it'** to confirm, or tell me what to change."
            )
        except Exception as e:
            logger.warning(f"Could not look up draft '{draft_id}' before confirmation: {e}")
            confirmation_text = (
                "I've created the draft, but couldn't verify its recipient just now.\n\n"
                "Please double-check it in Gmail before confirming. If you still want "
                "me to send it, reply with **'Yes, send it'**."
            )

        return {
            "messages": [AIMessage(content=confirmation_text)],
            "pending_send_draft_id": draft_id,
        }

    def route_after_llm(self, state: AgentState):
        last = state["messages"][-1]

        if not getattr(last, "tool_calls", None):
            return END

        tool_call = last.tool_calls[0]
        tool_name = tool_call["name"]

        if self.guardrail.requires_confirmation(tool_name):
            draft_id = tool_call["args"].get("draft_id")

            # Already shown to the user as "I'm ready to send this email:
            # ..." for this exact draft, and they replied to confirm — let
            # it through to actually send instead of asking forever.
            if state.get("pending_send_draft_id") == draft_id:
                return "tools"

            return "await_confirmation"

        return "tools"

    def build_graph(self):
        graph = StateGraph(AgentState)

        graph.add_node("llm", self.call_llm)
        graph.add_node("tools", self.tool_node)
        graph.add_node("await_confirmation", self.await_confirmation)

        graph.set_entry_point("llm")

        graph.add_conditional_edges(
            "llm",
            self.route_after_llm,   # <-- use the guardrail router
        )

        graph.add_edge("tools", "llm")

        # Stop after asking for confirmation.
        # The user will resume the conversation with:
        # "Yes, send it"
        graph.add_edge("await_confirmation", END)

        return graph.compile(
            checkpointer=self.checkpointer
        )