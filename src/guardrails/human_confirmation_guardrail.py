class HumanConfirmationGuardrail:
    """
    Tools listed here are irreversible or high-impact enough that the agent
    must pause and get explicit human approval before calling them, no
    matter how confident the LLM is. Add a tool name here whenever the agent
    gains another destructive capability (e.g. deleting an email, sending a
    calendar invite) — otherwise it ships unguarded by default.
    """

    DESTRUCTIVE_TOOLS = frozenset({"send_draft"})

    @classmethod
    def requires_confirmation(cls, tool_name: str) -> bool:
        return tool_name in cls.DESTRUCTIVE_TOOLS
