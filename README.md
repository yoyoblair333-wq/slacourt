# SLA Court

Parametric SLA credits for internet and cloud outages, decided by GenLayer validator consensus.

A provider (or a reseller) funds a credit pool and registers an SLA. When a customer files a claim for an incident window, every GenLayer validator reads the provider's own public status page, and they must agree on one exact incident record. A fixed schedule in plain code turns that record into a credit. No ticket queue, no argument about whether the outage "counts".

- Live app: https://yoyoblair333-wq.github.io/slacourt/
- Live contract (studionet): `0x8C75bF4119BA8ae6875E62705Bde3bDAb7DF5f2a`
- Live evidence: [docs/LIVE_EVIDENCE.md](docs/LIVE_EVIDENCE.md)

## Who it is for

- **Businesses that pay for internet, hosting or cloud services** and are owed SLA credits after outages, but rarely claim them because the process is manual and the provider decides.
- **Resellers and managed-service providers** who promise their own customers an SLA on top of someone else's service, and want a credit process that is automatic, funded up front and checkable.

## How it works

1. **Register.** The provider calls `register_sla` with: service name (e.g. `Pull Requests`), region, 1 to 3 public status-page URLs, monthly uptime promise in basis points (`9990` = 99.90 %), the monthly fee, and a credit schedule such as `[[43,10],[240,25]]` (over 43 min: 10 % of the fee; over 240 min: 25 %). The value sent with the call funds the pool. `top_up` adds funds; `withdraw` takes back only unreserved funds.
2. **File.** A customer calls `file_claim(sla_id, start, end, region, evidence_url)` with a UTC window (`YYYY-MM-DDTHH:MMZ`). `evidence_url` is optional; if given it must be on the same host as a registered status page (e.g. one incident page on that status site).
3. **Assess (consensus).** Anyone calls `assess`. Each validator fetches the page(s) itself, its model reports the incident's start, end and severity, and deterministic code reduces that to the canonical record. The credit is computed and reserved in the pool.
4. **Challenge window.** For `challenge_minutes` (set at deploy) the customer or the provider can `appeal` once; the consensus round runs again and the window restarts.
5. **Finalize.** After the window, anyone calls `finalize`. The reserved credit moves from the pool to the customer's credit balance; `withdraw_credit` sends it.

## How consensus is used (exactly what validators compare)

Each validator, on its own copy of the page:

1. Fetches the page. Not 2xx, too large, not HTML/text, or empty: the source is `UNREADABLE`.
2. Checks deterministically that the service name (and the region, unless `global`) appears in the page text. If not: `NO_INCIDENT`.
3. Asks its model for `{"status", "start_utc", "end_utc", "severity"}` (status one of `FOUND`, `NOT_FOUND`, `AMBIGUOUS`, `UNREADABLE`; severity `degraded` or `outage`). An unparseable reply is treated as `AMBIGUOUS`.
4. Reduces that with code (`canonicalize`) to the **canonical record**:

```json
{"verdict": "CONFIRMED | NO_OVERLAP | NO_INCIDENT | AMBIGUOUS | UNREADABLE",
 "overlaps": true,
 "minutes": 225,
 "severity": "degraded | outage | none"}
```

`minutes` is the overlap between the incident and the claimed window, **rounded down to 15 minutes**. With several sources, `combine` requires every `CONFIRMED` source to match exactly, otherwise the result is `AMBIGUOUS`.

The validator accepts the leader's result only if its own canonical record is **exactly equal** on all four fields (`mine == leader["record"]`). There is no tolerance band: we never accept two different values that could lead to two different payouts. The model's raw timestamps are not compared; they only feed the deterministic reduction. Because the claimed window clips the incident, two honest readings of a page (for example "first update 11:59 to resolved 16:26" versus the stated impact window "09:30 to 15:55") give the same canonical record whenever the claimed window lies inside both, which is what happened in the live run.

The payout is `credit_for(record, tiers, min_severity, monthly_fee)`: the highest tier whose threshold the confirmed minutes exceed, as a percentage of the monthly fee, and 0 unless the verdict is `CONFIRMED` and the severity is at least `min_severity`. The model never sees the schedule or the fee.

**Fail closed:** an unreadable page, a page that does not name the service, an unclear or unparseable model reply, or sources that disagree all give a non-`CONFIRMED` verdict and a credit of 0. Validators that cannot agree produce no decision at all, and nothing is reserved or paid.

## State design

- `SLA`: provider, service, region, status-page URLs, `uptime_bp`, `monthly_fee`, `tiers`, `min_severity`, `open_enrollment`, and the pool: `balance`, `encumbered` (reserved for assessed, unfinalized claims), `paid`.
- `Claim`: SLA, customer, window, region, evidence URL, status (`FILED`, `ASSESSED`, `FINAL`), canonical record, credit, `capped`, appeals used, timestamps. The leader's per-source reading is stored next to it for transparency.
- `credits[customer]`: finalized credit waiting to be withdrawn.

Pool rules: a reservation is `min(credit, balance - encumbered)`, so the pool cannot go negative (`capped` marks a claim the pool could not fully cover). An appeal releases the old reservation before making the new one. The provider can withdraw only `balance - encumbered`.

One claim per incident per customer: the same incident page cannot be claimed twice by one customer, and one customer's windows on one SLA must be at least 24 h apart (so an incident cannot be split into several smaller claims). The provider cannot claim on its own SLA. With `open_enrollment = False`, only customers the provider `enroll`s can claim.

## Quickstart

```bash
pip install -r requirements-dev.txt          # genlayer-test, genvm-linter, pytest, genlayer-py
genvm-lint check contracts/sla_court.py      # lint
pytest tests/direct -q                       # 90 direct-mode tests

# live run on studionet (free throwaway keys, kept in .slacourt/, gitignored)
python scripts/live_run.py                   # deploy, register, file, assess, finalize, withdraw
python scripts/evidence.py --web-file 0x.. --web-assess 0x..   # re-read chain, render docs/LIVE_EVIDENCE.md

# web app (GitHub Pages serves /docs)
cd web && npm install && npm run build       # bundles web/app.src.js -> docs/app.js
```

## Tests

`tests/direct/test_sla_court.py` runs the contract in the real GenVM Python SDK (direct mode) with status pages and the model mocked. It covers registration checks, the full claim → assess → window → finalize → withdraw flow, tier boundaries and the 15-minute floor, and the adversarial cases: window outside any incident (0), unreadable page (0), page that does not name the service (0), bad or ambiguous model replies (0), conflicting sources (`AMBIGUOUS`), duplicate and split claims rejected, provider cannot withdraw reserved funds, pool cannot overdraw (second claim capped), the appeal flow, and consensus: `run_validator` replays a validator that read different minutes or severity, could not read the page, or got a forged leader result, and checks that it disagrees.

## Live evidence

On studionet the contract assessed a real GitHub status incident (*Incident with Pull Requests*, 16 Nov 2026, https://www.githubstatus.com/incidents/2zfqmghmg3s3). Validators agreed on `CONFIRMED, 225 min, degraded` for the claimed window 12:00-15:45 UTC, the schedule paid 10 % of a 1 GEN fee (0.1 GEN) after the challenge window, and a second claim on the same page for a window after the incident ended was agreed as `NO_OVERLAP` with 0 credit. A third claim was filed and assessed from the web app. Every transaction hash is in [docs/LIVE_EVIDENCE.md](docs/LIVE_EVIDENCE.md).

## v2: monthly SLA statements

Real SLAs are measured over a calendar month: four 20-minute outages breach a 99.9 % promise even though no single one does. v1 paid per incident only, so short incidents never added up. v2 adds `close_month(sla_id, customer, "YYYY-MM")`:

- It counts the customer's **FINAL** claims whose window starts in that month. It refuses while any of them is still `FILED` or `ASSESSED`, so a statement never counts a claim that can still change.
- It sums the confirmed minutes at or above the SLA's `min_severity`, using the canonical records validators already agreed on. It applies the **same credit schedule to the monthly total** and measures uptime against the real length of the month (28 to 31 days). The result is `uptime_bp` and `promise_met`.
- It credits `monthly credit - per-incident credits already paid` (never negative, capped by the pool's free funds) straight to the customer's withdrawable balance. Nothing is paid twice. (v2.1 below tightens this: incident credits can no longer exceed the monthly credit in the first place.)
- It runs no model and no consensus round. It is plain integer code over records that are already final, so anyone may call it once the month is over, and only once per customer per month. `preview_month` shows the numbers before closing; `get_statement` reads them back.

**Live on studionet** (contract [`0x914422017ebaC67Ce486E808D4C37B0C6FFeA840`](https://explorer-studio.genlayer.com/address/0x914422017ebaC67Ce486E808D4C37B0C6FFeA840)). Two 30-minute October incidents on the Northwind Cloud demo status page (a clearly labelled, fictional provider) each paid **0** on their own, because the first tier is "over 43 min". `close_month(..., "2026-10")` counted **60 min**, measured **99.86 %** against the 99.90 % promise, and credited the **10 % tier (0.2 GEN)**. Closing before the claims were final, closing the current month, and closing the same month twice all reverted on-chain. Every transaction: [docs/LIVE_EVIDENCE_V2.md](docs/LIVE_EVIDENCE_V2.md). 13 new direct-mode tests ([tests/direct/test_monthly.py](tests/direct/test_monthly.py)), 81 in total.

## v2.1: when a month is final, and how incident credits reconcile with the monthly amount

**v2.1 is deployed on studionet** at [`0x398cA9A6b69236FB8D0ac436518Ba499845B7D4f`](https://explorer-studio.genlayer.com/address/0x398cA9A6b69236FB8D0ac436518Ba499845B7D4f) (its `stats` view returns `schema: slacourt.v2.1`, `filing_days: 30`; record in [docs/live_v2/v2_1_deploy.json](docs/live_v2/v2_1_deploy.json)). The month-finality and advance rules below are exercised in direct-mode tests; the earlier end-to-end live run above was made on the v2 contract.

Two corrections made after steward review (December 3, 2026). Both are in `contracts/sla_court.py` and covered by [tests/direct/test_monthly.py](tests/direct/test_monthly.py).

**1. A month has a defined, enforced finality.**

- A claim belongs to the calendar month (UTC) its window starts in.
- Claims for a month can be filed until **30 days after the month ends** (`FILING_DAYS`). `file_claim` refuses later ones: `filing deadline passed: claims for 2026-11 closed on 2026-12-31T00:00Z`.
- Until that deadline, only the customer can call `close_month`; doing so waives further claims for the month (`closed_early: true` on the statement). After the deadline anyone can.
- `close_month` is refused while any claim of the month is not `FINAL`.
- Once a statement exists, `file_claim` refuses every window that starts in that month: `month 2026-11 is final: its statement is closed`.

So a statement always contains every eligible claim, and no eligible claim can arrive after it. In v2 anyone could close a month the moment it ended, and a claim filed afterwards (allowed for up to 400 days) was left out for good.

**2. An incident credit is an advance on the monthly amount, so the two can never disagree.**

The monthly schedule applied to the month's total confirmed downtime is the only entitlement. When a claim is assessed it is awarded

    schedule(minutes of the month's FINAL claims + this claim) - credits already paid on the month's FINAL claims

never below zero, capped by the pool's free funds. To keep the sum exact, a customer's claims of one month are assessed one at a time (a claim cannot be assessed while another claim of the same month is in its challenge window).

| Month's incidents (schedule: over 43 min 10 %, over 240 min 25 %) | v2 paid | v2.1 pays |
|---|---|---|
| 60 min, then 60 min | 10 % + 10 % = 20 %, although 120 min is the 10 % tier | 10 % + 0 % = 10 % |
| 30 min, then 30 min | 0 + 0, then 10 % at `close_month` | 0 + 10 % (the second claim carries it) |
| 225 min, then 30 min | 10 % + 0, then 15 % at `close_month` | 10 % + 15 % |

In v2 the first row overpaid: `close_month` computed `max(0, monthly - paid)` and silently ignored that the incidents had already paid more than the month was worth. In v2.1 the incident credits of a month always add up to exactly what the monthly schedule gives for the downtime confirmed so far. The closing top-up is only above zero when the pool could not cover an advance in full at the time, and `close_month` reverts if advances ever exceeded the monthly credit (unreachable by construction).

Tests for the two cases named in the review: `test_late_filing_before_the_deadline_is_in_the_statement`, `test_filing_after_the_deadline_is_refused_even_with_no_statement`, `test_customer_can_close_early_and_that_makes_the_month_final`, `test_overpayment_case_two_incidents_that_each_reach_the_tier`, `test_three_incidents_never_pay_more_than_the_monthly_schedule`. 90 direct-mode tests in total (18 in `test_monthly.py`).

The studionet deployment linked above is v2, before this correction.

## Limitations

- Testnet only. GEN on studionet has no value. On studionet, the transfer that `withdraw_credit` sends to a plain wallet is reported as not credited to that wallet (see the live evidence); the contract ledger is correct.
- Per-incident credits are advances on the monthly amount and are paid as claims finalize; `close_month` only tops up what a short pool could not cover (v2.1). A claim counts toward the month its window starts in, and a customer's claims of one month are assessed one at a time.
- Severity has two buckets. A page that is unclear about severity can make validators disagree, which means no decision rather than a wrong one.
- Status pages are written by the provider. SLA Court checks what the provider publicly admitted; it cannot see outages the provider never posted.
- Status pages whose incident list is loaded by JavaScript need a specific incident page as `evidence_url`.
- The web app signs with a burner key stored in the browser; it is for trying the testnet, not for holding funds.
- Not reviewed by an auditor.

## License

MIT, see [LICENSE](LICENSE).

## Build your own on GenLayer

New to GenLayer? Intelligent Contracts are plain Python that can read the web and use an LLM, with validators agreeing on the result. The quickest start is [GenLayer Studio](https://studio.genlayer.com) (runs in the browser, no setup), and a full walkthrough of one of these contracts is on [dev.to](https://dev.to/yoyoblair333wq/i-built-price-protection-that-pays-out-when-ai-validators-agree-on-a-web-page-22h0).

GenLayer's builder program tracks contributions on its portal. If you join, you can use my referral link: https://portal.genlayer.foundation/?ref=JTR01FHP (disclosure: I get referral credit if you sign up and ship something).
