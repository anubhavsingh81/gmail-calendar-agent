from pydantic import BaseModel, Field


class EmailSummary (BaseModel):
  """summary representation of a single email """
  sender: str
  subject: str
  message_id: str

"""ListRecentEmailInput describe what gose in - the parementer llm must provide when decribe to call this tools
description=... — this text becomes part of what the LLM sees when deciding how to call this tool. A clear description here directly reduces the chance of the LLM passing a wrong or nonsensical value"""

class ListRecentEmailsInput(BaseModel):
    """Input schema for the list_recent_emails tool."""
    max_results: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of recent emails to fetch, between 1 and 20."
    )


class ReadEmailInput(BaseModel):
    """Input schema for the read_email tool."""
    message_id: str = Field(
        description="The Gmail message ID to read, obtained from list_recent_emails."
    )

class EmailContent(BaseModel):

    """Structured representation of a full email, including body text."""
    sender: str
    subject: str
    body: str
    message_id: str



class CreateDraftReplyInput(BaseModel):
    """Input schema for the create_draft_reply tool."""
    message_id: str = Field(
        description="The Gmail message ID of the original email being replied to."
    )
    reply_body: str = Field(
        description="The plain text body of the reply to draft."
    )

class DraftCreated(BaseModel):
    """Confirmation that a draft was successfully created."""
    draft_id: str
    message_id: str
    to: str
    subject: str


"""@tool(args_schema=ListRecentEmailsInput) — this decorator is what actually turns a plain Python function into something a LangChain agent can discover and call."""
class SendDraftInput(BaseModel):
    """Input schema for the send_draft tool."""
    draft_id: str = Field(
        description="The Gmail draft ID to send, obtained from create_draft_reply."
    )

class DraftSent(BaseModel):
    """Confirmation that a draft was successfully sent."""
    message_id: str
    to: str
    subject: str