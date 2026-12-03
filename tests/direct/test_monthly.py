"""
Direct-mode tests for SLA Court monthly statements (close_month / preview_month /
get_statement) and the two rules added after steward review (Dec 2026):

1. WHEN A MONTH IS FINAL. Claims for a month may be filed until 30 days after it
   ends. Before that only the customer can close the month (which waives later
   claims); after it anyone can. Once a statement exists or the deadline has
   passed, file_claim refuses windows that start in the month, so a statement can
   never be missing an eligible claim.

2. INCIDENT CREDITS ARE ADVANCES ON THE MONTHLY AMOUNT. A claim is awarded
   schedule(final minutes + this claim) - credits already paid on final claims,
   so the incident credits of a month add up to exactly the monthly schedule and
   can never exceed it (two 60-minute outages pay 10 % once, not twice).
"""

import pytest

from test_sla_court import (FEE, INCIDENT, OTHER, PAGE, STATUS, TIERS, at, court, file, hx, model,  # noqa: F401
                            page, sent, sla)

THIRD = "https://status.example.com/incidents/ghi789"
PAGE2 = ("Incident with Pull Requests. Resolved - Between 09:00 and 10:00 UTC pull request pages failed to load. "
         "Investigating - Nov 18, 09:02 UTC. This incident affected: Pull Requests.")
PAGE3 = ("Incident with Pull Requests. Resolved - Between 14:00 and 15:00 UTC pull requests were slow to open. "
         "Investigating - Nov 25, 14:03 UTC. This incident affected: Pull Requests.")


def run_claim(vm, court, who, sid, start, end, url, body, m_start, m_end, when, finalize=True):
    """File at `when`, assess, and (by default) finalize 6 minutes later (challenge window is 5)."""
    at(vm, when)
    cid = file(vm, court, who, sid, start, end, url)
    vm.clear_mocks()
    page(vm, url=url, body=body)
    model(vm, start=m_start, end=m_end, url=url)
    r = court.assess(cid)
    if finalize:
        at(vm, when[:14] + "%02d" % (int(when[14:16]) + 6) + when[16:])
        court.finalize(cid)
    return cid, r


def first(vm, court, who, sid, minutes, finalize=True, when="2026-11-20T12:00:00Z"):
    """Nov 16 incident (11:30-16:00 on the page); the claimed window fixes the overlap."""
    end = {30: "2026-11-16T16:30Z", 60: "2026-11-16T13:00Z", 225: "2026-11-16T15:45Z"}[minutes]
    start = {30: "2026-11-16T15:30Z", 60: "2026-11-16T12:00Z", 225: "2026-11-16T12:00Z"}[minutes]
    return run_claim(vm, court, who, sid, start, end, INCIDENT, PAGE, "2026-11-16T11:30", "2026-11-16T16:00",
                     when, finalize)


def second(vm, court, who, sid, minutes, finalize=True, when="2026-11-20T12:10:00Z"):
    """Nov 18 incident (09:00-10:00)."""
    start = {30: "2026-11-18T09:30Z", 60: "2026-11-18T09:00Z"}[minutes]
    end = {30: "2026-11-18T10:30Z", 60: "2026-11-18T10:00Z"}[minutes]
    return run_claim(vm, court, who, sid, start, end, OTHER, PAGE2, "2026-11-18T09:00", "2026-11-18T10:00",
                     when, finalize)


def third(vm, court, who, sid, when, finalize=True):
    """Nov 25 incident (14:00-15:00), 60 minutes."""
    return run_claim(vm, court, who, sid, "2026-11-25T14:00Z", "2026-11-25T15:00Z", THIRD, PAGE3,
                     "2026-11-25T14:00", "2026-11-25T15:00", when, finalize)


class TestAdvances:
    def test_short_incidents_add_up_and_the_second_one_carries_the_credit(self, direct_vm, court, sla, direct_charlie):
        c1, r1 = first(direct_vm, court, direct_charlie, sla, 30)
        assert r1["record"]["minutes"] == 30 and r1["credit"] == "0"          # 30 min alone is under the tier
        c2, r2 = second(direct_vm, court, direct_charlie, sla, 30)
        assert r2["record"]["minutes"] == 30 and r2["credit"] == "100000"     # 60 min in the month -> 10 %
        cust = hx(direct_charlie)
        pv = court.preview_month(sla, cust, "2026-11")
        assert pv["claims"] == [c1, c2] and pv["pending"] == []
        assert pv["downtime_min"] == 60 and pv["month_min"] == 30 * 24 * 60
        assert pv["tier_pct"] == 10 and pv["monthly_credit"] == str(FEE // 10)
        assert pv["already_paid"] == "100000" and pv["top_up_due"] == "0"
        assert pv["uptime_bp"] == 9986 and pv["promise_met"] is False
        assert court.credit_of(cust) == "100000"

    def test_overpayment_case_two_incidents_that_each_reach_the_tier(self, direct_vm, court, sla, direct_charlie):
        """60 min + 60 min. Each alone is 'over 43 min -> 10 %'. Paying both would be 20 % of the fee
        while the month's 120 minutes earn only 10 %. The second claim is therefore awarded 0."""
        assert court.quote(sla, "CONFIRMED", 60, "degraded") == "100000"      # what one 60-min incident is worth alone
        c1, r1 = first(direct_vm, court, direct_charlie, sla, 60)
        assert r1["record"]["minutes"] == 60 and r1["credit"] == "100000"
        c2, r2 = second(direct_vm, court, direct_charlie, sla, 60)
        assert r2["record"]["verdict"] == "CONFIRMED" and r2["record"]["minutes"] == 60
        assert r2["credit"] == "0" and r2["capped"] is False                  # not capped: nothing more is owed
        cust = hx(direct_charlie)
        assert court.credit_of(cust) == "100000"
        direct_vm.sender = direct_charlie
        at(direct_vm, "2026-12-02T00:00:00Z")
        st = court.close_month(sla, cust, "2026-11")
        assert st["downtime_min"] == 120 and st["tier_pct"] == 10
        assert st["monthly_credit"] == "100000" and st["already_paid"] == "100000" and st["top_up"] == "0"
        assert court.credit_of(cust) == "100000"                              # 10 % in total, never 20 %
        s = court.get_sla(sla)
        assert s["paid"] == "100000" and s["balance"] == "400000" and s["encumbered"] == "0"

    def test_three_incidents_never_pay_more_than_the_monthly_schedule(self, direct_vm, court, sla, direct_charlie):
        _, r1 = first(direct_vm, court, direct_charlie, sla, 60)
        _, r2 = second(direct_vm, court, direct_charlie, sla, 60)
        _, r3 = third(direct_vm, court, direct_charlie, sla, "2026-11-26T12:00:00Z")
        assert [r1["credit"], r2["credit"], r3["credit"]] == ["100000", "0", "0"]     # 180 min is still the 10 % tier
        pv = court.preview_month(sla, hx(direct_charlie), "2026-11")
        assert pv["downtime_min"] == 180 and pv["monthly_credit"] == pv["already_paid"] == "100000"

    def test_monthly_total_reaching_a_higher_tier_is_paid_as_the_difference(self, direct_vm, court, sla, direct_charlie):
        # 225 min (10 %) then 30 min: 255 min > 240 -> 25 % for the month -> the second claim adds 15 %
        _, r1 = first(direct_vm, court, direct_charlie, sla, 225)
        assert r1["credit"] == "100000"
        _, r2 = second(direct_vm, court, direct_charlie, sla, 30)
        assert r2["credit"] == "150000"
        cust = hx(direct_charlie)
        direct_vm.sender = direct_charlie
        at(direct_vm, "2026-12-01T00:00:00Z")
        st = court.close_month(sla, cust, "2026-11")
        assert st["downtime_min"] == 255 and st["tier_pct"] == 25
        assert st["monthly_credit"] == "250000" and st["already_paid"] == "250000" and st["top_up"] == "0"
        assert court.credit_of(cust) == "250000"

    def test_one_claim_of_a_month_is_assessed_at_a_time(self, direct_vm, court, sla, direct_charlie):
        c1, _ = first(direct_vm, court, direct_charlie, sla, 60, finalize=False)
        c2 = file(direct_vm, court, direct_charlie, sla, "2026-11-18T09:00Z", "2026-11-18T10:00Z", OTHER)
        with direct_vm.expect_revert(f"claim #{c1} of the same month is still in its challenge window"):
            court.assess(c2)
        at(direct_vm, "2026-11-20T12:06:00Z")
        court.finalize(c1)
        direct_vm.clear_mocks()
        page(direct_vm, url=OTHER, body=PAGE2)
        model(direct_vm, start="2026-11-18T09:00", end="2026-11-18T10:00", url=OTHER)
        assert court.assess(c2)["credit"] == "0"

    def test_appeal_recomputes_the_advance_against_final_claims_only(self, direct_vm, court, sla, direct_charlie):
        first(direct_vm, court, direct_charlie, sla, 30)                      # final, 30 min, paid 0
        c2, r2 = second(direct_vm, court, direct_charlie, sla, 30, finalize=False)
        assert r2["credit"] == "100000"
        direct_vm.clear_mocks()
        page(direct_vm, url=OTHER, body=PAGE2)
        model(direct_vm, status="NOT_FOUND", url=OTHER)                       # the appeal round finds no incident
        direct_vm.sender = direct_charlie
        r = court.appeal(c2)
        assert r["record"]["verdict"] != "CONFIRMED" and r["credit"] == "0"
        assert court.get_sla(sla)["encumbered"] == "0"

    def test_a_capped_advance_is_made_up_by_the_closing_top_up(self, direct_vm, court, direct_bob, direct_charlie):
        direct_vm.sender = direct_bob
        direct_vm.value = 40_000
        sid = court.register_sla("Pull Requests", "global", [STATUS], 9990, FEE, TIERS, "degraded", True)
        direct_vm.value = 0
        first(direct_vm, court, direct_charlie, sid, 30)
        _, r2 = second(direct_vm, court, direct_charlie, sid, 30)
        assert r2["credit"] == "40000" and r2["capped"] is True               # owed 100000, pool had 40000
        direct_vm.sender = direct_bob
        direct_vm.value = 500_000
        court.top_up(sid)                                                     # the provider refills the pool
        direct_vm.value = 0
        direct_vm.sender = direct_charlie
        at(direct_vm, "2026-12-01T00:00:00Z")
        st = court.close_month(sid, hx(direct_charlie), "2026-11")
        assert st["monthly_credit"] == "100000" and st["already_paid"] == "40000"
        assert st["top_up"] == "60000" and st["capped"] is False
        assert court.credit_of(hx(direct_charlie)) == "100000"

    def test_claims_in_other_months_are_separate(self, direct_vm, court, sla, direct_charlie):
        first(direct_vm, court, direct_charlie, sla, 60)
        second(direct_vm, court, direct_charlie, sla, 60)
        pv = court.preview_month(sla, hx(direct_charlie), "2026-10")
        assert pv["claims"] == [] and pv["downtime_min"] == 0


class TestMonthFinality:
    def test_nobody_but_the_customer_can_close_before_the_filing_deadline(self, direct_vm, court, sla, direct_charlie,
                                                                         direct_alice):
        first(direct_vm, court, direct_charlie, sla, 60)
        cust = hx(direct_charlie)
        with direct_vm.expect_revert("has not ended"):
            court.close_month(sla, cust, "2026-11")
        at(direct_vm, "2026-12-01T00:00:00Z")
        pv = court.preview_month(sla, cust, "2026-11")
        assert pv["filing_deadline"] == "2026-12-31T00:00Z" and pv["final"] is False and pv["accepting_claims"] is True
        direct_vm.sender = direct_alice
        with direct_vm.expect_revert("can still be filed until 2026-12-31T00:00Z"):
            court.close_month(sla, cust, "2026-11")
        at(direct_vm, "2026-12-30T23:59:00Z")
        with direct_vm.expect_revert("only the customer can close before then"):
            court.close_month(sla, cust, "2026-11")

    def test_late_filing_before_the_deadline_is_in_the_statement(self, direct_vm, court, sla, direct_charlie,
                                                                 direct_alice):
        """An eligible November claim filed on Dec 10 cannot be left out: nobody else could have
        closed November before Dec 31, and when it is closed the late claim is counted."""
        c1, _ = first(direct_vm, court, direct_charlie, sla, 30)
        c3, r3 = third(direct_vm, court, direct_charlie, sla, "2026-12-10T09:00:00Z")
        assert r3["record"]["minutes"] == 60 and r3["credit"] == "100000"     # 30 + 60 = 90 min -> 10 %
        cust = hx(direct_charlie)
        at(direct_vm, "2026-12-31T00:00:00Z")
        direct_vm.sender = direct_alice                                       # after the deadline anyone may close
        st = court.close_month(sla, cust, "2026-11")
        assert st["claims"] == [c1, c3] and st["downtime_min"] == 90
        assert st["closed_early"] is False and st["filing_deadline"] == "2026-12-31T00:00Z" and st["final"] is True
        assert st["monthly_credit"] == "100000" and st["already_paid"] == "100000" and st["top_up"] == "0"
        assert court.get_statement(sla, cust, "2026-11") == st
        with direct_vm.expect_revert("already closed"):
            court.close_month(sla, cust, "2026-11")

    def test_filing_after_the_deadline_is_refused_even_with_no_statement(self, direct_vm, court, sla, direct_charlie):
        at(direct_vm, "2026-12-31T00:00:00Z")                                 # the deadline instant itself is too late
        direct_vm.sender = direct_charlie
        with direct_vm.expect_revert("filing deadline passed: claims for 2026-11 closed on 2026-12-31T00:00Z"):
            court.file_claim(sla, "2026-11-25T14:00Z", "2026-11-25T15:00Z", "", THIRD)
        at(direct_vm, "2026-12-30T23:59:00Z")                                 # one minute earlier it is accepted
        assert court.file_claim(sla, "2026-11-25T14:00Z", "2026-11-25T15:00Z", "", THIRD) >= 1

    def test_customer_can_close_early_and_that_makes_the_month_final(self, direct_vm, court, sla, direct_charlie):
        c1, _ = first(direct_vm, court, direct_charlie, sla, 60)
        cust = hx(direct_charlie)
        at(direct_vm, "2026-12-02T00:00:00Z")
        direct_vm.sender = direct_charlie
        st = court.close_month(sla, cust, "2026-11")
        assert st["closed_early"] is True and st["claims"] == [c1]
        pv = court.preview_month(sla, cust, "2026-11")
        assert pv["final"] is True and pv["accepting_claims"] is False
        # a later November claim is refused, although the 30-day filing period has not run out
        with direct_vm.expect_revert("month 2026-11 is final: its statement is closed"):
            court.file_claim(sla, "2026-11-25T14:00Z", "2026-11-25T15:00Z", "", THIRD)
        # December is unaffected
        assert court.file_claim(sla, "2026-12-01T00:30Z", "2026-12-01T01:30Z", "", THIRD) >= 1

    def test_a_claim_that_is_not_final_blocks_the_statement(self, direct_vm, court, sla, direct_charlie):
        first(direct_vm, court, direct_charlie, sla, 30)
        c2, _ = second(direct_vm, court, direct_charlie, sla, 30, finalize=False)
        cust = hx(direct_charlie)
        at(direct_vm, "2027-01-02T00:00:00Z")
        assert court.preview_month(sla, cust, "2026-11")["pending"] == [c2]
        with direct_vm.expect_revert(f"claims not final yet: #{c2}"):
            court.close_month(sla, cust, "2026-11")
        court.finalize(c2)
        assert court.close_month(sla, cust, "2026-11")["claims"][-1] == c2

    def test_a_filed_but_unassessed_claim_also_blocks_the_statement(self, direct_vm, court, sla, direct_charlie):
        cid = file(direct_vm, court, direct_charlie, sla)
        at(direct_vm, "2027-01-02T00:00:00Z")
        with direct_vm.expect_revert(f"claims not final yet: #{cid}"):
            court.close_month(sla, hx(direct_charlie), "2026-11")

    def test_quiet_month_meets_the_promise_and_pays_nothing(self, direct_vm, court, sla, direct_charlie, direct_alice):
        at(direct_vm, "2026-12-01T00:00:00Z")                                 # October's deadline: Nov 1 + 30 days
        direct_vm.sender = direct_alice
        st = court.close_month(sla, hx(direct_charlie), "2026-10")
        assert st["claims"] == [] and st["downtime_min"] == 0 and st["uptime_bp"] == 10000
        assert st["promise_met"] is True and st["top_up"] == "0" and st["month_min"] == 31 * 24 * 60
        assert st["closed_early"] is False

    @pytest.mark.parametrize("month", ["2026-13", "2026/11", "nov", "1999-01", ""])
    def test_bad_month(self, direct_vm, court, sla, direct_charlie, month):
        with direct_vm.expect_revert("YYYY-MM"):
            court.preview_month(sla, hx(direct_charlie), month)

    def test_no_statement_yet(self, direct_vm, court, sla, direct_charlie):
        with direct_vm.expect_revert("no statement"):
            court.get_statement(sla, hx(direct_charlie), "2026-11")

    def test_stats_publish_the_filing_period(self, court):
        assert court.stats()["filing_days"] == 30 and court.stats()["schema"] == "slacourt.v2.1"
