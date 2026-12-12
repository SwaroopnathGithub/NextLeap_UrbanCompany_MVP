"""My trusted pros: a prototype for getting back to a home-service professional you trust.

Run locally:  streamlit run mvp/app.py
Needs GROQ_API_KEY (Streamlit secrets when deployed, or .env locally) for the chat.
The buttons on each card work without the AI.

This app never books, never messages a company or a professional, never signs in to any
account and never reads any company website. It works only from what the customer types.
"""
from __future__ import annotations

import json
import os
import re
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import agent  # noqa: E402
import samples  # noqa: E402
from passport import (Passport, backup_plan, demo_passport, ics, next_visit, previsit_brief,  # noqa: E402
                      save_visit, scrub, set_gap, slot_ics, slot_label)

st.set_page_config(page_title="My trusted pros", page_icon="🤝", layout="centered",
                   initial_sidebar_state="collapsed")

ACCENT = "#111111"  # black-and-white home-services style
MUTED = "#6b6b6b"

# ------------------------------------------------------------------ phone-screen styling
st.markdown(f"""
<style>
  header[data-testid="stHeader"], #MainMenu, footer {{ display: none !important; }}
  .stApp {{ background: #e9ecef; }}
  html, body, .stApp, p, div, span, button {{ font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }}
  .block-container, [data-testid="stMainBlockContainer"] {{
      max-width: 420px !important; padding: 12px 16px 110px 16px !important; margin: 24px auto !important;
      background: #ffffff; border-radius: 32px; border: 8px solid #1f2328;
      box-shadow: 0 12px 40px rgba(0,0,0,.18); min-height: calc(100vh - 48px);
      height: auto !important; max-height: none !important; flex: 0 0 auto !important; }}
  @media (max-width: 500px) {{
      .block-container, [data-testid="stMainBlockContainer"] {{
          margin: 0 !important; border-radius: 0; border: none; box-shadow: none; min-height: 100vh; }}
  }}
  div[data-testid="stElementContainer"]:has(style) {{ display: none; }}
  .block-container > div, [data-testid="stMainBlockContainer"] > div {{ gap: 0.6rem; }}
  h1, h2, h3, h4 {{ letter-spacing: -0.2px; }}
  .loc {{ font-size: 13px; color: {MUTED}; line-height: 1.35; margin-bottom: 6px; }} .loc b {{ font-size: 17px; color: #111; }}
  .search {{ border: 1px solid #e3e3e3; border-radius: 12px; padding: 11px 14px; color: #8a8a8a; font-size: 15px; }}
  .concept {{ background: #f5f5f5; color: #555; font-size: 12px; text-align: center; border-radius: 8px; padding: 4px 8px; }}
  .toprow {{ display: flex; justify-content: space-between; align-items: center; }}
  .toprow .icons {{ font-size: 18px; display: flex; align-items: center; }}
  .avatar {{ display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; border-radius: 50%;
             background: #111; color: #fff; font-weight: 700; font-size: 18px; flex: 0 0 44px; }}
  .avatar.sm {{ width: 30px; height: 30px; font-size: 14px; flex-basis: 30px; background: #e9e9e9; color: #111; }}
  .procard {{ display: flex; gap: 12px; align-items: flex-start; }}
  .hero {{ background: linear-gradient(135deg, #1b1b1b 0%, #3a3a3a 100%); color: #fff; border-radius: 16px; padding: 22px 18px; }}
  .hero .t {{ font-size: 22px; font-weight: 800; line-height: 1.2; }} .hero .s {{ font-size: 14px; opacity: .8; margin-top: 6px; }}
  .sect {{ font-size: 19px; font-weight: 700; margin: 8px 0 4px 0; }}
  .promo {{ background: #111; color: #fff; border-radius: 16px; padding: 16px; }}
  .promo .t {{ font-size: 18px; font-weight: 700; }} .promo .s {{ font-size: 14px; opacity: .85; margin-top: 4px; }}
  .tag {{ display: inline-block; background: #fff; color: #111; border-radius: 8px; padding: 1px 8px; font-size: 12px;
          font-weight: 700; margin-bottom: 6px; }}
  .chip {{ display: inline-block; background: #f2f2f2; color: #111; border-radius: 12px; padding: 2px 10px;
           font-size: 14px; margin: 2px 4px 2px 0; }}
  .chip.avoid {{ background: #fdecea; color: #8a1c12; }}
  .muted {{ color: {MUTED}; font-size: 14px; }}
  .due {{ font-size: 22px; font-weight: 700; color: #111; }}
  .duepill {{ display: inline-block; background: #e8f5ec; color: #0b6b2f; border-radius: 8px; padding: 1px 8px; font-size: 13px; font-weight: 600; }}
  [data-testid="stButtonGroup"] button[aria-checked="true"] {{ background: #111 !important; color: #fff !important; border-color: #111 !important; }}
  [data-testid="stButtonGroup"] button {{ border-radius: 10px; }}
  [role="tab"] p {{ font-size: 15px; font-weight: 600; }}
  [role="tab"][aria-selected="true"], [role="tab"][aria-selected="true"] p {{ color: #111 !important; }}
  [data-baseweb="tab-highlight"], .react-aria-SelectionIndicator {{ background-color: #111 !important; }}
  .stButton button, .stDownloadButton button {{ border-radius: 12px; }}
  [data-testid="stBaseButton-primary"] {{ background: #111 !important; border-color: #111 !important; color: #fff !important; }}
  /* category tiles */
  .st-key-cats [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 8px; }}
  .st-key-cats [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
  .st-key-cats button {{ background: #f5f5f5; border: none; height: 96px; white-space: normal; line-height: 1.2; }}
  .st-key-cats button p {{ font-size: 13px; white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }}
  .st-key-cats .stMarkdownEllipsis {{ overflow: visible !important; white-space: normal !important; }}
  /* keep small button rows side by side on phones */
  .st-key-probtns [data-testid="stHorizontalBlock"], div[class*="st-key-row_"] [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; }}
  div[class*="st-key-row_"] [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
  .stats {{ display: flex; gap: 8px; }}
  .stats > div {{ flex: 1; background: #f5f5f5; border-radius: 12px; padding: 10px; text-align: center; }}
  .stats b {{ display: block; font-size: 20px; }} .stats span {{ font-size: 12px; color: {MUTED}; }}
  .st-key-acctmenu {{ gap: 0 !important; border: 1px solid #ececec; border-radius: 14px; overflow: hidden; }}
  .st-key-acctmenu button {{ justify-content: flex-start !important; border: none !important; border-radius: 0 !important;
      border-bottom: 1px solid #f0f0f0 !important; padding: 14px 16px !important; background: #fff !important; }}
  .st-key-acctmenu button p {{ font-size: 15px; }}
  .st-key-acctmenu button > div {{ justify-content: flex-start !important; width: 100%; }}
  .st-key-acctmenu button span[data-has-shortcut] {{ gap: 12px !important; }}
  .stats {{ margin: 6px 0 10px 0; }}
  .st-key-acctmenu button::after {{ content: "›"; margin-left: auto; font-size: 20px; color: #999; }}
  .st-key-acctmenu [data-testid="stElementContainer"] {{ margin: 0 !important; }}
  /* bottom navigation bar */
  .st-key-bottomnav {{ position: fixed; bottom: 32px; left: 50%; transform: translateX(-50%); width: 404px;
      background: #fff; border-top: 1px solid #ececec; z-index: 999; padding: 6px 4px 4px 4px; border-radius: 0 0 24px 24px; }}
  @media (max-width: 500px) {{ .st-key-bottomnav {{ bottom: 0; width: 100%; border-radius: 0; }} }}
  .st-key-bottomnav [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 0 !important; }}
  .st-key-bottomnav [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
  .st-key-bottomnav button {{ background: transparent !important; border: none !important; color: {MUTED} !important;
      flex-direction: column; gap: 0; padding: 4px 0 !important; min-height: 52px; box-shadow: none !important; }}
  .st-key-bottomnav button p {{ font-size: 12px; font-weight: 500; white-space: nowrap !important; overflow: visible !important; text-overflow: clip !important; }}
  .st-key-bottomnav .stMarkdownEllipsis {{ overflow: visible !important; }}
  .st-key-bottomnav button span[data-has-shortcut] {{ flex-direction: column !important; gap: 2px !important; }}
  .st-key-bottomnav [data-testid="stIconMaterial"] {{ font-size: 22px !important; }}
  .st-key-bottomnav button[kind="primary"], .st-key-bottomnav [data-testid="stBaseButton-primary"] {{ color: #111 !important; }}
  .st-key-bottomnav [data-testid="stBaseButton-primary"] p {{ font-weight: 700; }}
  .st-key-bottomnav [data-testid="stBaseButton-primary"] {{ background: transparent !important; }}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ state
ss = st.session_state
ss.setdefault("passport", None)  # Passport or None before onboarding
ss.setdefault("chat", [])  # list of message dicts
ss.setdefault("pending", None)  # text queued by a suggestion button
ss.setdefault("events", [])
ss.setdefault("page", "home")  # anonymous log: tool chosen, model, latency, feedback


def today() -> date:
    # The host runs on UTC; customers are in India, so use IST for "today".
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date()


def log(event: str, **kw):
    row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": event, **kw}
    ss.events.append(row)
    print("MTP_EVENT " + json.dumps(row), flush=True)  # visible in the host's logs; no personal text


def groq_client():
    key = None
    try:
        key = st.secrets["GROQ_API_KEY"]
    except Exception:
        try:
            from dotenv import load_dotenv
            load_dotenv(os.path.join(HERE, ".env"))
            load_dotenv(os.path.join(HERE, "..", ".env"))
        except ImportError:
            pass
        key = os.getenv("GROQ_API_KEY")
    if not key:
        return None
    from groq import Groq
    return Groq(api_key=key, max_retries=0, timeout=30)


def add(role: str, kind: str, **data):
    ss.chat.append({"id": uuid.uuid4().hex[:10], "role": role, "kind": kind, **data})


# ------------------------------------------------------------------ running a tool

def run_tool(name: str, args: dict, source: str):
    pp: Passport = ss.passport
    t = today()
    log("tool", tool=name, source=source)
    if name == "save_visit":
        r = save_visit(pp, t, pro_name=args.get("pro_name", ""), service=args.get("service", ""),
                       category=args.get("category", "other"), visit_date=args.get("visit_date", ""),
                       products=args.get("products"), likes=args.get("likes"), avoid=args.get("avoid"),
                       notes=args.get("notes", ""), usual_gap_weeks=args.get("usual_gap_weeks"))
        p = next(x for x in pp.pros if x.id == r["pro_id"])
        add("assistant", "passport", pro=p.model_dump(), created=r["created"])
        if r["needs_gap"]:
            ss.awaiting_gap = p.name
            add("assistant", "text", text=f"How often do you usually get this done with {p.name}? "
                                          "For example, \"every 4 weeks\". I'll use that to plan your next visit.")
        return
    p = pp.find(args.get("pro_name", ""), args.get("service", ""))
    if p is None:
        if not pp.pros:
            add("assistant", "text", text="You haven't saved any pros yet. Tell me about a recent visit: who came, "
                                          "what they did, and what you liked.")
        else:
            names = ", ".join(x.name for x in pp.pros)
            add("assistant", "text", text=f"Which pro do you mean? You have saved: {names}.")
        return
    if name == "make_previsit_brief":
        add("assistant", "brief", pro_name=p.name,
            text=previsit_brief(p, args.get("service", ""), bool(args.get("for_new_pro"))))
    elif name == "plan_next_visit":
        if args.get("usual_gap_weeks"):
            set_gap(pp, p.name, int(args["usual_gap_weeks"]))
        plan = next_visit(p, t)
        if not plan["ok"]:
            service = p.services[-1] if p.services else "this"
            ss.awaiting_gap = p.name
            add("assistant", "text", text=f"How often do you usually get {service} done with {p.name}? "
                                          "Tell me in weeks, like \"every 6 weeks\".")
            return
        add("assistant", "plan", pro_name=p.name, service=p.services[-1] if p.services else "visit",
            gap=p.usual_gap_weeks, plan=plan, ics=ics(p, plan, previsit_brief(p)))
    elif name == "backup_pro_plan":
        add("assistant", "backup", pro_name=p.name, **backup_plan(p, args.get("reason", "")))


# simple keyword routing, used only when the AI is unavailable
FALLBACK = [("backup_pro_plan", r"(not|n.t) available|unavailable|busy|new (pro|person|lady|cleaner)|someone else|replac"),
            ("plan_next_visit", r"when|remind|next (visit|time)|due|how often|every \d+"),
            ("make_previsit_brief", r"brief|tell (her|him|them)|coming|booking|book|note")]


def fallback_route(text: str) -> tuple[str, dict] | None:
    low = text.lower()
    names = [p.name for p in ss.passport.pros if p.name.lower() in low]
    for tool, pat in FALLBACK:
        if re.search(pat, low):
            return tool, {"pro_name": names[0] if names else ""}
    return None


def history_for_model() -> list[dict]:
    out = []
    for m in ss.chat[-8:]:
        if m["kind"] == "text":
            out.append({"role": m["role"], "content": m["text"]})
        elif m["kind"] in ("passport", "brief", "plan", "backup"):
            who = m.get("pro_name") or m.get("pro", {}).get("name", "")
            out.append({"role": "assistant", "content": f"[Showed {m['kind']} card for {who}]"})
    return out


def parse_gap_weeks(text: str) -> int | None:
    """Turn 'every 6 weeks', 'monthly', 'every 2 months', 'once a fortnight' into weeks."""
    low = text.lower()
    m = re.search(r"(\d+)\s*(week|wk|month|day)", low)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        return max(1, int(n * {"week": 1, "wk": 1, "month": 4.345, "day": 1 / 7}[unit]))
    for word, weeks in (("fortnight", 2), ("monthly", 4), ("every month", 4), ("once a month", 4),
                        ("weekly", 1), ("every week", 1)):
        if word in low:
            return weeks
    return None


def handle(user_text: str):
    clean, changed = scrub(user_text)
    hist = history_for_model()
    add("user", "text", text=clean)
    if changed:
        add("assistant", "text", text="I removed a phone number, email or PIN code from your message. "
                                      "I don't need those, and they are never sent anywhere.")
    waiting_for, ss.awaiting_gap = ss.get("awaiting_gap"), None
    gap = parse_gap_weeks(clean)
    if waiting_for and gap and len(clean.split()) <= 8:  # a short answer to "how often?": no AI needed
        run_tool("plan_next_visit", {"pro_name": waiting_for, "usual_gap_weeks": gap}, source="followup")
        return
    client = groq_client()
    result = None
    if client is not None:
        try:
            result = agent.pick_tool(client, clean, hist, ss.passport, today())
        except Exception as e:  # rate limit or outage: fall back to keywords
            log("ai_error", error=type(e).__name__)
    if result is None:
        fb = fallback_route(clean)
        if fb:
            run_tool(fb[0], fb[1], source="fallback")
        else:
            add("assistant", "text", text="The AI helper is busy right now. Try again in a minute, or use the "
                                          "buttons on the My pros tab.")
        return
    log("ai_reply", model=result["model"], ms=result["ms"], tools=[c[0] for c in result["calls"]])
    if result["text"] and not result["calls"]:
        add("assistant", "text", text=result["text"])
    for name, args in result["calls"][:2]:
        run_tool(name, args, source="agent")


def set_gap_from_input(pro_id: str):
    v = ss.get(f"g_{pro_id}")
    for p in ss.passport.pros:
        if p.id == pro_id:
            p.usual_gap_weeks = int(v) if v else None


# ------------------------------------------------------------------ rendering

def nice(d: str | None) -> str:
    return datetime.fromisoformat(d).strftime("%d %b %Y") if d else "unknown"


def chips(items, cls=""):
    return "".join(f'<span class="chip {cls}">{st_escape(i)}</span>' for i in items)


def st_escape(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def render_pro(p: dict, show_title=True):
    if show_title:
        cat = {"salon": "Salon at home", "cleaning": "Home cleaning"}.get(p["category"], "Home service")
        st.markdown(f"**{st_escape(p['name'])}** &nbsp;<span class='muted'>{cat}</span>", unsafe_allow_html=True)
    if p["services"]:
        st.markdown(chips(p["services"]), unsafe_allow_html=True)
    if p["likes"]:
        st.markdown("<span class='muted'>Liked</span><br>" + chips(p["likes"]), unsafe_allow_html=True)
    if p["products"]:
        st.markdown("<span class='muted'>Products</span><br>" + chips(p["products"]), unsafe_allow_html=True)
    if p["avoid"]:
        st.markdown("<span class='muted'>Avoid</span><br>" + chips(p["avoid"], "avoid"), unsafe_allow_html=True)
    visits = sorted(p["visits"], key=lambda v: v["date"])
    last = visits[-1]["date"] if visits else None
    gap = f"every {p['usual_gap_weeks']} weeks" if p.get("usual_gap_weeks") else "how often: not set"
    st.markdown(f"<span class='muted'>Last visit {nice(last)} · {gap} · {len(visits)} visit(s) saved</span>",
                unsafe_allow_html=True)


def feedback(m, key_prefix=""):
    if key_prefix:  # feedback is collected once, in the Assistant tab
        return
    val = st.feedback("thumbs", key=f"fb_{m['id']}")
    if val is not None and not m.get("fb_logged"):
        m["fb_logged"] = True
        log("feedback", kind=m["kind"], value="up" if val == 1 else "down")


def render_msg(m, key_prefix=""):
    with st.chat_message(m["role"], avatar="🙂" if m["role"] == "user" else "🤝"):
        k = m["kind"]
        if k == "text":
            st.markdown(m["text"])
            return
        if k == "passport":
            st.markdown(("Saved a new card" if m["created"] else "Updated the card") + " in your passport:")
            with st.container(border=True):
                render_pro(m["pro"])
        elif k == "brief":
            st.markdown(f"Here's a brief for your visit. Copy it into the booking notes or show it to the pro:")
            st.code(m["text"], language=None, wrap_lines=True)
        elif k == "plan":
            pl = m["plan"]
            days = pl["days_left"]
            when = f"in {days} days" if days > 0 else ("today" if days == 0 else f"{-days} days ago")
            with st.container(border=True):
                st.markdown(f"<div class='muted'>{st_escape(m['service'])} with {st_escape(m['pro_name'])}</div>"
                            f"<div class='due'>Due {datetime.fromisoformat(pl['due']).strftime('%a %d %b')}</div>"
                            f"<div class='muted'>{when} · based on your rhythm of every {m['gap']} weeks, "
                            f"last visit {nice(pl['last'])}</div>", unsafe_allow_html=True)
                st.download_button("Add reminder to my calendar", m["ics"], file_name="next-visit.ics",
                                   mime="text/calendar", key=f"{key_prefix}ics_{m['id']}", use_container_width=True,
                                   on_click=lambda: log("ics_download"))
                st.caption(f"The reminder is set for {nice(pl['remind'])}, a few days early so you can get "
                           f"{m['pro_name']} again. It includes your brief.")
        elif k == "backup":
            st.markdown(f"If {m['pro_name']} isn't available, here's how to get the same result from someone new.")
            with st.container(border=True):
                st.markdown("**Ask for**\n" + "\n".join(f"- {a}" for a in m["asks"]))
                st.markdown("**In the first 5 minutes**\n" + "\n".join(f"- {c}" for c in m["checks"]))
                st.markdown("**Brief for the new pro**")
                st.code(m["brief"], language=None, wrap_lines=True)
                st.caption(m["after"])
        feedback(m, key_prefix)


# ------------------------------------------------------------------ navigation

def go(page: str, view: str | None = None):
    ss.page = page
    if view:
        ss.tp_view = view


def start_demo():
    ss.passport = demo_passport(today())
    add("assistant", "text", text="This is a demo customer with two saved pros: **Priya** (waxing and threading) "
                                  "and **Lakshmi** (bathroom deep cleaning). Try an idea below, or type your own.")
    log("start", mode="demo")


def due_line(p) -> str:
    plan = next_visit(p, today())
    if not plan["ok"]:
        return "<span class='muted'>Set how often to see when you're due</span>"
    d = plan["days_left"]
    txt = f"Due in {d} days" if d > 0 else ("Due today" if d == 0 else f"Overdue by {-d} days")
    return f"<span class='duepill'>{txt}</span>"


# ------------------------------------------------------------------ page: home
def page_home():
    st.markdown("<div class='concept'>Student concept for Urban Company customers · not affiliated</div>",
                unsafe_allow_html=True)
    st.markdown("<div class='toprow'><div class='loc'>📍 <b>Home</b><br>Anna Nagar, Chennai</div>"
                "<div class='icons'>🛒&nbsp;&nbsp;<span class='avatar sm'>A</span></div></div>", unsafe_allow_html=True)
    st.markdown("<div class='search'>🔍&nbsp; Search for 'Bathroom cleaning'</div>", unsafe_allow_html=True)
    st.markdown("<div class='hero'><div class='t'>Same pro.<br>Same great result.</div>"
                "<div class='s'>Your trusted pros, remembered for every booking</div></div>", unsafe_allow_html=True)
    st.markdown("<div class='sect'>What are you looking for?</div>", unsafe_allow_html=True)
    cats = [("💇‍♀️", "Women's salon & spa"), ("💈", "Men's salon"), ("🧽", "Cleaning"),
            ("❄️", "AC & appliance repair"), ("🔧", "Electrician & plumber"), ("🎨", "Painting"),
            ("🐜", "Pest control"), ("🚰", "Water purifier"), ("🪑", "Furniture & carpentry")]
    with st.container(key="cats"):
        for row in (cats[:3], cats[3:6], cats[6:]):
            cols = st.columns(3)
            for col, (icon, name) in zip(cols, row):
                if col.button(f"{icon}  \n{name}", key=f"cat_{name}", use_container_width=True):
                    start_preview(name)
                    st.rerun()
    if ss.passport is None or not ss.passport.pros:
        st.markdown("<div class='promo'><span class='tag'>NEW</span><div class='t'>My trusted pros</div>"
                    "<div class='s'>Loved your last pro? Save what worked, get a brief for next time, and know "
                    "when you're due.</div></div>", unsafe_allow_html=True)
        if st.button("Open Trusted pros", type="primary", use_container_width=True, key="promo_open"):
            go("pros")
            st.rerun()
    else:
        st.markdown("<div class='sect'>Your trusted pros</div>", unsafe_allow_html=True)
        for p in ss.passport.pros:
            with st.container(border=True):
                service = p.services[-1] if p.services else "Service"
                st.markdown(f"<div class='procard'><span class='avatar'>{st_escape(p.name[:1].upper())}</span>"
                            f"<div><b>{st_escape(p.name)}</b> &nbsp;★ {samples.profile(p.name, p.category)['rating']}"
                            f"<br><span class='muted'>{st_escape(service)}</span><br>"
                            f"{due_line(p)}</div></div>", unsafe_allow_html=True)
                with st.container(key=f"row_home_{p.id}"):
                    c1, c2 = st.columns(2)
                    if c1.button("Book again", key=f"hb_{p.id}", type="primary", use_container_width=True):
                        start_preview(CAT_FOR.get(p.category, "Women's salon & spa"),
                                      service=p.services[-1] if p.services else None, pro=p.name)
                        st.rerun()
                    if c2.button("Not available?", key=f"hk_{p.id}", use_container_width=True):
                        run_tool("backup_pro_plan", {"pro_name": p.name}, source="home")
                        go("pros", "Assistant")
                        st.rerun()
    st.caption("Concept prototype for a home-services app. Independent student project, not affiliated with any "
               "company. It never books, messages anyone, or signs in to any account.")


# ------------------------------------------------------------------ page: trusted pros
def page_onboarding():
    st.markdown("### My trusted pros")
    st.markdown("Tell me about a salon or cleaning visit you were happy with. I'll keep a **service passport** "
                "for each pro, write a **brief** for your next booking, tell you **when you're due** by your own "
                "rhythm, and help if your pro **isn't available**.")
    c1, c2 = st.columns(2)
    if c1.button("Try the demo", type="primary", use_container_width=True):
        start_demo()
        st.rerun()
    if c2.button("Start my own", use_container_width=True):
        ss.passport = Passport()
        add("assistant", "text", text="Tell me about a recent visit you liked: who came, what they did, and "
                                      "anything you'd want the same (or different) next time.")
        log("start", mode="own")
        st.rerun()
    up = st.file_uploader("Or load a passport you saved before", type=["json"])
    if up is not None:
        try:
            ss.passport = Passport.model_validate_json(up.getvalue())
            add("assistant", "text", text=f"Welcome back. I loaded {len(ss.passport.pros)} pro(s).")
            log("start", mode="loaded")
            st.rerun()
        except Exception:
            st.error("That file doesn't look like a My trusted pros passport.")


def view_assistant():
    if ss.pending:
        text, ss.pending = ss.pending, None
        with st.spinner("Thinking..."):
            handle(text)
    for m in ss.chat:
        render_msg(m)
    names = [p.name for p in ss.passport.pros]
    if names:
        a = names[0]
        b = names[1] if len(names) > 1 else names[0]
        sugg = [f"{a} isn't available this week, what do I do?",
                f"When should I book {b} again?",
                f"{b} is coming tomorrow, what should I tell them?",
                f"{a} did my facial yesterday, used a lighter cream and I loved it"]
    else:
        sugg = ["Priya did my waxing and threading last Saturday, used Rica, I hate strong fragrance",
                "Lakshmi did a bathroom deep clean on 20 Nov, very thorough, don't use acid on the marble"]
    with st.expander("Ideas to try", expanded=len(ss.chat) <= 1):
        for i, s in enumerate(sugg):
            if st.button(s, key=f"sg_{i}", use_container_width=True):
                ss.pending = s
                st.rerun()
    with st.container():
        typed = st.chat_input("Tell me about a visit, or ask for help")
    if typed:
        ss.pending = typed
        st.rerun()


def render_reviews(p):
    prof = samples.profile(p.name, p.category)
    with st.expander(f"★ {prof['rating']}  ·  {prof['count']:,} jobs  ·  Reviews"):
        for who, stars, text in prof["reviews"]:
            st.markdown(f"<span style='color:#111'>{'★' * stars}{'☆' * (5 - stars)}</span> {st_escape(text)}<br>"
                        f"<span class='muted'>{st_escape(who)}</span>", unsafe_allow_html=True)
        st.caption("Sample reviews for this prototype. The reviewers are fictional.")


def render_slots(p):
    title = (f"Preferred time: {slot_label(p.preferred_slot)}" if p.preferred_slot
             else f"When is {p.name} free? Pick a time")
    with st.expander(title, expanded=ss.get("slot_open") == p.id):
        days = samples.slots(p.name, today())
        free = dict(days)
        day = st.pills("Day", [d for d, _ in days], key=f"day_{p.id}",
                       format_func=lambda d: datetime.fromisoformat(d).strftime("%a %d") + ("" if free[d] else " · full"))
        if day and not free[day]:
            st.caption(f"{p.name} is fully booked that day. Try another day, or tap Backup for a plan B.")
        elif day:
            t = st.pills("Time", free[day], key=f"time_{p.id}_{day}")
            if t and st.button(f"Use {datetime.fromisoformat(day).strftime('%a %d %b')}, {t}", key=f"use_{p.id}",
                               type="primary", use_container_width=True):
                p.preferred_slot = f"{day}|{t}"
                ss.slot_open = p.id
                log("slot_picked", day_offset=(date.fromisoformat(day) - today()).days)
                add("assistant", "text", text=f"Saved your preferred time with **{p.name}**: "
                                              f"{slot_label(p.preferred_slot)}. It's now in your brief.")
                st.rerun()
        if p.preferred_slot:
            st.download_button("Add this time to my calendar", slot_ics(p, p.preferred_slot, previsit_brief(p)),
                               file_name="planned-visit.ics", mime="text/calendar", key=f"slotics_{p.id}",
                               use_container_width=True, on_click=lambda: log("slot_ics_download"))
        st.caption("Sample free times for this prototype. Picking one doesn't book anything: it goes into your "
                   "brief and calendar, and you book that slot in the app yourself.")


def view_pros():
    pp: Passport = ss.passport
    if not pp.pros:
        st.info("No pros saved yet. Tell the assistant about a visit you liked.")
    for p in pp.pros:
        with st.container(border=True):
            render_pro(p.model_dump())
            st.markdown(due_line(p), unsafe_allow_html=True)
            render_reviews(p)
            render_slots(p)
            with st.container(key=f"row_pro_{p.id}"):
                b1, b2, b3 = st.columns(3)
                for col, label, tool in ((b1, "Brief", "make_previsit_brief"), (b2, "Next visit", "plan_next_visit"),
                                         (b3, "Backup", "backup_pro_plan")):
                    if col.button(label, key=f"{tool}_{p.id}", use_container_width=True):
                        run_tool(tool, {"pro_name": p.name}, source="button")
                        ss.shown_for = (p.id, ss.chat[-1]["id"])
                        st.rerun()
            if ss.get("shown_for", (None,))[0] == p.id:
                m = next((x for x in ss.chat if x["id"] == ss.shown_for[1]), None)
                if m:
                    render_msg(m, key_prefix="pros_")
                    st.caption("Also saved in the Assistant chat.")
            st.number_input("How often do you get this done? (weeks)", min_value=1, max_value=52,
                            value=p.usual_gap_weeks, placeholder="Not set", key=f"g_{p.id}",
                            on_change=set_gap_from_input, args=(p.id,))
    st.download_button("Save my passport (file)", pp.model_dump_json(indent=2), file_name="my-trusted-pros.json",
                       mime="application/json", use_container_width=True, on_click=lambda: log("passport_saved"))
    st.caption("Your passport stays with you: download it and load it next time. Nothing is stored on our side.")
    if st.button("Start over", use_container_width=True):
        for k in ("passport", "chat", "pending", "shown_for"):
            ss.pop(k, None)
        st.rerun()


def page_pros():
    if ss.passport is None:
        page_onboarding()
        return
    st.markdown("### My trusted pros")
    ss.setdefault("tp_view", "Assistant")
    st.segmented_control("View", ["Assistant", "My pros"], key="tp_view", label_visibility="collapsed")
    if ss.tp_view == "My pros":
        view_pros()
    else:
        view_assistant()


# ------------------------------------------------------------------ page: bookings
SAMPLE_BOOKINGS = [  # fictional sample bookings for the prototype; no real people or company data
    {"id": "bk1", "days_ago": 6, "service": "Facial and cleanup", "category": "salon",
     "pro": "Meena", "rating": 4.9, "jobs": 1240, "years": 6, "skills": ["Facials", "Cleanup", "Threading"],
     "items": ["Aloe facial", "Face cleanup", "Eyebrow threading"], "products": ["aloe gel pack", "O3+ cleanser"]},
    {"id": "bk2", "days_ago": 25, "service": "Waxing and threading", "category": "salon",
     "pro": "Priya", "rating": 4.8, "jobs": 2100, "years": 8, "skills": ["Waxing", "Threading", "Manicure"],
     "items": ["Full arms Rica wax", "Underarms (no hot wax)", "Eyebrow threading"], "products": ["Rica wax", "aloe gel after"]},
    {"id": "bk3", "days_ago": 18, "service": "Sofa cleaning (5 seats)", "category": "cleaning",
     "pro": "Ravi", "rating": 4.7, "jobs": 860, "years": 4, "skills": ["Sofa shampoo", "Carpet cleaning"],
     "items": ["Fabric sofa shampoo, 5 seats", "Cushion vacuuming"], "products": ["low-foam fabric shampoo"]},
    {"id": "bk4", "days_ago": 47, "service": "Bathroom deep cleaning", "category": "cleaning",
     "pro": "Lakshmi", "rating": 4.9, "jobs": 1530, "years": 5, "skills": ["Bathroom cleaning", "Kitchen cleaning"],
     "items": ["2 bathrooms, tiles and grout", "Fittings descaling"], "products": ["non-acidic cleaner"]},
    {"id": "bk5", "days_ago": 33, "service": "Haircut and hair spa", "category": "salon",
     "pro": "Anjali", "rating": 4.6, "jobs": 640, "years": 3, "skills": ["Haircut", "Hair spa", "Blow-dry"],
     "items": ["Layered haircut", "Keratin hair spa"], "products": ["sulphate-free shampoo"]},
]


def booking_saved(b) -> str:
    """'' = not saved, 'pro' = pro saved but not this visit, 'visit' = this visit saved."""
    if not ss.passport:
        return ""
    d = (today() - timedelta(days=b["days_ago"])).isoformat()
    p = next((x for x in ss.passport.pros if x.name.lower() == b["pro"].lower()), None)
    if not p:
        return ""
    return "visit" if any(v.date == d for v in p.visits) else "pro"


def add_booking_to_pros(b, likes: str, avoid: str, gap: int | None):
    if ss.passport is None:
        ss.passport = Passport()
        add("assistant", "text", text="Your Trusted pros passport is ready. Ask me for a brief, your next visit "
                                      "date, or a backup plan any time.")
    d = (today() - timedelta(days=b["days_ago"])).isoformat()
    save_visit(ss.passport, today(), pro_name=b["pro"], service=b["service"], category=b["category"], visit_date=d,
               products=b["products"], likes=likes, avoid=avoid, usual_gap_weeks=gap or None,
               notes="")
    log("tool", tool="save_visit", source="bookings")


def page_bookings():
    st.markdown("### Bookings")
    st.markdown("<span class='muted'>Past bookings · tap <b>Add to Trusted pros</b> to remember a pro you liked</span>",
                unsafe_allow_html=True)
    for b in sorted(SAMPLE_BOOKINGS, key=lambda x: x["days_ago"]):
        d = (today() - timedelta(days=b["days_ago"])).isoformat()
        state = booking_saved(b)
        with st.container(border=True):
            st.markdown(f"**{st_escape(b['service'])}** &nbsp;<span class='duepill'>Completed</span><br>"
                        f"<span class='muted'>{nice(d)}</span>", unsafe_allow_html=True)
            st.markdown("<span class='muted'>" + " · ".join(st_escape(i) for i in b["items"]) + "</span>",
                        unsafe_allow_html=True)
            st.markdown(f"<div class='procard'><span class='avatar'>{b['pro'][:1]}</span><div>"
                        f"<b>{st_escape(b['pro'])}</b> &nbsp;★ {b['rating']}<br>"
                        f"<span class='muted'>{b['jobs']:,} jobs · {b['years']} yrs experience</span><br>"
                        + chips(b["skills"]) + "</div></div>", unsafe_allow_html=True)
            if state == "visit":
                st.markdown(f"<span class='duepill'>✓ {st_escape(b['pro'])} is in your Trusted pros</span>",
                            unsafe_allow_html=True)
                continue
            label = (f"Add this visit to {b['pro']}'s card" if state == "pro" else "Add to Trusted pros")
            if ss.get("adding") != b["id"]:
                if st.button(label, key=f"add_{b['id']}", type="primary", use_container_width=True,
                             icon=":material/verified_user:"):
                    ss.adding = b["id"]
                    st.rerun()
            else:
                with st.form(f"form_{b['id']}", border=False):
                    st.markdown(f"**Save {st_escape(b['pro'])} to Trusted pros**")
                    st.caption("Products used: " + ", ".join(b["products"]))
                    likes = st.text_input("What did you like?", placeholder="e.g. gentle, on time, explains first")
                    avoid = st.text_input("Anything to avoid next time?", placeholder="e.g. strong fragrance")
                    gap = st.number_input("How often do you get this done? (weeks, optional)", min_value=0,
                                          max_value=52, value=0, step=1)
                    c1, c2 = st.columns(2)
                    save = c1.form_submit_button("Save", type="primary", use_container_width=True)
                    cancel = c2.form_submit_button("Cancel", use_container_width=True)
                if save:
                    add_booking_to_pros(b, likes, avoid, int(gap) or None)
                    ss.adding = None
                    st.toast(f"{b['pro']} added to Trusted pros")
                    st.rerun()
                if cancel:
                    ss.adding = None
                    st.rerun()
    st.caption("Sample bookings with fictional professionals, for this prototype. Nothing here comes from any "
               "company's systems.")


# ------------------------------------------------------------------ page: new booking (preview only)
CAT_SERVICES = {
    "Women's salon & spa": ("salon", ["Waxing and threading", "Facial and cleanup", "Haircut and hair spa",
                                      "Manicure and pedicure"]),
    "Men's salon": ("salon", ["Haircut and beard", "Head massage"]),
    "Cleaning": ("cleaning", ["Bathroom deep cleaning", "Sofa cleaning (5 seats)", "Full home cleaning",
                              "Kitchen deep cleaning"]),
}
CAT_FOR = {"salon": "Women's salon & spa", "cleaning": "Cleaning"}
ANY_PRO = "Any available professional"


def start_preview(cat: str, service: str | None = None, pro: str | None = None):
    ss.nb = {"cat": cat, "service": service, "pro": pro}
    for k in [k for k in ss if str(k).startswith("nb_")]:
        del ss[k]
    if service:
        ss.nb_service = service
    if pro:
        ss.nb_pro = pro
    go("newbooking")
    log("preview_start", category=cat, from_pro=bool(pro))


def page_newbooking():
    nb = ss.get("nb") or {"cat": "Women's salon & spa"}
    cat = nb["cat"]
    kind, services = CAT_SERVICES.get(cat, ("other", [f"{cat} visit"]))
    if st.button("Back", icon=":material/arrow_back:", key="nb_back"):
        go("home")
        st.rerun()
    st.markdown(f"### {cat}")
    st.markdown("<span class='muted'>Booking preview with your trusted pro</span>", unsafe_allow_html=True)

    st.markdown("<div class='sect'>1. Service</div>", unsafe_allow_html=True)
    if ss.get("nb_service") not in services:
        ss.pop("nb_service", None)
    service = st.radio("Service", services, key="nb_service", label_visibility="collapsed")

    st.markdown("<div class='sect'>2. Professional</div>", unsafe_allow_html=True)
    mine = [p for p in (ss.passport.pros if ss.passport else []) if p.category == kind]
    options = [p.name for p in mine] + [ANY_PRO]
    if ss.get("nb_pro") not in options:
        ss.nb_pro = options[0]

    def fmt(o):
        if o == ANY_PRO:
            return ANY_PRO
        pr = samples.profile(o, kind)
        return f"{o}  ·  ★ {pr['rating']}  ·  Trusted pro"
    pro_name = st.radio("Professional", options, key="nb_pro", format_func=fmt, label_visibility="collapsed")
    if not mine:
        st.caption("No trusted pros for this service yet. Save one from Bookings and they'll show up here first.")
    pro = next((p for p in mine if p.name == pro_name), None)

    st.markdown("<div class='sect'>3. Date and time</div>", unsafe_allow_html=True)
    days = samples.slots(pro.name if pro else f"any-{cat}", today())
    free = dict(days)
    who = pro.name if pro else "a professional"
    day = st.pills("Day", [d for d, _ in days], key=f"nb_day_{pro_name}", label_visibility="collapsed",
                   format_func=lambda d: datetime.fromisoformat(d).strftime("%a %d") + ("" if free[d] else " · full"))
    t = None
    if day and not free[day]:
        st.caption(f"{who} is fully booked that day. Pick another day, or choose {ANY_PRO.lower()}.")
    elif day:
        t = st.pills("Time", free[day], key=f"nb_time_{pro_name}_{day}", label_visibility="collapsed")
    else:
        st.caption(f"Showing {who}'s sample free times.")

    if not t:
        return
    slot = f"{day}|{t}"
    st.markdown("<div class='sect'>4. Review</div>", unsafe_allow_html=True)
    if pro:
        brief = previsit_brief(pro.model_copy(update={"preferred_slot": slot}), service)
    elif mine:
        brief = previsit_brief(mine[0], service, for_new_pro=True) + f"\nPreferred time: {slot_label(slot)}"
    else:
        brief = f"Hi! Booking for: {service}.\nPreferred time: {slot_label(slot)}\nThank you!"
    with st.container(border=True):
        pro_line = (f"<b>{st_escape(pro.name)}</b> &nbsp;★ {samples.profile(pro.name, kind)['rating']} "
                    f"<span class='duepill'>Trusted pro</span>" if pro else f"<b>{ANY_PRO}</b>")
        st.markdown(f"<span class='muted'>Service</span><br><b>{st_escape(service)}</b><br><br>"
                    f"<span class='muted'>Professional requested</span><br>{pro_line}<br><br>"
                    f"<span class='muted'>When</span><br><b>{slot_label(slot)}</b>", unsafe_allow_html=True)
        st.markdown("<span class='muted'>Note for the professional (your brief)</span>", unsafe_allow_html=True)
        st.code(brief, language=None, wrap_lines=True)
        cal_pro = pro or (mine[0] if mine else None)
        if cal_pro:
            st.download_button("Add to my calendar", slot_ics(cal_pro.model_copy(update={"services": [service]}),
                                                              slot, brief),
                               file_name="planned-visit.ics", mime="text/calendar", icon=":material/event:",
                               use_container_width=True, key="nb_ics", on_click=lambda: log("preview_ics"))
    st.info("Preview only: nothing is booked or sent. Copy the note above and book this slot in the app, asking "
            f"for {pro.name if pro else 'your preferred professional'}.", icon=":material/info:")
    if pro and pro.preferred_slot != slot and st.button("Save this time to my trusted pro", key="nb_save",
                                                         use_container_width=True):
        pro.preferred_slot = slot
        log("preview_saved_slot")
        st.toast(f"Saved for {pro.name}")


# ------------------------------------------------------------------ page: account
def page_account():
    pp = ss.passport
    n_pros = len(pp.pros) if pp else 0
    due_soon = 0
    if pp:
        for p in pp.pros:
            plan = next_visit(p, today())
            due_soon += bool(plan["ok"] and plan["days_left"] <= 7)
    name = "Demo customer" if pp and pp.owner == "Demo customer" else "Guest"
    st.markdown(f"<div class='procard' style='align-items:center'><span class='avatar'>{name[:1]}</span>"
                f"<div><b style='font-size:20px'>{name}</b><br><span class='muted'>Anna Nagar, Chennai</span></div>"
                f"</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='stats'><div><b>{n_pros}</b><span>Trusted pros</span></div>"
                f"<div><b>{due_soon}</b><span>Due this week</span></div>"
                f"<div><b>{len(SAMPLE_BOOKINGS)}</b><span>Bookings</span></div></div>", unsafe_allow_html=True)

    def row(label: str, icon: str, key: str) -> bool:
        return st.button(label, icon=icon, key=key, use_container_width=True)

    with st.container(key="acctmenu"):
        if row(f"My trusted pros  ·  {n_pros} saved", ":material/verified_user:", "acc_pros"):
            go("pros", "My pros")
            st.rerun()
        if row("My bookings", ":material/receipt_long:", "acc_bookings"):
            go("bookings")
            st.rerun()
        if row("Ask the Trusted pros assistant", ":material/chat:", "acc_chat"):
            go("pros", "Assistant")
            st.rerun()
        if row("Manage addresses", ":material/location_on:", "acc_addr"):
            st.toast("Not part of this prototype")
        if row("Payment methods", ":material/credit_card:", "acc_pay"):
            st.toast("Not part of this prototype")
    if pp:
        st.download_button("Back up my trusted pros", pp.model_dump_json(indent=2), file_name="my-trusted-pros.json",
                           mime="application/json", icon=":material/download:", use_container_width=True,
                           key="acc_backup", on_click=lambda: log("passport_saved"))
    with st.expander("How Trusted pros works", icon=":material/info:"):
        st.markdown("- **Passport**: what each pro did and what you liked\n"
                    "- **Brief**: a note to paste when you book\n"
                    "- **Next visit**: due date from your own rhythm\n"
                    "- **Backup**: a plan if your pro is busy")
    with st.expander("Privacy", icon=":material/lock:"):
        st.markdown("- Never books or messages anyone\n- No sign-in, no company data\n"
                    "- Phone numbers and emails are removed before the AI sees a message\n"
                    "- Your pros stay in this tab and your backup file")
    with st.expander("Session log", icon=":material/analytics:"):
        st.caption("Which tool ran, AI model, response time, thumbs up or down. No personal text.")
        st.json(ss.events[-30:])
    st.caption("Concept prototype for a PM course. Not affiliated with any company.")


# ------------------------------------------------------------------ render
{"home": page_home, "pros": page_pros, "bookings": page_bookings, "account": page_account,
 "newbooking": page_newbooking}[ss.page]()

with st.container(key="bottomnav"):
    cols = st.columns(4)
    for col, (page, label, icon) in zip(cols, [("home", "Home", ":material/home:"),
                                               ("bookings", "Bookings", ":material/receipt_long:"),
                                               ("pros", "Trusted pros", ":material/verified_user:"),
                                               ("account", "Account", ":material/person:")]):
        if col.button(label, icon=icon, key=f"nav_{page}", use_container_width=True,
                      type="primary" if ss.page == page else "secondary"):
            go(page)
            log("nav", page=page)
            st.rerun()
