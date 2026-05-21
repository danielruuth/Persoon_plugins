import os
import re
import datetime
from email.utils import parsedate_to_datetime

import dateparser
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def _get_credentials(config: dict) -> Credentials:
    client_id = config.get("CLIENT_ID") or os.environ.get("GOOGLE_CLIENT_ID", "")
    client_secret = config.get("CLIENT_SECRET") or os.environ.get("GOOGLE_CLIENT_SECRET", "")
    refresh_token = config.get("REFRESH_TOKEN") or os.environ.get("GOOGLE_REFRESH_TOKEN", "")

    if not client_id:
        raise ValueError("CLIENT_ID is not configured")
    if not client_secret:
        raise ValueError("CLIENT_SECRET is not configured")
    if not refresh_token:
        raise ValueError("REFRESH_TOKEN is not configured")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )

    if creds.expired:
        creds.refresh(Request())

    return creds


def _parse_date_expression(text: str) -> dict:
    settings = {
        "PREFER_DATES_FROM": "future",
        "RELATIVE_BASE": datetime.datetime.now(datetime.timezone.utc),
    }

    time_min = None
    time_max = None
    gmail_date_query = ""

    today = datetime.date.today()

    if re.search(r"\byesterday\b", text, re.IGNORECASE):
        d = today - datetime.timedelta(days=1)
        time_min = datetime.datetime.combine(d, datetime.time.min).isoformat() + "Z"
        time_max = datetime.datetime.combine(d, datetime.time.max).isoformat() + "Z"
        gmail_date_query = f"after:{d.strftime('%Y/%m/%d')} before:{(d + datetime.timedelta(days=1)).strftime('%Y/%m/%d')}"
        return {"time_min": time_min, "time_max": time_max, "gmail_date_query": gmail_date_query}

    if re.search(r"\btoday\b", text, re.IGNORECASE):
        d = today
        time_min = datetime.datetime.combine(d, datetime.time.min).isoformat() + "Z"
        time_max = datetime.datetime.combine(d, datetime.time.max).isoformat() + "Z"
        gmail_date_query = f"after:{d.strftime('%Y/%m/%d')}"
        return {"time_min": time_min, "time_max": time_max, "gmail_date_query": gmail_date_query}

    if re.search(r"\btomorrow\b", text, re.IGNORECASE):
        d = today + datetime.timedelta(days=1)
        time_min = datetime.datetime.combine(d, datetime.time.min).isoformat() + "Z"
        time_max = datetime.datetime.combine(d, datetime.time.max).isoformat() + "Z"
        gmail_date_query = f"after:{d.strftime('%Y/%m/%d')} before:{(d + datetime.timedelta(days=1)).strftime('%Y/%m/%d')}"
        return {"time_min": time_min, "time_max": time_max, "gmail_date_query": gmail_date_query}

    m = re.search(r"\b(this|next|last)\s+(week|month|year)\b", text, re.IGNORECASE)
    if m:
        period = m.group(1).lower()
        unit = m.group(2).lower()
        delta_map = {"week": datetime.timedelta(weeks=1), "month": datetime.timedelta(days=30), "year": datetime.timedelta(days=365)}
        delta = delta_map[unit]

        if period == "this":
            start = today
            end = today + delta
        elif period == "next":
            start = today + delta
            end = today + 2 * delta
        elif period == "last":
            start = today - delta
            end = today

        time_min = datetime.datetime.combine(start, datetime.time.min).isoformat() + "Z"
        time_max = datetime.datetime.combine(end, datetime.time.max).isoformat() + "Z"
        gmail_date_query = f"after:{start.strftime('%Y/%m/%d')} before:{end.strftime('%Y/%m/%d')}"
        return {"time_min": time_min, "time_max": time_max, "gmail_date_query": gmail_date_query}

    m = re.search(r"\b(since|after|from)\s+(\w[\w\s,]*\d{4}|\w+)\b", text, re.IGNORECASE)
    if m:
        date_str = m.group(2).strip()
        parsed = dateparser.parse(date_str, settings=settings)
        if parsed:
            d = parsed.date()
            time_min = datetime.datetime.combine(d, datetime.time.min).isoformat() + "Z"
            gmail_date_query = f"after:{d.strftime('%Y/%m/%d')}"
            return {"time_min": time_min, "time_max": None, "gmail_date_query": gmail_date_query}

    m = re.search(r"\b(before|until)\s+(\w[\w\s,]*\d{4}|\w+)\b", text, re.IGNORECASE)
    if m:
        date_str = m.group(2).strip()
        parsed = dateparser.parse(date_str, settings=settings)
        if parsed:
            d = parsed.date()
            time_max = datetime.datetime.combine(d, datetime.time.max).isoformat() + "Z"
            gmail_date_query = f"before:{d.strftime('%Y/%m/%d')}"
            return {"time_min": None, "time_max": time_max, "gmail_date_query": gmail_date_query}

    m = re.search(r"\b(on|in)\s+(\w[\w\s,]*\d{4}|\w+)\b", text, re.IGNORECASE)
    if m:
        date_str = m.group(2).strip()
        parsed = dateparser.parse(date_str, settings=settings)
        if parsed:
            d = parsed.date()
            time_min = datetime.datetime.combine(d, datetime.time.min).isoformat() + "Z"
            time_max = datetime.datetime.combine(d, datetime.time.max).isoformat() + "Z"
            gmail_date_query = f"after:{d.strftime('%Y/%m/%d')} before:{(d + datetime.timedelta(days=1)).strftime('%Y/%m/%d')}"
            return {"time_min": time_min, "time_max": time_max, "gmail_date_query": gmail_date_query}

    return {}


def _parse_gmail_query(query: str) -> str:
    parts = []
    q_lower = query.lower()

    if re.search(r"\bunread\b", q_lower):
        parts.append("is:unread")
    if re.search(r"\bread\s+messages?\b", q_lower) and not re.search(r"\bunread\b", q_lower):
        parts.append("is:read")
    if re.search(r"\bimportant\b", q_lower):
        parts.append("is:important")
    if re.search(r"\bstarred\b", q_lower):
        parts.append("is:starred")
    if re.search(r"\binbox\b", q_lower) or re.search(r"\bin\s+inbox\b", q_lower):
        parts.append("in:inbox")
    if re.search(r"\bsent\b", q_lower) or re.search(r"\bin\s+sent\b", q_lower):
        parts.append("in:sent")
    if re.search(r"\bdraft", q_lower):
        parts.append("in:drafts")
    if re.search(r"\bhas\s*:?\s*attachment", q_lower):
        parts.append("has:attachment")

    m = re.search(r"\bfrom\s*[:\s]+(\S[\w\s.@_-]+?)(?=\s+(to|about|subject|is|has|in|with)\b|$)", query, re.IGNORECASE)
    if m:
        sender = m.group(1).strip().rstrip(",")
        if "@" in sender or " " not in sender:
            parts.append(f"from:{sender}")
        else:
            parts.append(f"from:({sender})")

    m = re.search(r"\bto\s*[:\s]+(\S[\w\s.@_-]+?)(?=\s+(from|about|subject|is|has|in|with)\b|$)", query, re.IGNORECASE)
    if m:
        recipient = m.group(1).strip().rstrip(",")
        if "@" in recipient or " " not in recipient:
            parts.append(f"to:{recipient}")
        else:
            parts.append(f"to:({recipient})")

    m = re.search(r"\bsubject\s*[:\s]+(.+?)(?=\s+(from|to|about|is|has|in|with)\b|$)", query, re.IGNORECASE)
    if m:
        subject = m.group(1).strip().rstrip(",")
        parts.append(f"subject:({subject})")

    date_info = _parse_date_expression(query)
    date_q = date_info.get("gmail_date_query", "")
    if date_q:
        parts.append(date_q)

    cleaned = re.sub(
        r"\b(unread|read|important|starred|inbox|sent|drafts?|has\s+attachment|"
        r"from\s*:?\s*\S[\w\s.@_-]*|to\s*:?\s*\S[\w\s.@_-]*|"
        r"subject\s*:?\s*.+?|"
        r"(today|yesterday|tomorrow|this|next|last)\s*(week|month|year)|"
        r"(since|after|from|before|until|on|in)\s+[\w\s,]*\d{4}|"
        r"\w+\s+ago)\b",
        "", query, flags=re.IGNORECASE
    ).strip()

    free_text = re.sub(r"\s+", " ", cleaned).strip()
    if free_text and free_text.lower() not in ("email", "emails", "mail", "message", "messages", "about"):
        parts.append(f"({free_text})")

    return " ".join(parts)


def _parse_calendar_time_range(query: str) -> dict:
    result = _parse_date_expression(query)
    if result:
        return result

    q_lower = query.lower()
    now = datetime.datetime.now(datetime.timezone.utc)

    if re.search(r"\bupcoming\b", q_lower) or re.search(r"\bnext\s+(events?|appointments?)\b", q_lower):
        return {"time_min": now.isoformat(), "time_max": None}

    return {"time_min": now.isoformat(), "time_max": None}


async def _handle_gmail(creds: Credentials, query: str, max_results: int) -> str:
    service = build("gmail", "v1", credentials=creds)
    gmail_query = _parse_gmail_query(query)

    try:
        results = (
            service.users()
            .messages()
            .list(userId="me", q=gmail_query, maxResults=max_results)
            .execute()
        )
    except Exception as e:
        return f"Failed to search Gmail: {e}"

    messages = results.get("messages", [])
    if not messages:
        return "No emails found matching your query."

    lines = []
    for i, msg in enumerate(messages, 1):
        try:
            details = (
                service.users()
                .messages()
                .get(userId="me", id=msg["id"], format="metadata")
                .execute()
            )
        except Exception:
            lines.append(f"{i}. (could not load message)")
            continue

        headers = {}
        for hdr in details.get("payload", {}).get("headers", []):
            headers[hdr["name"]] = hdr["value"]

        subject = headers.get("Subject", "(no subject)")
        sender = headers.get("From", "(unknown)")
        date_str = headers.get("Date", "")
        snippet = details.get("snippet", "")

        try:
            dt = parsedate_to_datetime(date_str)
            date_fmt = dt.strftime("%b %d, %Y %I:%M %p") if dt else date_str
        except Exception:
            date_fmt = date_str

        lines.append(f"{i}. From: {sender}")
        lines.append(f"   Subject: {subject}")
        lines.append(f"   Date: {date_fmt}")
        lines.append(f"   Snippet: {snippet}")
        lines.append("")

    return "\n".join(lines).strip()


async def _handle_calendar(creds: Credentials, query: str, max_results: int) -> str:
    service = build("calendar", "v3", credentials=creds)
    time_range = _parse_calendar_time_range(query)

    time_min = time_range.get("time_min")
    time_max = time_range.get("time_max")

    params = {
        "calendarId": "primary",
        "maxResults": max_results,
        "singleEvents": True,
        "orderBy": "startTime",
    }
    if time_min:
        params["timeMin"] = time_min
    if time_max:
        params["timeMax"] = time_max

    try:
        events_result = service.events().list(**params).execute()
    except Exception as e:
        return f"Failed to query Calendar: {e}"

    events = events_result.get("items", [])
    if not events:
        return "No events found matching your query."

    lines = []
    for i, event in enumerate(events, 1):
        summary = event.get("summary", "(no title)")
        start = event.get("start", {}).get("dateTime") or event.get("start", {}).get("date", "")
        end = event.get("end", {}).get("dateTime") or event.get("end", {}).get("date", "")

        def _format_dt(s):
            try:
                dt = datetime.datetime.fromisoformat(s)
                return dt.strftime("%b %d, %Y %I:%M %p")
            except Exception:
                return s

        start_fmt = _format_dt(start) if start else ""
        end_fmt = _format_dt(end) if end else ""

        if start_fmt and end_fmt:
            lines.append(f"{i}. {summary} ({start_fmt} — {end_fmt})")
        elif start_fmt:
            lines.append(f"{i}. {summary} ({start_fmt})")
        else:
            lines.append(f"{i}. {summary}")

        description = event.get("description", "")
        if description:
            desc_short = description.strip()[:200]
            lines.append(f"   {desc_short}")

        lines.append("")

    return "\n".join(lines).strip()


async def execute(function_name: str, arguments: dict, config: dict) -> str:
    if function_name != "google_workspace_query":
        return f"Unknown function: {function_name}"

    service = arguments.get("service", "")
    if service not in ("gmail", "calendar"):
        return "Error: 'service' must be 'gmail' or 'calendar'"

    query = arguments.get("query", "").strip()
    if not query:
        return "Error: 'query' is required"

    max_results = arguments.get("max_results", 5)
    if not isinstance(max_results, int) or max_results < 1:
        max_results = 5
    max_results = min(max_results, 20)

    try:
        creds = _get_credentials(config)
    except ValueError as e:
        return f"Error: {e}. Configure CLIENT_ID, CLIENT_SECRET, and REFRESH_TOKEN in the plugin settings."
    except Exception as e:
        return f"Error: Failed to authenticate with Google: {e}"

    if service == "gmail":
        return await _handle_gmail(creds, query, max_results)
    else:
        return await _handle_calendar(creds, query, max_results)
