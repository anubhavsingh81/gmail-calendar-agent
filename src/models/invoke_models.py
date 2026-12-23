from typing import Optional

from pydantic import BaseModel, Field


class InvokeRequest(BaseModel):
    """Input schema for the /invoke endpoint."""
    user_id: str = Field(
        description="Identifies which user's Google account/credentials to act on behalf of."
    )
    message: str = Field(
        description="The user's chat message to the agent."
    )
    thread_id: Optional[str] = Field(
        default=None,
        description=(
            "Conversation to continue. Omit to start a brand new conversation "
            "(a fresh thread_id is generated and returned)."
        ),
    )


class InvokeResponse(BaseModel):
    """Output schema for the /invoke endpoint."""
    thread_id: str = Field(
        description="The conversation this reply belongs to — pass it back on the next call to continue it."
    )
    reply: str = Field(
        description="The agent's reply."
    )
