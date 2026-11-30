# Live evidence

Rendered by `glkit evidence` from the live-run JSON, which the run script wrote from chain data. Test-network GEN has no value; all keys are throwaway test keys.

Network: Genlayer Studio Network

## Contracts

| Deploy step | Address |
|---|---|
| deploy_sla_court_v2 | [`0x914422017ebaC67Ce486E808D4C37B0C6FFeA840`](https://explorer-studio.genlayer.com/address/0x914422017ebaC67Ce486E808D4C37B0C6FFeA840) |

## Roles (throwaway keys)

| Role | Address |
|---|---|
| provider | `0xdE53eA8600F7146DFB298536350320BE229E2773` |
| customer | `0xa32Dbbacd53CF2FC9433Ac52497CC50441E53d7e` |

## Transactions

| # | Step | Tx | Status | Consensus | Leader execution | Votes | Contract error |
|---|---|---|---|---|---|---|---|
| 1 | deploy_sla_court_v2 | [`0x076ed045…d5ff46`](https://explorer-studio.genlayer.com/tx/0x076ed045cc9930a125cb7fbe6ec292c71bf88077077f31f8339450681fd5ff46) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 4, idle 1 |  |
| 2 | register_sla | [`0x45753bee…b486da`](https://explorer-studio.genlayer.com/tx/0x45753bee9c173ce90bf1c2a0814fea57b7fbb6e6ca7bf46d0325fb6ca7b486da) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 3, idle 2 |  |
| 3 | file_claim_oct_07 | [`0xd381ed5f…5b51bb`](https://explorer-studio.genlayer.com/tx/0xd381ed5fb9decc854f0f02e3f1198c0996016d5a95d8885ebd44d6f9605b51bb) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 4, idle 1 |  |
| 4 | assess_claim_oct_07 | [`0x97eb62aa…d49cc4`](https://explorer-studio.genlayer.com/tx/0x97eb62aab0451c187893725b6c7afb49638e3ff945638822db38f20d2ed49cc4) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 3, idle 2 |  |
| 5 | file_claim_oct_21 | [`0x5a08c02a…f620a1`](https://explorer-studio.genlayer.com/tx/0x5a08c02ad3510b58bf90c446d2187b6c5a9be8c011bfc9cbfa498db8a4f620a1) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 3, idle 2 |  |
| 6 | assess_claim_oct_21 | [`0x0781a3c1…c14e12`](https://explorer-studio.genlayer.com/tx/0x0781a3c19a24205f0bd801cf7d657dcbc3a6b17d599238865fc3babb70c14e12) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 3, idle 2 |  |
| 7 | close_month_before_final_must_revert | [`0x29c141a0…2add62`](https://explorer-studio.genlayer.com/tx/0x29c141a02426c582d46154035bac00225aec421cf90817c0220a60f01f2add62) | decided/accepted | MAJORITY_AGREE | ERROR | agree 3, idle 2 | [EXPECTED] claims not final yet: #1, #2 |
| 8 | close_current_month_must_revert | [`0x68041593…80cd76`](https://explorer-studio.genlayer.com/tx/0x68041593d911f3cf33830e1079dc0eaf3f0ead0ce7c0323dea8e0143e780cd76) | decided/accepted | MAJORITY_AGREE | ERROR | agree 3, idle 2 | [EXPECTED] the month has not ended yet |
| 9 | finalize_claim_1 | [`0xa20ec5d7…f19647`](https://explorer-studio.genlayer.com/tx/0xa20ec5d75f8e1d415f873e1b8d5dfa0e881994b90f0f1b3349367e77fbf19647) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 4, idle 1 |  |
| 10 | finalize_claim_2 | [`0x862e94ff…d685f4`](https://explorer-studio.genlayer.com/tx/0x862e94ff58702f8c6f480dc2b704597c3e8a6176d53b6c2e02b247cca4d685f4) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 3, idle 2 |  |
| 11 | close_month_2026_10 | [`0x3f51f713…e3d629`](https://explorer-studio.genlayer.com/tx/0x3f51f7132f3ec02483726d2f68af0e425402c89aaed1de68c75385700de3d629) | decided/accepted | MAJORITY_AGREE | SUCCESS | agree 3, idle 2 |  |
| 12 | close_month_twice_must_revert | [`0x538ec0b3…8ab684`](https://explorer-studio.genlayer.com/tx/0x538ec0b3358c808975624e8442421577f6a165405468a4bfc87fbb135d8ab684) | decided/accepted | MAJORITY_AGREE | ERROR | agree 3, idle 2 | [EXPECTED] statement already closed for this month |

## State read back from the contracts

### sla

```json
{
 "allowed_downtime_min_x10": 432,
 "balance": "3000000000000000000",
 "claims": 0,
 "created_at": "2026-11-30T05:57:01Z",
 "encumbered": "0",
 "free": "3000000000000000000",
 "id": 1,
 "min_severity": "degraded",
 "monthly_fee": "2000000000000000000",
 "open_enrollment": true,
 "paid": "0",
 "provider": "0xdE53eA8600F7146DFB298536350320BE229E2773",
 "region": "global",
 "service": "Object Storage",
 "tiers": [
  [
   43,
   10
  ],
  [
   240,
   25
  ]
 ],
 "uptime_bp": 9990,
 "urls": [
  "https://yoyoblair333-wq.github.io/slacourt-demo/"
 ]
}
```

### after_assess_claim_oct_07

```json
{
 "appeals": 0,
 "assessed_at": "2026-11-30T05:57:25Z",
 "capped": false,
 "challenge_ends": "2026-11-30T06:00:25Z",
 "credit": "0",
 "customer": "0xa32Dbbacd53CF2FC9433Ac52497CC50441E53d7e",
 "details": [
  {
   "end_utc": "2026-10-07T14:40",
   "severity": "degraded",
   "start_utc": "2026-10-07T14:10",
   "status": "FOUND",
   "url": "https://yoyoblair333-wq.github.io/slacourt-demo/incidents/oct-07.html"
  }
 ],
 "end": "2026-10-07T15:00Z",
 "evidence_url": "https://yoyoblair333-wq.github.io/slacourt-demo/incidents/oct-07.html",
 "filed_at": "2026-11-30T05:57:13Z",
 "finalized_at": "",
 "id": 1,
 "record": {
  "minutes": 30,
  "overlaps": true,
  "severity": "degraded",
  "verdict": "CONFIRMED"
 },
 "region": "global",
 "sla_id": 1,
 "start": "2026-10-07T14:00Z",
 "status": "ASSESSED"
}
```

### after_assess_claim_oct_21

```json
{
 "appeals": 0,
 "assessed_at": "2026-11-30T05:57:52Z",
 "capped": false,
 "challenge_ends": "2026-11-30T06:00:52Z",
 "credit": "0",
 "customer": "0xa32Dbbacd53CF2FC9433Ac52497CC50441E53d7e",
 "details": [
  {
   "end_utc": "2026-10-21T09:35",
   "severity": "degraded",
   "start_utc": "2026-10-21T09:00",
   "status": "FOUND",
   "url": "https://yoyoblair333-wq.github.io/slacourt-demo/incidents/oct-21.html"
  }
 ],
 "end": "2026-10-21T09:45Z",
 "evidence_url": "https://yoyoblair333-wq.github.io/slacourt-demo/incidents/oct-21.html",
 "filed_at": "2026-11-30T05:57:42Z",
 "finalized_at": "",
 "id": 2,
 "record": {
  "minutes": 30,
  "overlaps": true,
  "severity": "degraded",
  "verdict": "CONFIRMED"
 },
 "region": "global",
 "sla_id": 1,
 "start": "2026-10-21T08:45Z",
 "status": "ASSESSED"
}
```

### preview_2026_10

```json
{
 "already_paid": "0",
 "claims": [
  1,
  2
 ],
 "customer": "0xa32Dbbacd53CF2FC9433Ac52497CC50441E53d7e",
 "downtime_min": 60,
 "month": "2026-10",
 "month_ends": "2026-11-01T00:00Z",
 "month_min": 44640,
 "monthly_credit": "200000000000000000",
 "pending": [],
 "promise_met": false,
 "sla_id": 1,
 "tier_pct": 10,
 "top_up_due": "200000000000000000",
 "uptime_bp": 9986
}
```

### statement_2026_10

```json
{
 "already_paid": "0",
 "capped": false,
 "claims": [
  1,
  2
 ],
 "closed_at": "2026-11-30T06:01:45Z",
 "customer": "0xa32Dbbacd53CF2FC9433Ac52497CC50441E53d7e",
 "downtime_min": 60,
 "month": "2026-10",
 "month_min": 44640,
 "monthly_credit": "200000000000000000",
 "promise_met": false,
 "sla_id": 1,
 "tier_pct": 10,
 "top_up": "200000000000000000",
 "uptime_bp": 9986
}
```

### credit_of_customer

```json
"200000000000000000"
```

### sla_after

```json
{
 "allowed_downtime_min_x10": 432,
 "balance": "2800000000000000000",
 "claims": 2,
 "created_at": "2026-11-30T05:57:01Z",
 "encumbered": "0",
 "free": "2800000000000000000",
 "id": 1,
 "min_severity": "degraded",
 "monthly_fee": "2000000000000000000",
 "open_enrollment": true,
 "paid": "200000000000000000",
 "provider": "0xdE53eA8600F7146DFB298536350320BE229E2773",
 "region": "global",
 "service": "Object Storage",
 "tiers": [
  [
   43,
   10
  ],
  [
   240,
   25
  ]
 ],
 "uptime_bp": 9990,
 "urls": [
  "https://yoyoblair333-wq.github.io/slacourt-demo/"
 ]
}
```

Run finished at 2026-11-30T06:02:06Z.
