class ConversationHistoryGuardrail:
    """
    Caps how much prior conversation is sent to the LLM on each turn.
    Without this, call_llm resends the ENTIRE thread history every time —
    cost and latency grow unbounded as a thread gets longer, and a long
    enough thread can blow past the model provider's tokens-per-minute
    limit outright.
    """

    MAX_MESSAGES = 12

    @classmethod
    def trim(cls, messages: list) -> list:
        if len(messages) <= cls.MAX_MESSAGES:
            return messages

        start = len(messages) - cls.MAX_MESSAGES

        # Never start the window on a ToolMessage — its originating
        # AIMessage(tool_calls=...) would be cut off, which the LLM
        # provider rejects as a malformed message sequence.
        while start > 0 and messages[start].type == "tool":
            start -= 1

        return messages[start:]
