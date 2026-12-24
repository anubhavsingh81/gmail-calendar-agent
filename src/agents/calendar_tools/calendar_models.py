from pydantic import BaseModel, Field


class CalendarEventSummary(BaseModel):
    """Summary representation of a single calendar event."""
    event_id: str
    summary: str
    start: str
    end: str


class ListUpcomingEventsInput(BaseModel):
    """Input schema for the list_upcoming_events tool."""
    max_results: int = Field(
        default=10,
        ge=1,
        le=20,
        description="Number of upcoming events to fetch, between 1 and 20."
    )


class GetEventInput(BaseModel):
    """Input schema for the get_event tool."""
    event_id: str = Field(
        description="The Google Calendar event ID to fetch, obtained from list_upcoming_events."
    )


class CalendarEventDetail(BaseModel):
    """Structured representation of a full calendar event, including description and attendees."""
    event_id: str
    summary: str
    description: str
    location: str
    start: str
    end: str
    organizer: str
    attendees: list[str]
