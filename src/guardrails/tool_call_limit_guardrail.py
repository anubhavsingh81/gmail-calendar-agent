class ToolCallLimitGuardrail:
    """
    Caps how many LLM<->tool round-trips a single /invoke call can take
    (LangGraph's recursion_limit). Without this, a confused LLM can loop on
    tool calls indefinitely, burning cost and latency with no way for the
    caller to stop it.
    """

    MAX_STEPS = 15
