#!/usr/bin/env python3
"""
SLA Court v2 live run on GenLayer studionet: monthly statements.

Two short October incidents on the Northwind Cloud demo status page (a clearly labelled,
fictional provider) each stay under the first credit tier, so neither claim pays on its
own. close_month then applies the schedule to the month's TOTAL downtime and credits the
difference. Driven by glkit.LiveRun (resumable); every transaction is recorded in
docs/live_v2/run.json and rendered to docs/LIVE_EVIDENCE_V2.md with
`python -m glkit evidence docs/live_v2/run.json docs/LIVE_EVIDENCE_V2.md`.
"""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.environ.get("GLKIT_PATH", os.path.join(os.path.dirname(ROOT), "glkit")))

from glkit import LiveRun  # noqa: E402

WEI = 10**18
BASE = "https://yoyoblair333-wq.github.io/slacourt-demo/"
FEE = 2 * WEI                       # monthly fee; credits are a percentage of it
POOL = 3 * WEI
TIERS = "[[43,10],[240,25]]"        # over 43 min -> 10 %, over 240 min -> 25 %
CLAIMS = [("claim_oct_07", "2026-10-07T14:00Z", "2026-10-07T15:00Z", BASE + "incidents/oct-07.html"),
          ("claim_oct_21", "2026-10-21T08:45Z", "2026-10-21T09:45Z", BASE + "incidents/oct-21.html")]


def main():
    run = LiveRun(os.path.join(ROOT, "docs", "live_v2", "run.json"), roles=["provider", "customer"],
                  keys_path=os.path.join(ROOT, "docs", "live_v2", ".keys.json")).connect()
    cust = run.accounts["customer"].address
    court = run.deploy("deploy_sla_court_v2", "provider", os.path.join(ROOT, "contracts", "sla_court.py"), args=[3])
    run.write("register_sla", "provider", court, "register_sla",
              ["Object Storage", "global", [BASE], 9990, FEE, TIERS, "degraded", True], value=POOL)
    run.note("sla", run.read(court, "get_sla", [1]))

    for i, (label, start, end, ev) in enumerate(CLAIMS, start=1):
        run.write("file_" + label, "customer", court, "file_claim", [1, start, end, "", ev])
        run.write("assess_" + label, "customer", court, "assess", [i], fee="llm")
        run.note("after_assess_" + label, run.read(court, "get_claim", [i]))

    run.write("close_month_before_final_must_revert", "customer", court, "close_month", [1, cust, "2026-10"])
    run.write("close_current_month_must_revert", "customer", court, "close_month", [1, cust, "2026-11"])

    for i in (1, 2):
        c = run.read(court, "get_claim", [i])
        while c["status"] == "ASSESSED":
            st = run.step(f"finalize_claim_{i}")
            if st and st.get("status"):
                break
            r = run.write(f"finalize_claim_{i}", "customer", court, "finalize", [i])
            if r.get("error") and "challenge window open" in str(r["error"]):
                run.s["steps"] = [x for x in run.s["steps"] if x["step"] != f"finalize_claim_{i}"]
                run.save()
                time.sleep(45)
            c = run.read(court, "get_claim", [i])

    run.note("preview_2026_10", run.read(court, "preview_month", [1, cust, "2026-10"]))
    run.write("close_month_2026_10", "customer", court, "close_month", [1, cust, "2026-10"])
    run.note("statement_2026_10", run.read(court, "get_statement", [1, cust, "2026-10"]))
    run.note("credit_of_customer", run.read(court, "credit_of", [cust]))
    run.note("sla_after", run.read(court, "get_sla", [1]))
    run.write("close_month_twice_must_revert", "customer", court, "close_month", [1, cust, "2026-10"])
    run.finish()


if __name__ == "__main__":
    main()
