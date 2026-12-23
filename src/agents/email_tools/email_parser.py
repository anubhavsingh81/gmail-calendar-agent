"""Gmail payload parsing shared by the live Gmail tools and the RAG ingestion pipeline."""

import base64
import re

from bs4 import BeautifulSoup


def html_to_text(html: str) -> str:
    """Convert HTML email content into clean, readable plain text."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["style", "script"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)

    # Remove invisible/zero-width Unicode characters commonly used in marketing email padding
    text = re.sub(r"[͏​‌‍﻿]", "", text)
    # Collapse multiple spaces/newlines into single spaces
    text = re.sub(r"\s+", " ", text).strip()

    return text


def extract_email_body(payload: dict) -> str:
    """Extract readable body text from a Gmail message payload, preferring plain text, falling back to HTML."""
    if "parts" in payload:
        plain_text = None
        html_text = None
        for part in payload["parts"]:
            mime_type = part.get("mimeType")
            data = part.get("body", {}).get("data", "")
            if not data:
                continue
            decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
            if mime_type == "text/plain":
                plain_text = decoded
            elif mime_type == "text/html":
                html_text = decoded

        if plain_text:
            return plain_text
        if html_text:
            return html_to_text(html_text)
        return "(no readable body found)"

    mime_type = payload.get("mimeType", "")
    data = payload.get("body", {}).get("data", "")
    if not data:
        return "(empty body)"
    decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
    if mime_type == "text/html":
        return html_to_text(decoded)
    return decoded
