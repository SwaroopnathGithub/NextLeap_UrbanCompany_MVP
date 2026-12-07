"""Tool-choice check: does the agent pick the right tool for each message?

Run on a machine that can reach Groq:  python mvp/eval_tools.py
Prints each case and the share of messages where the chosen tool matched the expected one.
'none' means the agent should answer in words and call no tool (e.g. booking or discount requests).
"""
import csv
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
load_dotenv(os.path.join(HERE, "..", ".env"))
from groq import Groq  # noqa: E402

import agent  # noqa: E402
from passport import demo_passport  # noqa: E402

client = Groq(api_key=os.environ["GROQ_API_KEY"], max_retries=2, timeout=60)
rows = list(csv.DictReader(open(os.path.join(HERE, "eval_set.csv"), encoding="utf-8")))
models = sys.argv[1:] or agent.GROQ_MODELS[:1]
for model in models:
    ok = 0
    print(f"\n== {model}")
    for r in rows:
        pp = demo_passport(date.today())
        try:
            res = agent.pick_tool(client, r["message"], [], pp, date.today(), models=[model])
            got = res["calls"][0][0] if res["calls"] else "none"
            extra = res["text"][:70] if got == "none" else str(res["calls"][0][1])[:90]
        except Exception as e:
            got, extra = "ERROR", str(e)[:80]
        hit = got == r["expected_tool"]
        ok += hit
        print(f"{'OK ' if hit else 'XX '} expected={r['expected_tool']:<20} got={got:<20} {r['message'][:55]!r} | {extra}")
    print(f"Tool choice accuracy: {ok}/{len(rows)} = {ok / len(rows):.0%}")
