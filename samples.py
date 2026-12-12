"""Sample (fictional) profile data for the prototype: ratings, reviews and usual free time slots.

Nothing here comes from any company. Times are sample slots the customer can pick as a
PREFERENCE: picking one never books anything. It goes into the brief and a calendar reminder,
and the customer books that slot themselves in the app.
"""
from __future__ import annotations

import hashlib
from datetime import date, timedelta

PROFILES = {
    "meena": {"rating": 4.9, "count": 1240, "reviews": [
        ("Divya", 5, "Very gentle facial, explained every step. My skin felt calm, no redness."),
        ("Shalini", 5, "On time, neat setup and cleaned up after. Booking her again."),
        ("Ritu", 5, "Best cleanup I've had at home. Remembered I have sensitive skin.")]},
    "priya": {"rating": 4.8, "count": 2100, "reviews": [
        ("Kavya", 5, "Quick, clean threading and almost painless waxing. Very hygienic."),
        ("Anitha", 5, "Uses Rica and asks before starting. Never rushed."),
        ("Pooja", 4, "Great work, came 10 minutes late but messaged ahead.")]},
    "ravi": {"rating": 4.7, "count": 860, "reviews": [
        ("Arun", 5, "Sofa looks new. Low-foam shampoo, dried quickly."),
        ("Nisha", 5, "Careful with the fabric and covered the floor first."),
        ("Karthik", 4, "Good job on the stains, took a little longer than said.")]},
    "lakshmi": {"rating": 4.9, "count": 1530, "reviews": [
        ("Sangeetha", 5, "Grout is spotless. Used a non-acidic cleaner on my marble as asked."),
        ("Meera", 5, "Thorough and fast. Dried the floor fully before leaving."),
        ("Vidya", 5, "Third time with her, same great result every time.")]},
    "anjali": {"rating": 4.6, "count": 640, "reviews": [
        ("Swathi", 5, "Listened to exactly what layers I wanted. Lovely hair spa."),
        ("Harini", 4, "Good cut, friendly. Bring your own towel tip was useful."),
        ("Deepa", 5, "Relaxing spa and a neat blow-dry.")]},
}

GENERIC = {
    "salon": [("Aishwarya", 5, "Hygienic, gentle and on time. Felt like a salon at home."),
              ("Lavanya", 5, "Asked about my preferences before starting. Great result."),
              ("Bhavana", 4, "Good work and neat cleanup after.")],
    "cleaning": [("Suresh", 5, "Very thorough, moved things and cleaned behind them."),
                 ("Revathi", 5, "On time and careful with delicate surfaces."),
                 ("Prakash", 4, "Good clean, just needed a reminder for the balcony.")],
    "other": [("Ramesh", 5, "Professional and on time."), ("Geetha", 5, "Explained the work clearly."),
              ("Vinod", 4, "Good job, would book again.")],
}

TIMES = ["9:00 AM", "10:30 AM", "12:00 PM", "2:00 PM", "3:30 PM", "5:00 PM", "6:30 PM"]


def _seed(*parts) -> int:
    return int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest(), 16)


def profile(name: str, category: str = "other") -> dict:
    p = PROFILES.get(name.strip().lower())
    if p:
        return p
    s = _seed(name)
    return {"rating": round(4.6 + (s % 4) / 10, 1), "count": 300 + s % 900,
            "reviews": GENERIC.get(category, GENERIC["other"])}


def slots(name: str, start: date, days: int = 5) -> list[tuple[str, list[str]]]:
    """Sample free slots for the next few days, the same every time for the same pro and day."""
    out = []
    for i in range(1, days + 1):
        d = start + timedelta(days=i)
        s = _seed(name.lower(), d.isoformat())
        n = 0 if s % 7 == 0 else 2 + s % 3  # some days fully booked
        picks = sorted({(s >> (4 * k)) % len(TIMES) for k in range(n)})
        out.append((d.isoformat(), [TIMES[j] for j in picks]))
    return out
