from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import StructuredTool

from authorization.google_auth import GoogleAuth
from exceptions.custom_exceptions import GoogleAPIError
from agents.calendar_tools.calendar_models import (
    CalendarEventSummary, ListUpcomingEventsInput,
    GetEventInput, CalendarEventDetail,
)
from guardrails.content_safety_guardrail import ContentSafetyGuardrail

import datetime


class CalendarTools:

    def __init__(self):
        pass

    @staticmethod
    def _format_event_time(time_info: dict) -> str:
        """
        Google Calendar represents a timed event as {"dateTime": ...} and an
        all-day event as {"date": ...} — never both. Fall back gracefully if
        the API ever omits both.
        """
        return time_info.get("dateTime") or time_info.get("date") or "(unknown time)"

    def list_upcoming_events(self, max_results: int = 10, *, config: RunnableConfig) -> list[CalendarEventSummary]:
        """
        Fetch the user's upcoming events from their primary Google Calendar, starting from now.
        Returns the title, start time, end time, and event ID for each event.
        Use this whenever the user asks about their schedule, availability, or upcoming events.
        """
        try:
            creds = GoogleAuth().get_google_credentials(config["configurable"]["user_id"])
            service = build("calendar", "v3", credentials=creds)

            now = datetime.datetime.now(datetime.timezone.utc).isoformat()

            results = service.events().list(
                calendarId="primary",
                timeMin=now,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime",
            ).execute()

            events = results.get("items", [])

            summaries: list[CalendarEventSummary] = []
            for event in events:
                summaries.append(CalendarEventSummary(
                    event_id=event["id"],
                    summary=ContentSafetyGuardrail.wrap(event.get("summary", "(no title)")),
                    start=self._format_event_time(event.get("start", {})),
                    end=self._format_event_time(event.get("end", {})),
                ))

            # An empty list return trips a langgraph ToolNode quirk: it checks
            # `all(...)` over the list to decide whether to pass it through as
            # already-formatted message content, and `all()` on an empty list
            # is vacuously True — so [] gets sent to the LLM provider as
            # literal empty content, which some providers (e.g. Groq) reject.
            return summaries or "No upcoming events found on the calendar."

        except HttpError as e:
            raise GoogleAPIError(f"Failed to fetch calendar events: {e}") from e

    def get_event(self, event_id: str, *, config: RunnableConfig) -> CalendarEventDetail:
        """
        Fetch the full details (title, description, location, time, organizer, attendees)
        of a specific calendar event by its event ID.
        Use this when you need more detail than list_upcoming_events provides.
        Requires an event_id — get this first from list_upcoming_events.
        """
        try:
            creds = GoogleAuth().get_google_credentials(config["configurable"]["user_id"])
            service = build("calendar", "v3", credentials=creds)

            event = service.events().get(calendarId="primary", eventId=event_id).execute()

            attendees = [
                attendee.get("email", "(unknown)")
                for attendee in event.get("attendees", [])
            ]

            return CalendarEventDetail(
                event_id=event["id"],
                summary=ContentSafetyGuardrail.wrap(event.get("summary", "(no title)")),
                description=ContentSafetyGuardrail.wrap(event.get("description", "")),
                location=ContentSafetyGuardrail.wrap(event.get("location", "")),
                start=self._format_event_time(event.get("start", {})),
                end=self._format_event_time(event.get("end", {})),
                organizer=event.get("organizer", {}).get("email", "(unknown)"),
                attendees=attendees,
            )

        except HttpError as e:
            raise GoogleAPIError(f"Failed to fetch calendar event: {e}") from e

    def get_tools(self):
        return [
            StructuredTool.from_function(
                func=self.list_upcoming_events,
                name="list_upcoming_events",
                description=(
                    "Fetch the user's upcoming events from their primary Google Calendar. "
                    "Returns the title, start time, end time, and event ID for each event. "
                    "Use this when the user asks about their schedule, availability, or "
                    "upcoming events, or before looking up a specific event's details."
                ),
                args_schema=ListUpcomingEventsInput,
            ),
            StructuredTool.from_function(
                func=self.get_event,
                name="get_event",
                description=(
                    "Read the full details of a specific calendar event using its event ID. "
                    "Returns the title, description, location, time, organizer, and attendees. "
                    "Use this after obtaining a valid event ID from list_upcoming_events."
                ),
                args_schema=GetEventInput,
            ),
        ]
