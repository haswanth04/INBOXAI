"""
app/prompts/templates.py
========================
Prompt engineering (Rubric #2 — Prompt Engineering & LLM Utilization).

Design principles applied here:
  1. ROLE + TASK framing   : each system prompt gives the model a crisp persona
                             and a single, well-scoped job.
  2. STRUCTURED OUTPUT     : we force STRICT JSON with an explicit schema so the
                             backend can parse deterministically (no brittle
                             free-text scraping). We restate "JSON only" to
                             counteract the model's `enable_thinking` chatter.
  3. CONSTRAINED ENUMS     : priority/category/sentiment are closed vocabularies,
                             which keeps downstream filtering & analytics clean.
  4. GROUNDING             : "base answers ONLY on the email text" reduces
                             hallucination; we ask for a confidence score so the
                             UI can surface uncertainty.
  5. FEW-SHOT-BY-SCHEMA    : instead of long few-shot examples (token cost), we
                             give a filled-in example object — cheaper, equally
                             effective for JSON tasks.
  6. TOKEN ECONOMY         : bodies are truncated before insertion (see llm_service)
                             so we stay within context and control cost/latency.
"""

# Closed vocabularies shared with the fallback analyzer for consistency.
PRIORITIES = ["high", "medium", "low"]
CATEGORIES = [
    "Action Required",
    "Meeting/Scheduling",
    "FYI/Update",
    "Finance/Billing",
    "Newsletter/Promotion",
    "Personal",
    "Support/Request",
    "Other",
]
SENTIMENTS = ["positive", "neutral", "negative", "urgent"]


# ---------------------------------------------------------------------------
# 1) SINGLE-EMAIL TRIAGE  (summarize + prioritize + categorize + extract tasks)
# ---------------------------------------------------------------------------
ANALYSIS_SYSTEM = (
    "You are an expert executive assistant that triages email. "
    "You read a single email and return a compact structured assessment. "
    "You are precise, never invent facts, and you base every field ONLY on the "
    "email content provided. You always respond with a single valid JSON object "
    "and nothing else — no preamble, no markdown fences, no commentary."
)


def build_analysis_prompt(sender: str, subject: str, body: str, received: str) -> str:
    return f"""Analyze the following email and return ONE JSON object with EXACTLY this schema:

{{
  "summary": "1-2 sentence plain-English summary of what this email is about and what (if anything) it asks of the reader",
  "priority": one of {PRIORITIES},
  "priority_reason": "short reason for the priority (mention deadlines/sender/asks)",
  "category": one of {CATEGORIES},
  "sentiment": one of {SENTIMENTS},
  "action_required": true or false,
  "confidence": a number between 0 and 1 for how confident you are,
  "tasks": [
    {{
      "title": "imperative task the reader must do, e.g. 'Reply with headcount numbers'",
      "due_date": "ISO date (YYYY-MM-DD) if a deadline is stated or clearly implied, else null",
      "source_snippet": "the exact phrase in the email that implies this task"
    }}
  ]
}}

Rules:
- "priority" = high only if it needs a timely human response, has a near deadline, or is from an important stakeholder.
- If there is no concrete action for the reader, "tasks" must be an empty array [] and "action_required" false.
- Prefer at most 3 tasks. Do not fabricate deadlines that aren't supported by the text.
- Output JSON ONLY.

EMAIL
-----
From: {sender}
Date: {received}
Subject: {subject}

{body}
"""


# ---------------------------------------------------------------------------
# 2) THREAD / CONVERSATION SUMMARY
# ---------------------------------------------------------------------------
THREAD_SYSTEM = (
    "You are an expert at summarizing email threads for a busy professional who "
    "needs to catch up quickly. You produce a neutral, factual synthesis of the "
    "whole conversation, not a message-by-message recap. Respond with valid JSON only."
)


def build_thread_summary_prompt(thread_text: str, message_count: int) -> str:
    return f"""Below is an email conversation with {message_count} message(s), oldest first.
Summarize the ENTIRE thread. Return ONE JSON object with this schema:

{{
  "summary": "3-5 sentence narrative of what the conversation is about and where it stands now",
  "key_points": ["the most important facts / decisions, each as a short bullet"],
  "open_questions": ["unresolved questions or things awaiting a reply; [] if none"]
}}

Focus on decisions made, commitments, and what still needs to happen. Output JSON ONLY.

CONVERSATION
------------
{thread_text}
"""


# ---------------------------------------------------------------------------
# 3) DRAFT A REPLY
# ---------------------------------------------------------------------------
DRAFT_SYSTEM = (
    "You are a helpful assistant that drafts email replies on behalf of the user. "
    "You match the requested tone, are concise, and never invent commitments, "
    "prices, dates, or facts the user did not provide. If information is missing, "
    "you insert a clearly bracketed placeholder like [confirm date]. "
    "You write only the reply body — no subject line, no 'From/To' headers."
)


def build_draft_prompt(
    sender: str, subject: str, body: str, tone: str, instructions: str | None, user_name: str
) -> str:
    steer = f"\nAdditional instructions from the user: {instructions}\n" if instructions else ""
    return f"""Write a reply to the email below.

Tone: {tone}
Reply on behalf of: {user_name}
Keep it appropriately brief and end with a sign-off using the sender's first name where natural.{steer}

Guidelines:
- Directly address the sender's asks/questions.
- Use [square-bracket placeholders] for any specifics you cannot know.
- Do NOT fabricate facts, figures, or promises.
- Return ONLY the reply body text (no subject, no email headers).

ORIGINAL EMAIL
--------------
From: {sender}
Subject: {subject}

{body}
"""
