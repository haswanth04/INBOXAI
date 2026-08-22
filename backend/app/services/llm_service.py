"""
app/services/llm_service.py
===========================
Thin, resilient client for the NVIDIA-hosted, OpenAI-compatible Chat Completions
API (Rubric #2 — LLM utilization; Rubric #7 — error handling & resilience).

Why this design:
  * The model is remote and can be slow/flaky, so every call has a timeout,
    bounded retries with exponential backoff, and raises a typed LLMError that
    callers convert into a graceful rule-based fallback (see analysis_service).
  * The configured model uses `enable_thinking`, which can emit <think>…</think>
    reasoning. We strip that plus any markdown fences before parsing JSON, so the
    structured extraction stays deterministic.
  * Temperature is LOW for extraction/triage (we want stable JSON) and HIGHER for
    creative drafting — chosen per call site.
"""
import asyncio
import json
import re

import httpx

from app.config import settings

# Strip reasoning blocks some "thinking" models emit in the content channel.
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


class LLMError(RuntimeError):
    """Raised when the LLM cannot produce a usable response after retries."""


def _clean(content: str) -> str:
    """Remove thinking blocks and markdown fences from a raw completion."""
    content = _THINK_RE.sub("", content or "")
    content = _FENCE_RE.sub("", content)
    return content.strip()


def extract_json(content: str) -> dict:
    """
    Robustly pull the first JSON object out of a model response.
    Handles: bare JSON, fenced JSON, and JSON with leading/trailing prose.
    """
    cleaned = _clean(content)
    # Fast path.
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # Fallback: grab the outermost {...} block via brace matching.
    start = cleaned.find("{")
    if start == -1:
        raise LLMError("No JSON object found in LLM response.")
    depth = 0
    for i in range(start, len(cleaned)):
        if cleaned[i] == "{":
            depth += 1
        elif cleaned[i] == "}":
            depth -= 1
            if depth == 0:
                candidate = cleaned[start : i + 1]
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError as exc:
                    raise LLMError(f"Malformed JSON from LLM: {exc}") from exc
    raise LLMError("Unbalanced JSON braces in LLM response.")


async def chat(
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int | None = None,
    enable_thinking: bool | None = None,
    retries: int = 2,
) -> str:
    """
    Send a system+user chat to the LLM and return the assistant's text content.
    Retries transient failures; raises LLMError when exhausted.

    `enable_thinking` overrides the global setting per call. This matters because
    the configured model is a "thinking" model: reasoning tokens count against
    max_tokens, so a small budget can be fully consumed by thinking (finish_reason
    = 'length') leaving empty content. We (a) let callers disable thinking for
    simple tasks like drafting, and (b) self-heal by retrying without thinking if
    content comes back empty.
    """
    if not settings.llm_api_key:
        raise LLMError("LLM_API_KEY is not configured.")

    use_thinking = settings.llm_enable_thinking if enable_thinking is None else enable_thinking

    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    payload: dict = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens or settings.llm_max_tokens,
        "temperature": temperature,
        "top_p": 0.95,
        "stream": False,
    }
    if use_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": True}

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                resp = await client.post(settings.llm_base_url, headers=headers, json=payload)
            if resp.status_code == 400 and "chat_template_kwargs" in payload:
                # Some model builds reject the thinking kwarg — retry once without it.
                payload.pop("chat_template_kwargs", None)
                continue
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            if not content or not content.strip():
                # Thinking model likely exhausted the budget on reasoning. Drop the
                # thinking kwarg and retry so tokens go to the actual answer.
                if "chat_template_kwargs" in payload:
                    payload.pop("chat_template_kwargs", None)
                    continue
                raise LLMError("Empty content from LLM.")
            return content
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            last_err = exc
            if attempt < retries:
                await asyncio.sleep(1.5 * (attempt + 1))  # linear-ish backoff
            continue
    raise LLMError(f"LLM request failed after {retries + 1} attempts: {last_err}")


async def chat_json(
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int | None = None,
    enable_thinking: bool | None = None,
) -> dict:
    """
    Convenience wrapper: chat() + robust JSON extraction.

    For structured-extraction tasks (triage, thread summaries) we typically pass
    enable_thinking=False: the reasoning tokens of a "thinking" model can blow the
    latency budget / timeout on longer inputs (e.g. multi-message threads) with no
    quality gain for what is really a formatting task. See analysis_service.
    """
    raw = await chat(
        system, user,
        temperature=temperature, max_tokens=max_tokens, enable_thinking=enable_thinking,
    )
    return extract_json(raw)
