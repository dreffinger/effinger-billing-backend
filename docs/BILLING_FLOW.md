# How the billing runs flow — the one-page map (12/5/2026)

PLAIN ENGLISH: what happens to a visit from the facility feed to a closed balance, which routine does each part, where
William decides, and what is being fixed next. Chart ids, codes and rules only: no patient data, no revenue totals (this
repository is public). The detailed rules live in `practices/ehpa/rules.md`; the run mechanics in `docs/BILLING_BUTTON.md`
and `docs/APPROVALS_LOOP.md`.

## When things run (Eastern time)

| Routine | When | What it owns |
|---|---|---|
| Columns run (cloud routine) | 1:39 AM, 7:39 AM, 1:39 PM, 7:39 PM | the four Claims Center columns, ERA posting, the work queue, feed charges |
| Claimocity feed daily | 8:35 PM | new facility charges from the Claimocity bucket into AdvancedMD |
| Nightly insurance cascade | 12:35 AM | rule-C insurance look-ups, re-pointing visits to the right plan, date-of-death checks |
| Practice database sync | 3:38 AM | copies the boards and run records into the practice database (artifact + Neon) |
| Billing Button engine (GitHub Actions) | on demand only (the workflow has no schedule) | the same steps, started from the Billing Button page |
| Chat runs | when William asks | everything, plus the live writes a scheduled run is not allowed to make |

## The ten stages of one run

1. **Start-up and safety locks.** One AdvancedMD login (never retried), network self-check (Stedi, Neon, Drive), the
   deceased cache and the carrier map loaded. *Gap:* no shared run lock, so two routines can work the same visit.
2. **Charge intake.** Claimocity feed messages become AdvancedMD visits; every message and what AdvancedMD got is kept
   in `registers/feed_recon_<stamp>.json`.
3. **Insurance look-up cascade and date-of-death check.** See the cascade below. A date of death on the Medicare record
   voids every charge dated after it; nobody overrides Medicare's date.
4. **Charge review and coding fixes.** Charge Review approval with the CCM / modifier-25 gate (99487 never carries 25;
   99489 gets it if at all), the standing diagnosis rules (I63.9 outside the hospital becomes I69.30; unspecified
   laterality corrected or flagged).
5. **Claim checks and sending.** Claim Inspector fixes and bypasses (hospitalization date, hospital place of service,
   CCM advisories), full-visit resaves (every live charge echoed, or AdvancedMD voids the ones left out), then the
   claim run. Unbilled rows are released only once their data is fixed.
6. **Rejections before the payer (Exclusions).** Frequency-7 claims without the payer's number go out again as
   originals; wrong member id means wrong insurance (back to the cascade); duplicate-claim rejections are completed
   without a rebill. Re-listed right before acting.
7. **Payment posting.** ERA files posted (manual post when the ERA screen refuses), paper and virtual-card remits,
   payment-reason repairs so insurance balance + patient balance equals the patient-responsibility lines.
8. **Denials and unpaid follow-up.** The work queue plans every open balance (`work_queue.py`) and acts on at most 25,
   one per visit, never on a visit touched in the last 30 days (`work_queue_act.py`); working denials fix and resubmit
   (hospice GV, diagnosis, payer order); secondaries are billed only when the primary's remit is under 12 months old
   and only where the payer takes a direct claim.
9. **Doctor decisions and approvals.** What only William can decide becomes a row on the Insurance Refresh Board or an
   approval package (`registers/approvals_pending.json`); his answer is carried out by the next run.
10. **Records, dashboards and housekeeping.** The run report (`reports/button/<stamp>.json`), the practice database
    page, the Neon copy (`tools/db/neon_db.py load-writes` + `run-log`), the triple mirror (GitHub, Postman, Drive)
    and the dated digest in Drive.

## The insurance cascade (stage 3, and whenever a claim is denied or rejected for coverage)

Every step is recorded on the board row's lookup trail before anything reaches William:

1. **Facesheet** when one exists (Drive folders, board drops, facility emails) — the admission record and the census
   block often settle the payer for the date of service with no lookup at all.
2. **AdvancedMD chart** — the plans on file, open charges, and the remits already posted (CO-24 = an Advantage plan is
   responsible; CO-B9 = hospice; PR-27 = coverage ended; CO-16/N382 = bad id).
3. **AdvancedMD's free eligibility check** on every plan — today's status, at no cost.
4. **Stedi Medicare lookup** (by SSN or state) for the date of service — Part A/B dates, any Advantage plan, Medicaid,
   hospice election, date of death.
5. **Payer eligibility** on every member number held, with the real date of service (the error codes are recorded as
   given; Centene's ERR 62 is a date-window error, never "inactive").
6. **Insurance discovery** by name and birth date when nothing above names a payer.
7. **William** — only now, with exactly what to look up written on the row.

Then AdvancedMD is fixed (plan added or end-dated, never a group number), and only the denied window is re-sent as an
original claim.

## Checks that apply on every path

- **Date of death:** no Medicare claim for a date of service after it; post-death charges are voided.
- **Hospice:** a hospice denial from Original Medicare gets modifier GV on every line and one frequency-1 resend to
  Medicare, read back before it goes out; a CCM claim denied for hospice is written off (WONCS). The denial is read
  against the visit's billable code, never its no-charge 1123F / M0004 line. A visit whose billable lines already went
  out with GV (GV at entry) is never sent again unchanged: it goes to William as a card (12/5/2026).
- **Secondaries (12/5/2026):** never VA behind Medicare, never a Medicare Advantage plan as a secondary, never a direct
  claim to Florida Blue behind Medicare (it takes the crossover), never past 12 months from the primary's remit, never
  on a payment whose reason codes do not balance. A VA or Advantage plan on the chart is not a second secondary. Never
  to a plan that answered the member had no coverage with it (CARC 27, 200, 26, 31 or 177), whenever it answered: on
  this visit, or on another visit of the chart for a date that settles this one. The insurance look-up decides instead.
- **Dead or doubled secondaries (William 12/5/2026):** a secondary that answered "no coverage" (27, 200, 31) is end-dated
  the day before the first such date of service and the visit goes to the insurance look-up, which bills the plan it
  finds; no cost-share write-off while the secondary's window is open. Two live secondaries: the look-up picks the plan
  in force on the date of service. Medicaid plans always go last. Nothing found: William's card.
- **Crossover secondaries and VA / Advantage plans behind Medicare (William 12/5/2026):** the Sunday claim status asks
  the secondary itself once it has held the claim 60 days with no answer (where it answers electronically): paid = the
  paid-not-posted path, not found = one secondary claim (a second one = William's card), a denial = its rule. VA or an
  Advantage plan behind Original Medicare is never billed: the look-up checks for a Medicaid or supplement plan; none
  found = the usual cost-share rule (WOCLTREQ once the visit is a year old).
- **A $0 deductible answer is an answer:** Medicare's "$0, applied to the deductible" (PR-1 with CO-45) settles the
  primary. The cost-share goes to the secondary or the write-off. The claim is never re-sent to Medicare.
- **Pace:** at most 25 work-queue actions a run, one per visit, 30 days between sends of the same visit.

## Where William comes in

- **Insurance Refresh Board** — a row reaches his turn only after every automated look-up has run.
- **Approval packages** — write-offs and other writes a scheduled run may not make; one tap approves.
- **Standing rules** — every answer he gives becomes a dated line in `rules.md` and, where it can, code.

## Dashboards

| Page | What it shows |
|---|---|
| Insurance Refresh Board | open insurance problems, whose turn, the lookup trail |
| ehpa Practice Database | billing runs, feed batches, ERA runs, cascade nights, approvals |
| Current Practice Census | who is in which building, CCM months, hospital stays, hospice and deaths |
| Neon `ehpadb` app | the permanent Postgres copy: runs, claims, ERA lines, A/R aging |

## What is being improved next (ranked)

1. **Read back every send and list every stuck claim** — most of the claims found stuck were the work queue's own
   recent re-sends, and nearly all were missing from the work list.
2. **Secondary-claim guards** — done 12/5/2026 (this change).
3. **Date-of-death check on every release path** — the Inspector bypass, the Unbilled repair, the payment-reason
   release and charge approval do not all check it today.
4. **Hospice resends made safe and checkable** — read-back after the GV save (done 12/5/2026), Medicare only (done),
   GV from the first claim for a patient the census already shows on hospice (done 12/5/2026 - the practice census rule in rules.md, care-management visits too).
5. **One "Needs the doctor" list** — every question with the date asked and the dollars waiting, one page, one daily
   email.
6. **Scheduled runs carry out approved answers** — the package step looks for a status no item ever reaches.
7. **A fixed checklist of steps with time limits** — two steps can hang a run with no timeout.
8. **Neon as the shared memory, not only a copy:**
   - `ops.routine_runs` written by every run at start and finish — the run ledger and the **run lock** (a run that finds
     another run in flight waits), and today's four daily columns runs do not log there yet;
   - a **send history** table (visit, payer, frequency, sent, read-back) that every routine checks before a resend —
     ends same-day double sends across routines;
   - a **patient flags** table (date of death, hospice start and end, source, checked) fed by the cascade and the census
     — the one place every send path checks;
   - a **work items** table behind the "Needs the doctor" list;
   - a nightly refresh of the AdvancedMD history tables, which were loaded once on 11/10/2026.
   Written beside the current files for two weeks, then the files retire.
9. **Truthful run reports** — several steps report "ok" whatever happened.
10. **One rule sheet and housekeeping** — duplicate programs, three bootstrap builders, self-tests in CI.
