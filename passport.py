"""My trusted pros: the passport data model and the four tools.

Everything here is plain Python with no AI call, so the tools also work from the
buttons on each card when the AI is unavailable. The agent (agent.py) only decides
WHICH tool to run and fills in the arguments from what the customer said.
"""
from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timedelta
from typing import Literal, Optional

from pydantic import BaseModel, Field

Category = Literal["salon", "cleaning", "other"]


class Visit(BaseModel):
    date: str  # ISO yyyy-mm-dd
    service: str
    notes: str = ""


class Pro(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str  # as the customer knows them, e.g. "Priya"
    category: Category = "other"
    services: list[str] = []
    products: list[str] = []  # products or tools the customer liked
    likes: list[str] = []  # what the pro did that the customer liked
    avoid: list[str] = []  # things to avoid
    notes: str = ""
    usual_gap_weeks: Optional[int] = None  # customer's own rhythm, never guessed
    preferred_slot: Optional[str] = None  # "yyyy-mm-dd|3:30 PM" the customer picked; a preference, not a booking
    visits: list[Visit] = []

    @property
    def last_visit(self) -> Optional[Visit]:
        return max(self.visits, key=lambda v: v.date) if self.visits else None


class Passport(BaseModel):
    owner: str = ""
    pros: list[Pro] = []

    def find(self, name: str = "", service: str = "") -> Optional[Pro]:
        """Find a pro by name first, then by service words."""
        n = (name or "").strip().lower()
        if n:
            for p in self.pros:
                if p.name.lower() == n or n in p.name.lower() or p.name.lower() in n:
                    return p
        s = (service or "").strip().lower()
        if s:
            words = {w for w in re.findall(r"[a-z]+", s) if len(w) > 3}
            for p in self.pros:
                hay = " ".join(p.services + [p.category]).lower()
                if s in hay or words & set(re.findall(r"[a-z]+", hay)):
                    return p
        return self.pros[0] if len(self.pros) == 1 else None


# ---------------------------------------------------------------- privacy

PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9](?:[\s-]?\d){9}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PIN = re.compile(r"(?<!\d)[1-9]\d{5}(?!\d)")


def scrub(text: str) -> tuple[str, bool]:
    """Remove phone numbers, emails and PIN codes before anything leaves the app."""
    out = PHONE.sub("[phone removed]", text)
    out = EMAIL.sub("[email removed]", out)
    out = PIN.sub("[pin removed]", out)
    return out, out != text


# ---------------------------------------------------------------- helpers

def _clean_list(xs) -> list[str]:
    if not xs:
        return []
    if isinstance(xs, str):
        xs = re.split(r"[;,\n]", xs)
    return [x.strip() for x in xs if x and str(x).strip()]


def _merge(old: list[str], new) -> list[str]:
    seen = {o.lower() for o in old}
    return old + [n for n in _clean_list(new) if n.lower() not in seen]


def _iso(d: Optional[str], today: date) -> str:
    if not d:
        return today.isoformat()
    try:
        return date.fromisoformat(d[:10]).isoformat()
    except ValueError:
        return today.isoformat()


def _fmt(d: str) -> str:
    return datetime.fromisoformat(d).strftime("%a %d %b %Y")


# ---------------------------------------------------------------- tool 1: passport

def save_visit(pp: Passport, today: date, pro_name: str, service: str, category: str = "other",
               visit_date: str = "", products=None, likes=None, avoid=None, notes: str = "",
               usual_gap_weeks: Optional[int] = None) -> dict:
    """Create or update a pro's card from a visit the customer described."""
    pro_name = (pro_name or "").strip() or "My pro"
    key = pro_name.lower()
    p = next((x for x in pp.pros if x.name.lower() == key), None)
    created = p is None
    if created:
        p = Pro(name=pro_name, category=category if category in ("salon", "cleaning") else "other")
        pp.pros.append(p)
    if service and service.lower() not in [s.lower() for s in p.services]:
        p.services.append(service)
    p.products = _merge(p.products, products)
    p.likes = _merge(p.likes, likes)
    p.avoid = _merge(p.avoid, avoid)
    if notes:
        p.notes = (p.notes + " " + notes).strip() if p.notes else notes
    if usual_gap_weeks:
        p.usual_gap_weeks = int(usual_gap_weeks)
    p.visits.append(Visit(date=_iso(visit_date, today), service=service or "visit", notes=notes or ""))
    return {"tool": "save_visit", "pro_id": p.id, "created": created,
            "needs_gap": p.usual_gap_weeks is None}


def set_gap(pp: Passport, pro_name: str, usual_gap_weeks: int) -> Optional[Pro]:
    p = pp.find(pro_name)
    if p:
        p.usual_gap_weeks = int(usual_gap_weeks)
    return p


# ---------------------------------------------------------------- tool 2: pre-visit brief

def previsit_brief(p: Pro, service: str = "", for_new_pro: bool = False) -> str:
    service = service or (p.last_visit.service if p.last_visit else (p.services[0] if p.services else "the service"))
    lines = [f"Hi! Booking for: {service}."]
    if for_new_pro:
        lines.append(f"My usual professional ({p.name}) isn't available, so here is what works for me:")
    else:
        lines.append(f"Same as my last visit with {p.name}, please:")
    if p.likes:
        lines.append("- What I like: " + "; ".join(p.likes))
    if p.products:
        lines.append("- Products that suit me: " + ", ".join(p.products))
    if p.avoid:
        lines.append("- Please avoid: " + "; ".join(p.avoid))
    if p.notes:
        lines.append("- Note: " + p.notes)
    if p.preferred_slot and not for_new_pro:
        lines.append("- Preferred time: " + slot_label(p.preferred_slot))
    if len(lines) == 2:
        lines.append("- (Add what you liked last time to your passport and this brief fills itself.)")
    lines.append("Thank you!")
    return "\n".join(lines)


def slot_label(slot: str) -> str:
    d, t = slot.split("|")
    return f"{datetime.fromisoformat(d).strftime('%a %d %b')}, {t}"


def slot_ics(p: Pro, slot: str, brief: str) -> str:
    """Calendar entry at the picked time. It is a plan, not a booking: the customer still books it."""
    d, t = slot.split("|")
    start = datetime.strptime(f"{d} {t}", "%Y-%m-%d %I:%M %p")
    end = start + timedelta(minutes=90)
    service = p.services[-1] if p.services else "visit"

    def esc(x: str) -> str:
        return x.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//My trusted pros//prototype//EN",
        "BEGIN:VEVENT", f"UID:{p.id}-{start.strftime('%Y%m%dT%H%M')}@my-trusted-pros", f"DTSTAMP:{stamp}",
        f"DTSTART:{start.strftime('%Y%m%dT%H%M%S')}", f"DTEND:{end.strftime('%Y%m%dT%H%M%S')}",
        f"SUMMARY:{esc(f'{service} with {p.name} (book this slot in the app)')}",
        f"DESCRIPTION:{esc('Planned time. Remember to book it in the app. Brief to paste:' + chr(10) + brief)}",
        "BEGIN:VALARM", "TRIGGER:-P1D", "ACTION:DISPLAY", f"DESCRIPTION:{esc('Book ' + p.name + ' for tomorrow')}",
        "END:VALARM", "END:VEVENT", "END:VCALENDAR", ""])


# ---------------------------------------------------------------- tool 3: next-visit plan

def next_visit(p: Pro, today: date) -> dict:
    """Due date from the customer's OWN stated gap only. Never guessed."""
    if not p.usual_gap_weeks:
        return {"ok": False, "reason": "no_gap"}
    last = date.fromisoformat(p.last_visit.date) if p.last_visit else today
    due = last + timedelta(weeks=p.usual_gap_weeks)
    nudge = due - timedelta(days=4)  # a few days before, so there is time to get the same pro
    return {"ok": True, "last": last.isoformat(), "due": due.isoformat(), "remind": max(nudge, today).isoformat(),
            "days_left": (due - today).days}


def ics(p: Pro, plan: dict, brief: str) -> str:
    """A calendar file the customer adds to their own calendar. All-day event on the reminder day."""
    d = date.fromisoformat(plan["remind"])
    service = p.services[-1] if p.services else "visit"
    def esc(t: str) -> str:  # RFC 5545 text escaping
        return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    desc = esc(f"Your {service} with {p.name} is due around {_fmt(plan['due'])}. "
               f"Book early to get {p.name}. Brief to paste:\n" + brief)
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//My trusted pros//prototype//EN",
        "BEGIN:VEVENT", f"UID:{p.id}-{plan['due']}@my-trusted-pros", f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{(d + timedelta(days=1)).strftime('%Y%m%d')}",
        f"SUMMARY:{esc(f'Book {service} with {p.name}')}", f"DESCRIPTION:{desc}",
        "END:VEVENT", "END:VCALENDAR", ""])


# ---------------------------------------------------------------- tool 4: backup-pro plan

CHECKS = {
    "salon": ["Show the brief before they start, not halfway through.",
              "Ask which products they carry; say no to any you've reacted to before.",
              "Ask for a small patch test if it's a new product."],
    "cleaning": ["Walk them through the rooms and surfaces in the brief before they start.",
                 "Point out anything delicate (marble, wood, electronics) and the products to avoid.",
                 "Agree on what 'done' looks like for the one area you care about most."],
    "other": ["Share the brief before they start.", "Agree on what 'done' looks like."],
}


def backup_plan(p: Pro, reason: str = "") -> dict:
    asks = []
    if p.likes:
        asks.append("Someone comfortable doing: " + "; ".join(p.likes[:3]))
    if p.products:
        asks.append("Who can use: " + ", ".join(p.products[:3]))
    if p.avoid:
        asks.append("And will avoid: " + "; ".join(p.avoid[:3]))
    return {"reason": reason, "asks": asks or ["Add what you liked to the passport so a new pro can match it."],
            "checks": CHECKS.get(p.category, CHECKS["other"]),
            "brief": previsit_brief(p, for_new_pro=True),
            "after": f"After the visit, tell me how it went. If the new pro was good, I'll save them next to {p.name}."}


# ---------------------------------------------------------------- demo customer

def demo_passport(today: date) -> Passport:
    d = lambda days: (today - timedelta(days=days)).isoformat()  # noqa: E731
    return Passport(owner="Demo customer", pros=[
        Pro(name="Priya", category="salon", services=["Waxing and threading"],
            products=["Rica wax", "aloe gel after"], likes=["quick, clean threading", "explains before starting"],
            avoid=["strong fragrance", "hot wax on underarms"], usual_gap_weeks=4,
            visits=[Visit(date=d(54), service="Waxing and threading"),
                    Visit(date=d(25), service="Waxing and threading", notes="Very gentle, on time")]),
        Pro(name="Lakshmi", category="cleaning", services=["Bathroom deep cleaning"],
            products=["non-acidic cleaner"], likes=["scrubs tile grout properly", "dries the floor fully"],
            avoid=["acid cleaner on the marble counter"], usual_gap_weeks=8,
            visits=[Visit(date=d(47), service="Bathroom deep cleaning")]),
    ])
