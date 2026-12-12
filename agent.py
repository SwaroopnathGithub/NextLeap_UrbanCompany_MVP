"""The agent: one Groq call that picks which of the 4 tools to run.

The model never writes the cards itself. It returns a tool name + arguments; Python
runs the tool (passport.py). That keeps outputs in a fixed shape, and lets us measure
"did the agent pick the right tool" (eval_tools.py) for the success metrics.
"""
from __future__ import annotations

import json
import time
from datetime import date

# Tried in order. Tool-choice test 7 Dec 2026: gpt-oss-120b 14/14, gpt-oss-20b 13/14, qwen3.8-27b 10/14.
GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]

TOOLS = [
    {"type": "function", "function": {
        "name": "save_visit",
        "description": ("Save a visit the customer describes to their service passport: who did it, what was done, "
                        "products, what they liked, what to avoid. Use when the customer tells you about a visit "
                        "that happened (past tense), or asks you to remember something about a pro."),
        "parameters": {"type": "object", "properties": {
            "pro_name": {"type": "string", "description": "The professional's name as the customer says it."},
            "service": {"type": "string", "description": "Service done, short, e.g. 'Waxing and threading'."},
            "category": {"type": "string", "enum": ["salon", "cleaning", "other"]},
            "visit_date": {"type": "string", "description": "yyyy-mm-dd. Work it out from words like 'last Saturday'. Empty if unknown."},
            "products": {"type": "array", "items": {"type": "string"}, "description": "Products or tools the customer mentions positively."},
            "likes": {"type": "array", "items": {"type": "string"}, "description": "What the customer liked, in their words, short."},
            "avoid": {"type": "array", "items": {"type": "string"}, "description": "Things to avoid next time."},
            "notes": {"type": "string"},
            "usual_gap_weeks": {"type": "integer", "description": "Only if the customer SAYS how often they get this done, in weeks. Never guess."},
        }, "required": ["pro_name", "service", "category"]}}},
    {"type": "function", "function": {
        "name": "make_previsit_brief",
        "description": ("Write a short note the customer can paste into the booking notes or show the pro, so the "
                        "visit goes the way they like. Use when they are about to book or a pro is coming."),
        "parameters": {"type": "object", "properties": {
            "pro_name": {"type": "string", "description": "Which saved pro this is about, if known."},
            "service": {"type": "string"},
            "for_new_pro": {"type": "boolean", "description": "True if a different professional will come."},
        }, "required": []}}},
    {"type": "function", "function": {
        "name": "plan_next_visit",
        "description": ("Work out when the customer is next due for a service they already get, using ONLY the gap "
                        "they told you, and offer a calendar reminder. Use for 'when should I book again', "
                        "'remind me', or when they tell you how often they get something done."),
        "parameters": {"type": "object", "properties": {
            "pro_name": {"type": "string"},
            "service": {"type": "string"},
            "usual_gap_weeks": {"type": "integer", "description": "Only if the customer states it now, in weeks."},
        }, "required": []}}},
    {"type": "function", "function": {
        "name": "backup_pro_plan",
        "description": ("Help when the customer's usual pro is not available or they are worried a new pro won't get "
                        "it right: what to ask for, what to check in the first minutes, a brief for the new pro."),
        "parameters": {"type": "object", "properties": {
            "pro_name": {"type": "string", "description": "The usual pro who is unavailable."},
            "service": {"type": "string"},
            "reason": {"type": "string"},
        }, "required": []}}},
]
TOOL_NAMES = [t["function"]["name"] for t in TOOLS]


def recent_days(today: date) -> str:
    from datetime import timedelta
    return "; ".join(f"{(today - timedelta(days=i)).strftime('%a')} {(today - timedelta(days=i)).isoformat()}"
                     + (" (today)" if i == 0 else " (yesterday)" if i == 1 else "") for i in range(14))


def system_prompt(passport_summary: str, today: date) -> str:
    return f"""You are "My trusted pros", a helper inside a home-services app for customers of salon-at-home and home cleaning.
You help a customer get back to a professional they liked, or get the same result from a new one.
Today is {today.isoformat()} ({today.strftime('%A')}).
Calendar for the last 14 days, use it to turn words like "last Sunday" or "yesterday" into a date:
{recent_days(today)}

The customer's saved pros:
{passport_summary}

How to act:
- If one of the 4 tools fits the message, CALL IT. Do not describe what you would do; call the tool.
- Telling you about a visit or a pro's details -> save_visit. Asking when to book again / to be reminded / saying how often -> plan_next_visit.
  About to book or a pro is coming -> make_previsit_brief. Usual pro unavailable or worried about a new pro -> backup_pro_plan.
- A message that only says how often ("every 6 weeks", "monthly") -> plan_next_visit with usual_gap_weeks, never save_visit.
- Questions about when a pro is free: say they can pick a time on that pro's card in the My pros view. Never invent times.
- If nothing fits, reply in at most 2 short sentences and say what you can do.
- You cannot book, cancel, message professionals or the company, or see the customer's account. If asked, say so in one
  sentence and offer the brief or a reminder instead.
- Never suggest a service the customer did not mention. Never mention prices, offers, discounts or memberships.
- Never guess how often someone needs a service. Use only what the customer said.
- Never invent a pro's name, products or preferences. Use only the customer's words or the saved passport.
- Never ask for phone numbers, addresses, or account details."""


def summarize(passport) -> str:
    if not passport.pros:
        return "(none yet)"
    out = []
    for p in passport.pros:
        lv = p.last_visit
        gap = f"every {p.usual_gap_weeks} weeks" if p.usual_gap_weeks else "rhythm unknown"
        out.append(f"- {p.name} ({p.category}): {', '.join(p.services) or 'service unknown'}; "
                   f"last visit {lv.date if lv else 'unknown'}; {gap}")
    return "\n".join(out)


def pick_tool(client, user_text: str, history: list[dict], passport, today: date,
              models=GROQ_MODELS) -> dict:
    """One model call. Returns {"calls": [(name, args)], "text": str, "model": str, "ms": int}.

    Raises RuntimeError if every model fails (rate limit / outage)."""
    import groq as groq_errors

    messages = [{"role": "system", "content": system_prompt(summarize(passport), today)}]
    messages += history[-6:]
    messages.append({"role": "user", "content": user_text})
    last_err = None
    for model in models:
        t0 = time.time()
        try:
            extra = {"reasoning_effort": "low"} if model.startswith("openai/gpt-oss") else {}
            resp = client.chat.completions.create(model=model, messages=messages, tools=TOOLS,
                                                  tool_choice="auto", temperature=0, max_tokens=800, **extra)
            msg = resp.choices[0].message
            calls = []
            for tc in msg.tool_calls or []:
                if tc.function.name in TOOL_NAMES:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    calls.append((tc.function.name, args))
            text = (msg.content or "").strip()
            if calls or text:
                return {"calls": calls, "text": text, "model": model, "ms": int((time.time() - t0) * 1000)}
        except (groq_errors.RateLimitError, groq_errors.APIStatusError, groq_errors.APIConnectionError) as e:
            last_err = e
            continue
    raise RuntimeError(f"All models failed: {last_err}")
