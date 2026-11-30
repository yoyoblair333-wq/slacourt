"""
Direct-mode tests for SLA Court v2 monthly statements (close_month / preview_month /
get_statement). Two short incidents that each stay under the first tier (30 min each,
tier is "over 43 min") pay nothing per incident, but 60 minutes in one month does:
close_month applies the schedule to the monthly total and credits the difference.
"""

import pytest

from test_sla_court import (FEE, INCIDENT, OTHER, PAGE, STATUS, TIERS, at, court, file, hx, model,  # noqa: F401
                            page, sent, sla)

PAGE2 = ("Incident with Pull Requests. Resolved - Between 09:00 and 10:00 UTC pull request pages failed to load. "
         "Investigating - Nov 18, 09:02 UTC. This incident affected: Pull Requests.")


def two_short_incidents(vm, court, sid, who):
    """Claim 1: Nov 16 15:30-16:30 (incident ends 16:00 -> 30 min). Claim 2: Nov 18 09:30-10:30 (30 min)."""
    c1 = file(vm, court, who, sid, "2026-11-16T15:30Z", "2026-11-16T16:30Z", INCIDENT)
    page(vm)
    model(vm)
    r1 = court.assess(c1)
    c2 = file(vm, court, who, sid, "2026-11-18T09:30Z", "2026-11-18T10:30Z", OTHER)
    page(vm, url=OTHER, body=PAGE2)
    model(vm, start="2026-11-18T09:00", end="2026-11-18T10:00", url=OTHER)
    r2 = court.assess(c2)
    return c1, c2, r1, r2


def finalize_all(vm, court, ids, ts="2026-11-20T13:00:00Z"):
    at(vm, ts)
    for i in ids:
        court.finalize(i)


class TestMonthly:
    def test_short_incidents_add_up_to_a_monthly_credit(self, direct_vm, court, sla, direct_charlie, direct_alice):
        c1, c2, r1, r2 = two_short_incidents(direct_vm, court, sla, direct_charlie)
        assert r1["record"]["minutes"] == 30 and r1["credit"] == "0"
        assert r2["record"]["minutes"] == 30 and r2["credit"] == "0"
        finalize_all(direct_vm, court, [c1, c2])

        cust = hx(direct_charlie)
        pv = court.preview_month(sla, cust, "2026-11")
        assert pv["claims"] == [c1, c2] and pv["pending"] == []
        assert pv["downtime_min"] == 60 and pv["month_min"] == 30 * 24 * 60
        assert pv["tier_pct"] == 10 and pv["monthly_credit"] == str(FEE // 10)
        assert pv["already_paid"] == "0" and pv["top_up_due"] == "100000"
        # 60 of 43,200 minutes down -> 99.86 % < the 99.90 % promise
        assert pv["uptime_bp"] == 9986 and pv["promise_met"] is False

        with direct_vm.expect_revert("has not ended"):
            court.close_month(sla, cust, "2026-11")
        at(direct_vm, "2026-12-01T00:00:00Z")
        direct_vm.sender = direct_alice                # anyone may close it
        st = court.close_month(sla, cust, "2026-11")
        assert st["top_up"] == "100000" and st["capped"] is False and st["claims"] == [c1, c2]
        assert st["downtime_min"] == 60 and st["promise_met"] is False
        assert court.credit_of(cust) == "100000"
        s = court.get_sla(sla)
        assert s["balance"] == "400000" and s["paid"] == "100000" and s["encumbered"] == "0"
        assert court.get_statement(sla, cust, "2026-11") == st
        with direct_vm.expect_revert("already closed"):
            court.close_month(sla, cust, "2026-11")

    def test_pending_claim_blocks_the_statement(self, direct_vm, court, sla, direct_charlie):
        c1, c2, _, _ = two_short_incidents(direct_vm, court, sla, direct_charlie)
        finalize_all(direct_vm, court, [c1])
        at(direct_vm, "2026-12-02T00:00:00Z")
        cust = hx(direct_charlie)
        assert court.preview_month(sla, cust, "2026-11")["pending"] == [c2]
        with direct_vm.expect_revert(f"claims not final yet: #{c2}"):
            court.close_month(sla, cust, "2026-11")
        court.finalize(c2)
        assert court.close_month(sla, cust, "2026-11")["top_up"] == "100000"

    def test_per_incident_credit_is_not_paid_twice(self, direct_vm, court, sla, direct_charlie):
        # 225 min in one incident already paid 10 % per incident; the month total is still
        # in the 10 % tier, so the statement owes nothing more.
        cid = file(direct_vm, court, direct_charlie, sla)
        page(direct_vm)
        model(direct_vm)
        assert court.assess(cid)["credit"] == "100000"
        finalize_all(direct_vm, court, [cid])
        at(direct_vm, "2026-12-01T08:00:00Z")
        st = court.close_month(sla, hx(direct_charlie), "2026-11")
        assert st["downtime_min"] == 225 and st["tier_pct"] == 10
        assert st["already_paid"] == "100000" and st["top_up"] == "0"
        assert court.credit_of(hx(direct_charlie)) == "100000"

    def test_monthly_total_can_reach_a_higher_tier(self, direct_vm, court, sla, direct_charlie):
        # 225 min (paid 10 %) + 30 min (paid 0) = 255 min > 240 -> 25 % for the month -> top-up 15 %
        c1 = file(direct_vm, court, direct_charlie, sla)
        page(direct_vm)
        model(direct_vm)
        assert court.assess(c1)["credit"] == "100000"
        c2 = file(direct_vm, court, direct_charlie, sla, "2026-11-18T09:30Z", "2026-11-18T10:30Z", OTHER)
        page(direct_vm, url=OTHER, body=PAGE2)
        model(direct_vm, start="2026-11-18T09:00", end="2026-11-18T10:00", url=OTHER)
        assert court.assess(c2)["credit"] == "0"
        finalize_all(direct_vm, court, [c1, c2])
        at(direct_vm, "2026-12-01T00:00:00Z")
        st = court.close_month(sla, hx(direct_charlie), "2026-11")
        assert st["downtime_min"] == 255 and st["tier_pct"] == 25
        assert st["monthly_credit"] == "250000" and st["already_paid"] == "100000" and st["top_up"] == "150000"
        assert court.credit_of(hx(direct_charlie)) == "250000"

    def test_top_up_is_capped_by_free_funds(self, direct_vm, court, direct_bob, direct_charlie):
        direct_vm.sender = direct_bob
        direct_vm.value = 40_000
        sid = court.register_sla("Pull Requests", "global", [STATUS], 9990, FEE, TIERS, "degraded", True)
        direct_vm.value = 0
        c1, c2, _, _ = two_short_incidents(direct_vm, court, sid, direct_charlie)
        finalize_all(direct_vm, court, [c1, c2])
        at(direct_vm, "2026-12-01T00:00:00Z")
        st = court.close_month(sid, hx(direct_charlie), "2026-11")
        assert st["top_up"] == "40000" and st["capped"] is True
        assert court.get_sla(sid)["balance"] == "0"

    def test_quiet_month_meets_the_promise_and_pays_nothing(self, direct_vm, court, sla, direct_charlie):
        at(direct_vm, "2026-12-01T00:00:00Z")
        st = court.close_month(sla, hx(direct_charlie), "2026-10")
        assert st["claims"] == [] and st["downtime_min"] == 0 and st["uptime_bp"] == 10000
        assert st["promise_met"] is True and st["top_up"] == "0" and st["month_min"] == 31 * 24 * 60

    def test_claims_in_other_months_are_not_counted(self, direct_vm, court, sla, direct_charlie):
        c1, c2, _, _ = two_short_incidents(direct_vm, court, sla, direct_charlie)
        finalize_all(direct_vm, court, [c1, c2])
        at(direct_vm, "2026-12-01T00:00:00Z")
        pv = court.preview_month(sla, hx(direct_charlie), "2026-10")
        assert pv["claims"] == [] and pv["downtime_min"] == 0

    @pytest.mark.parametrize("month", ["2026-13", "2026/11", "nov", "1999-01", ""])
    def test_bad_month(self, direct_vm, court, sla, direct_charlie, month):
        with direct_vm.expect_revert("YYYY-MM"):
            court.preview_month(sla, hx(direct_charlie), month)

    def test_no_statement_yet(self, direct_vm, court, sla, direct_charlie):
        with direct_vm.expect_revert("no statement"):
            court.get_statement(sla, hx(direct_charlie), "2026-11")
