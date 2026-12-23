import base64
import re
from email.mime.text import MIMEText

from authorization.google_auth import GoogleAuth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langchain_core.tools import StructuredTool
from infrastructure.gmail_client import GmailClientProvider
from exceptions.custom_exceptions import GoogleAPIError, InvalidToolInputError
from agents.email_tools.email_parser import extract_email_body
from agents.email_tools.email_models import (EmailSummary, ListRecentEmailsInput, ReadEmailInput, EmailContent,
                                CreateDraftReplyInput, DraftCreated, SendDraftInput, DraftSent)
from guardrails.content_safety_guardrail import ContentSafetyGuardrail



class EmailTools:

    def __init__(self):
        pass

    def _is_valid_gmail_id(message_id: str) -> bool:
        """
        Gmail message IDs are hexadecimal strings, typically 10-20 characters.

        This guard exists because the LLM would otherwise invent plausible-looking
        message_ids (e.g. "12345" or "abc123") rather than admitting it had not
        fetched one. Validating the shape turns a silent wrong-email action into a
        loud, correctable tool error.
        """
        return bool(re.fullmatch(r"[0-9a-fA-F]{10,20}", message_id))

    def list_recent_emails(self, max_results: int = 5, *, config: RunnableConfig) -> list[EmailSummary]:
        """
        Fetch the most recent emails from the user's Gmail inbox.
        Returns sender, subject, and message ID for each email.
        Use this whenever the user asks about their recent or unread emails.
        Do not use this for searching specific emails by keyword — that's a separate tool.
        """
        try:
            service = GmailClientProvider.get_client(config["configurable"]["user_id"])

            results = service.users().messages().list(
            userId="me", maxResults=max_results, labelIds=["INBOX"]
             ).execute()
            messages = results.get("messages", [])

            summaries: list[EmailSummary] = []
            for msg in messages:
                msg_data = service.users().messages().get(
                    userId="me", id=msg["id"], format="metadata",
                    metadataHeaders=["Subject", "From"]
                ).execute()
                headers = msg_data["payload"]["headers"]
                subject = next((h["value"] for h in headers if h["name"] == "Subject"), "(no subject)")
                sender = next((h["value"] for h in headers if h["name"] == "From"), "(unknown sender)")

                summaries.append(EmailSummary(
                    sender=ContentSafetyGuardrail.wrap(sender),
                    subject=ContentSafetyGuardrail.wrap(subject),
                    message_id=msg["id"],
                ))

            # An empty list return trips a langgraph ToolNode quirk: it checks
            # `all(...)` over the list to decide whether to pass it through as
            # already-formatted message content, and `all()` on an empty list
            # is vacuously True — so [] gets sent to the LLM provider as
            # literal empty content, which some providers (e.g. Groq) reject.
            return summaries or "No emails found in the inbox."

        except HttpError as e:
            raise GoogleAPIError (f"Failed to fetch emails: {e}") from e


    def read_email(self, message_id: str, *, config: RunnableConfig) -> EmailContent:
        """
        Fetch the full content (sender, subject, and body text) of a specific email by its message ID.
        Use this when you need to read an email's actual content, for example before drafting a reply.
        Requires a message_id — get this first from list_recent_emails.
        """
        try:
            service = GmailClientProvider.get_client(config["configurable"]["user_id"])

            msg_data = service.users().messages().get(
                userId="me", id=message_id, format="full"
            ).execute()

            headers = msg_data["payload"]["headers"]
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "(no subject)")
            sender = next((h["value"] for h in headers if h["name"] == "From"), "(unknown sender)")

            body = extract_email_body(msg_data["payload"])

            return EmailContent(
                sender=ContentSafetyGuardrail.wrap(sender),
                subject=ContentSafetyGuardrail.wrap(subject),
                body=ContentSafetyGuardrail.wrap(body),
                message_id=message_id,
            )

        except HttpError as e:
            raise GoogleAPIError(f"Failed to read email: {e}") from e


    def create_draft_reply(self, message_id: str, reply_body: str, *, config: RunnableConfig) -> DraftCreated:
        """
        Create a draft reply to a specific email, properly threaded under the original conversation.
        Does NOT send the email — only saves it as a draft for human review and approval.
        Requires message_id (from list_recent_emails or read_email) and the reply_body text to send.
        """
        if not EmailTools._is_valid_gmail_id(message_id):
            raise InvalidToolInputError(
                f"Invalid message_id '{message_id}'. This is not a real Gmail message ID. "
                f"You must first call list_recent_emails to get an actual message_id from a real email, "
                f"then use that exact value here. Never guess, invent, or use a placeholder-style string."
            )


        try:
            service = GmailClientProvider.get_client(config["configurable"]["user_id"])

            original = service.users().messages().get(
                userId="me", id=message_id, format="metadata",
                metadataHeaders=["Subject", "From", "Message-ID", "References"]
            ).execute()

            headers = original["payload"]["headers"]
            original_subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
            original_sender = next((h["value"] for h in headers if h["name"] == "From"), "")
            original_message_id_header = next((h["value"] for h in headers if h["name"] == "Message-ID"), "")
            thread_id = original["threadId"]

            reply_subject = original_subject if original_subject.startswith("Re:") else f"Re: {original_subject}"

            message = MIMEText(reply_body)
            message["To"] = original_sender
            message["Subject"] = reply_subject
            message["In-Reply-To"] = original_message_id_header
            message["References"] = original_message_id_header

            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

            draft = service.users().drafts().create(
                userId="me",
                body={
                    "message": {
                        "raw": raw_message,
                        "threadId": thread_id,
                    }
                }
            ).execute()

            return DraftCreated(
                draft_id=draft["id"],
                message_id=message_id,
                to=original_sender,
                subject=reply_subject,
            )

        except HttpError as e:
            raise GoogleAPIError(f"Failed to create draft reply: {e}") from e


    def peek_draft(self, draft_id: str, *, config: RunnableConfig) -> tuple[str, str]:
        """
        Fetch a draft's recipient and subject WITHOUT sending it.

        Not an LLM-facing tool. Used by the human-confirmation guardrail so
        the user is shown exactly who a pending send_draft call would email,
        before they approve it — this is what stops a hijacked or confused
        agent from sending to the wrong person unnoticed.
        """
        try:
            service = GmailClientProvider.get_client(config["configurable"]["user_id"])

            draft = service.users().drafts().get(
                userId="me", id=draft_id, format="metadata"
            ).execute()

            headers = draft["message"]["payload"]["headers"]
            to = next((h["value"] for h in headers if h["name"] == "To"), "(unknown recipient)")
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "(no subject)")

            return to, subject

        except HttpError as e:
            raise GoogleAPIError(f"Failed to look up draft: {e}") from e


    def send_draft(self, draft_id: str, *, config: RunnableConfig) -> DraftSent:
        """
        Send an existing Gmail draft. THIS PERMANENTLY SENDS A REAL EMAIL — this action cannot be undone.
        Only call this tool when the user has given clear, explicit confirmation to send
        (e.g., "yes, send it", "go ahead and send"). Never call this tool proactively or
        as part of the same turn where you created the draft. If you are unsure whether
        the user has confirmed, ask them first instead of calling this tool.
        """
        try:
            service = GmailClientProvider.get_client(config["configurable"]["user_id"])

            sent = service.users().drafts().send(
                userId="me",
                body={"id": draft_id}
            ).execute()

            sent_message_id = sent["id"]

            full_message = service.users().messages().get(
                userId="me", id=sent_message_id, format="metadata",
                metadataHeaders=["Subject", "To"]
            ).execute()

            headers = full_message["payload"]["headers"]
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
            to = next((h["value"] for h in headers if h["name"] == "To"), "")

            return DraftSent(
                message_id=sent_message_id,
                to=to,
                subject=subject,
            )

        except HttpError as e:
            raise GoogleAPIError(f"Failed to send draft: {e}") from e

    def get_tools(self):
        return [
            StructuredTool.from_function(
                func=self.list_recent_emails,
                name="list_recent_emails",
                description=(
                    "Fetch the user's most recent Gmail inbox emails. "
                    "Returns the sender, subject, and Gmail message ID for each email. "
                    "Use this when the user asks about their recent or unread emails, "
                    "or before reading or replying to an email."
                ),
                args_schema=ListRecentEmailsInput,
            ),
            StructuredTool.from_function(
                func=self.read_email,
                name="read_email",
                description=(
                    "Read the full content of a specific Gmail email using its message ID. "
                    "Returns the sender, subject, and body of the email. "
                    "Use this after obtaining a valid message ID from list_recent_emails."
                ),
                args_schema=ReadEmailInput,
            ),
            StructuredTool.from_function(
                func=self.create_draft_reply,
                name="create_draft_reply",
                description=(
                    "Create a Gmail draft reply to an existing email. "
                    "Requires the original email's message ID and the reply body. "
                    "This only creates a draft and does NOT send the email."
                ),
                args_schema=CreateDraftReplyInput,
            ),
            StructuredTool.from_function(
                func=self.send_draft,
                name="send_draft",
                description=(
                    "Send an existing Gmail draft. "
                    "This permanently sends the email and should only be used after "
                    "the user has explicitly confirmed they want to send the draft."
                ),
                args_schema=SendDraftInput,
            ),
        ]