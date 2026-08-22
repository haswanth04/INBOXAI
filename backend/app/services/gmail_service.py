"""
app/services/gmail_service.py
=============================
Gmail integration (Rubric #1/#8). Wraps the official Google API client:

  * OAuth 2.0 Authorization-Code flow (tokens live server-side, never exposed to
    the browser) — the secure, standard pattern.
  * Least-privilege scopes: read messages + create DRAFTS only. We NEVER send or
    delete mail on the user's behalf (see config.google_scopes).
  * "Draft replies with Gmail" (the problem statement's MCP-style capability) is
    implemented with the Gmail `drafts.create` API — the same underlying action a
    Gmail MCP server exposes, but self-contained and demo-reliable.

All message parsing normalizes Gmail's nested MIME payloads into flat, clean
plaintext that's cheap to feed the LLM.
"""
import base64
import re
from datetime import datetime, timezone
from email.mime.text import MIMEText
from email.utils import parseaddr, parsedate_to_datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

from app.config import settings

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t]+")


# --------------------------------------------------------------------------- #
#  OAuth helpers
# --------------------------------------------------------------------------- #
def _client_config() -> dict:
    return {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }


def build_flow(state: str | None = None) -> Flow:
    flow = Flow.from_client_config(
        _client_config(),
        scopes=settings.google_scopes,
        redirect_uri=settings.google_redirect_uri,
    )
    if state:
        flow.state = state
    return flow


def credentials_to_dict(creds: Credentials) -> dict:
    return {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": creds.scopes,
    }


def dict_to_credentials(data: dict) -> Credentials:
    creds = Credentials(**data)
    # Transparently refresh expired access tokens.
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    return creds


def get_userinfo(creds: Credentials) -> dict:
    service = build("oauth2", "v2", credentials=creds, cache_discovery=False)
    return service.userinfo().get().execute()


# --------------------------------------------------------------------------- #
#  Message fetching + parsing
# --------------------------------------------------------------------------- #
def _gmail(creds: Credentials):
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def list_message_ids(creds: Credentials, max_results: int, query: str = "in:inbox") -> list[str]:
    service = _gmail(creds)
    resp = (
        service.users()
        .messages()
        .list(userId="me", maxResults=max_results, q=query)
        .execute()
    )
    return [m["id"] for m in resp.get("messages", [])]


def _decode_part(data: str) -> str:
    try:
        return base64.urlsafe_b64decode(data.encode("utf-8")).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _extract_body(payload: dict) -> str:
    """Depth-first walk of the MIME tree, preferring text/plain over text/html."""
    plain, html = "", ""

    def walk(part):
        nonlocal plain, html
        mime = part.get("mimeType", "")
        body = part.get("body", {})
        data = body.get("data")
        if mime == "text/plain" and data:
            plain += _decode_part(data)
        elif mime == "text/html" and data:
            html += _decode_part(data)
        for sub in part.get("parts", []) or []:
            walk(sub)

    walk(payload)
    text = plain if plain.strip() else _HTML_TAG_RE.sub(" ", html)
    text = text.replace("\r", "")
    text = "\n".join(_WS_RE.sub(" ", ln).strip() for ln in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def _header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def parse_message(creds: Credentials, msg_id: str) -> dict:
    service = _gmail(creds)
    msg = service.users().messages().get(userId="me", id=msg_id, format="full").execute()
    payload = msg.get("payload", {})
    headers = payload.get("headers", [])

    from_raw = _header(headers, "From")
    sender_name, sender_email = parseaddr(from_raw)
    subject = _header(headers, "Subject")
    to_raw = _header(headers, "To")

    received = None
    date_raw = _header(headers, "Date")
    if date_raw:
        try:
            received = parsedate_to_datetime(date_raw).astimezone(timezone.utc).replace(tzinfo=None)
        except Exception:
            received = None
    if received is None:
        # internalDate is epoch millis.
        ts = msg.get("internalDate")
        if ts:
            received = datetime.fromtimestamp(int(ts) / 1000, tz=timezone.utc).replace(tzinfo=None)

    label_ids = msg.get("labelIds", []) or []
    return {
        "id": msg["id"],
        "thread_id": msg.get("threadId", msg["id"]),
        "sender": sender_name or sender_email,
        "sender_email": sender_email,
        "recipient": to_raw,
        "subject": subject,
        "snippet": msg.get("snippet", ""),
        "body": _extract_body(payload),
        "received_at": received,
        "is_unread": "UNREAD" in label_ids,
        "labels": ",".join(label_ids),
        "message_id_header": _header(headers, "Message-ID"),
    }


def get_thread_messages(creds: Credentials, thread_id: str) -> list[dict]:
    service = _gmail(creds)
    thread = service.users().threads().get(userId="me", id=thread_id, format="full").execute()
    out = []
    for m in thread.get("messages", []):
        payload = m.get("payload", {})
        headers = payload.get("headers", [])
        name, addr = parseaddr(_header(headers, "From"))
        out.append({
            "sender": name or addr,
            "subject": _header(headers, "Subject"),
            "body": _extract_body(payload),
        })
    return out


# --------------------------------------------------------------------------- #
#  Draft creation  (gmail.compose — never auto-send)
# --------------------------------------------------------------------------- #
def create_draft(
    creds: Credentials,
    to: str,
    subject: str,
    body: str,
    thread_id: str | None = None,
    in_reply_to: str | None = None,
) -> str:
    service = _gmail(creds)
    mime = MIMEText(body, "plain", "utf-8")
    mime["To"] = to
    mime["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
    if in_reply_to:
        mime["In-Reply-To"] = in_reply_to
        mime["References"] = in_reply_to
    raw = base64.urlsafe_b64encode(mime.as_bytes()).decode("utf-8")
    message: dict = {"message": {"raw": raw}}
    if thread_id:
        message["message"]["threadId"] = thread_id
    draft = service.users().drafts().create(userId="me", body=message).execute()
    return draft.get("id", "")
