import functools

import groq
from fastapi import HTTPException

from langgraph.errors import GraphRecursionError

from configurations.logger import AppLogger
from exceptions.custom_exceptions import AuthenticationError, GoogleAPIError, ToolError

logger = AppLogger.get_logger(__name__)


def map_agent_errors(func):
    """
    Wraps a route handler that calls into the agent, translating the domain
    exceptions it can raise into the right HTTP status code. Apply this to
    any route that touches AgentService (or anything else that can raise
    these same exceptions) instead of repeating the except chain per route.
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except HTTPException:
            # Already an intentional, correctly-shaped response — pass it
            # through unchanged instead of letting a broader except below
            # re-wrap it as a misleading status.
            raise
        except GraphRecursionError as e:
            raise HTTPException(
                status_code=422,
                detail=(
                    "The agent couldn't finish this request within its "
                    "tool-call limit. Try breaking it into a simpler request."
                ),
            ) from e
        except AuthenticationError as e:
            raise HTTPException(status_code=401, detail=str(e)) from e
        except GoogleAPIError as e:
            raise HTTPException(status_code=502, detail=str(e)) from e
        except ToolError as e:
            raise HTTPException(status_code=500, detail=str(e)) from e
        except groq.GroqError as e:
            # Covers RateLimitError, APIConnectionError, APITimeoutError,
            # etc. — the LLM provider itself failed, not our code, so this
            # isn't a 500.
            logger.exception(f"Groq API failure in {func.__name__}: {e}")
            raise HTTPException(
                status_code=503,
                detail="The language model provider is temporarily unavailable. Please try again shortly.",
            ) from e
        except Exception as e:
            logger.exception(f"Unhandled error in {func.__name__}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error") from e

    return wrapper
