#!/usr/bin/env python3
# PLAIN ENGLISH (write the button-run/1 report file for the ehpa Billing Button run 2026-12-10T0745Z - live, no brief, all steps)
# Decides: nothing. Chart / visit / check ids and dollars only; the privacy gate runs on both copies after this.
# Never touches: AMD, the board, Drive. Usage: python3 report_1210_0745.py
import json, datetime
S = "2026-12-10T0745Z"; R = "/home/claude/effinger-billing-backend/reports/button/"
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def step(name, title, status, summary, counts=None, dollars=None, lines=None, errors=None, started=None, ended=None):
    return {"name": name, "title": title, "status": status, "summary": summary, "counts": counts or {}, "dollars": dollars or {},
            "lines": lines or [], "errors": errors or [], "started": started or "2026-12-10T07:45:00Z", "ended": ended or now}
out = json.load(open("/home/claude/unbilled/outstanding_claims.json"))
den = json.load(open("/home/claude/unbilled/working_denials_latest.json"))
dsum = den.get("summary", den) if isinstance(den, dict) else {}
rec = dsum.get("recovered") or den.get("recovered") or {}
cols_b = {"charge_review": 0, "claim_inspector": 0, "unbilled": 2, "exclusions": 4}
cols_a = {"charge_review": 0, "claim_inspector": 0, "unbilled": 1, "exclusions": 8}
steps = [
    step("bootstrap", "Bootstrap", "ok", "repo main 88a6849 at start; AMD_OK; Stedi key from Gmail (proxy credential absent; every Stedi call worked with the key); no Neon connection string; state bundle 2026-12-10_0703UTC restored (6151 files); deceased cache merged (110 dated); precheck_cache 12/10 05:52; one AMD login",
         counts={"bundle_files": 6151, "deceased_dated": 110}, started="2026-12-10T07:45:00Z", ended="2026-12-10T07:52:00Z"),
    step("feed", "Claimocity feed ingest", "ok", "nothing new (49 objects, newest 20261209); retry-dx 1 visit still waits (no dx code - William); feed order sweep x3: 0 checks bought, 11 saved (charts 17478571 x4, 17478598 x4, 17478600 x2, 17478628 x1 after their plans went on), 1 not saved (v19458775 chart 17472729 - clinician move, chat); POS 61: none at 61, 27 kept at 21 (27 billed, 2 paid $218); CENSUS 333 charts / 19 hospice (saved copy 12/10); practice DB 5 docs + 2 swept -> 2 ArtifactData batches (2205 docs), register pushed",
         counts={"new_files": 0, "entered": 0, "sweep_saved": 11, "sweep_not_saved": 1, "retry_dx_waiting": 1}, started="2026-12-10T07:50:00Z", ended="2026-12-10T09:07:00Z"),
    step("board", "Insurance Refresh Board input", "ok", "76 Claude-turn cards (William's 12/9-12/10 multiple-choice answers): 70 charges written off $9,701.81 on 12 cards; plans added on 9 charts (every one AMD 271 ACTIVE) and 33 visits sent or re-routed (204 each); 14 visits of chart 17478223 moved off the patient side and sent to Florida Blue ($2,240); 5 re-codes 99344->99349 as new visits; chart 17478013 all 8 visits already paid by VACCN; chart 17476865 after-death 99487 voided + Florida Blue Medicare plan + 2 CO24 visits re-sent; 6 'confirm and close' cards + 2 leftover cards closed (secondary-refused shares to the low-yield list); hand-backs: 17476089 (UMR under the spouse), 17477057 (Surest carrier), 17478200 (Detego carrier city/state), 48449 (Part A only), 17477773 (Cigna EOBs), new card 17475362 (after-death paid 99487); new card 17472491 (Simply enrollment hold); 24 answered cards replied to (13 not worked this run - next run); 0 drops, 0 denials commands; board_updates_%s.json 72 ops -> board inbox; email 'current face sheets needed' sent (SYNC OK): 6 on William's turn, 6 items, $2,737" % S,
         counts={"cards_worked": 50, "closed": 36, "handed_back": 6, "new_cards": 2, "replied_only": 24, "ops": 72, "william_turn": 6, "items": 6}, dollars={"written_off": 9701.81, "william_turn": 2737.0, "sent_or_rerouted": 7246.0},
         lines=[{"card": "write-offs (12 cards)", "what": "70 charges $9,701.81 WONCS/WOCAID2ND/WOCLTREQ/WOLATE/WOINS, ref BOARD1210 (board_wo_1210.py)"},
                {"chart": "17478598 / 17478600 / 17478571", "what": "Capital Health Plan added (ins9521543/44/45, seq 1), 271 ACTIVE; the feed sweep saved the orders on their 10 hospital visits"},
                {"chart": "17478628", "what": "Medicare added (ins9521546), 271 ACTIVE (A 04/01/2024, B 10/01/2026); v19463953 saved by the sweep; Bankers Fidelity supplement: no carrier record (asked when a cost-share exists)"},
                {"chart": "17478572", "what": "Humana MA (ins9521547) + Medicare (ins9521548) added, order 1,2; v19463184 $310 + v19463347 $160 sent to Humana (204 x2)"},
                {"chart": "17471619", "what": "Anthem ins9521549 seq 3; order 3,2; v19463497/v19463518/v19463600 re-routed (204 x3)"},
                {"chart": "17478516", "what": "Anthem ins9521550 seq 2; order 2,1; v19462690/v19462733 re-routed (204 x2, $470)"},
                {"chart": "17478331", "what": "Medicare plan fixed (number, begin 04/01/2017, end date off, last name 'GANDY JR' -> 271 ACTIVE); order 2,1; v19460342/v19460349/v19460404/v19460528 moved off the patient side and sent (204 x4, $643)"},
                {"chart": "17472397", "what": "Medicare added (ins9521551, 271 ACTIVE from 11/01/2026), Humana id corrected; order 3,1; 9 visits re-routed to Medicare (204 x9)"},
                {"chart": "17478223", "what": "14 visits 10/31-11/13/2026 ($2,240) moved off the patient side and sent to Florida Blue (204 x14); the 10 earlier visits still pending there"},
                {"chart": "17471216 / 17473233 / 17473236 / 44954 / 17473440", "what": "99344 re-entered as 99349 new visits v19464062-v19464066 ($198 each), old lines voided, sent once"},
                {"chart": "17476865", "what": "after-death 99487 23362986 voided (wo22433375 + pay24595103 voided first); BCBS1 ins9521552 04/01-07/29/2026; CO24 postings voided, v19445391 + v19446155 sent (204 x2); order 1,2 read back"},
                {"chart": "17478013", "what": "all 8 first-stay visits already PAID by VACCN 11/29-12/01 - card closed"},
                {"chart": "17476789", "what": "exclusion v19444459 (run 1700415) completed"},
                {"chart": "six denial-x + 17474336 + 17469591", "what": "live ledger looks: secondary-refused leftovers $11.59-$21.80 -> low-yield list (no write-off); 17474336/17469591 leftovers already on the insurance side billed 12/03 - cards closed"}],
         started="2026-12-10T07:56:00Z", ended="2026-12-10T09:09:00Z"),
    step("columns", "Claims Center columns", "ok", "Charge Review 0 -> 0; Claim Inspector 0 -> 7 -> 0 (five 99349 re-codes: 23400 x4 + 20816 x1 bypassed; chart 17476865: 11256 C64.9 logged + bypassed, 99489 add-on bypassed); Unbilled 2 -> 1 (17478219 v19462480 released after the WONCS; 48449 v19448810 MSP stays on its card); Exclusions 4 -> 8 open rows: 17476789 completed; 17472043 v19388474 CIG09 not eligible + 271 REJECTED 72 -> plan end-dated 08/22/2024, $29.64 to low-yield (row left); 17471204 v19415416 AET07 not eligible on DOS -> $15.21 to low-yield (row left); DET01 17478200 x2 carrier city/state (handed back); SIM01 17472491 enrollment hold (new card); AET12 24750, CIGFS 42200, BCBS 48449 left as before",
         counts={"before": cols_b, "after": cols_a, "inspector_bypassed": 7, "exclusions_completed": 1, "exclusions_settled_left": 2}, started="2026-12-10T08:25:00Z", ended="2026-12-10T08:36:00Z"),
    step("era", "ERA posting", "ok", "0 unposted checks before and after (08:38Z); check 1053805's $44.09 crossover trace (chart 17477499 v19462739) carries the 12/09 postings on both lines (check 213616535) - settled; no new 835s, Availity prints or treasury CSVs since 12/4 in Drive",
         counts={"before": {"checks": 0, "unposted": 0.0}, "after": {"checks": 0, "unposted": 0.0}, "availity_files": 0, "treasury_files": 0}, started="2026-12-10T08:37:00Z", ended="2026-12-10T08:39:00Z"),
    step("cascade", "Insurance cascade pre-check", "ok", "precheck --days 3 --max 120: 20 pairs, 6 new lookups, 1 flagged (CAP07 12/07/2026 $160: payer error 42 - noted, moved on); void_rules 1 open rule, 0 voids; Stedi 2026-12: 18 calls $13.80 at list before this run; this run's work-queue cascade bought 10 Medicare look-ups + 10 discoveries (about $25)",
         counts={"pairs": 20, "new_lookups": 6, "flagged": 1, "voids": 0}, dollars={"stedi_month_before": 13.80, "stedi_this_run_est": 25.0}, started="2026-12-10T08:40:00Z", ended="2026-12-10T08:42:00Z"),
    step("packages", "Approval packages", "ok", "page query (status approved) 0; register: every item done; nothing refused, nothing submitted", counts={"applied": 0, "refused": 0, "skipped": 0, "submitted": 0}),
    step("cred", "Credentialing check", "ok", "NPPES 3 records / 0 changed; revalidation due TBD (group, WE, PG); LEIE 84,224 rows 0 matches; reminders due none", counts={"nppes_changed": 0, "leie_matches": 0, "reminders": 0}),
    step("outstanding", "Outstanding claims", "ok", "%s visits on %s charts, $%s open; %s over a year ($%s) -> reports/button/outstanding_latest.json" % (out.get("visits"), out.get("charts"), out.get("total"), (out.get("over_365") or {}).get("n"), (out.get("over_365") or {}).get("dollars")),
         counts={"visits": out.get("visits"), "charts": out.get("charts")}, dollars={"total": out.get("total")}),
    step("denials", "Working denials refresh + work queue", "ok", "896 charts, 13,251 denial lines, 7,892 visits; 60 actionable $11,534 (56 inside 12 months $10,744); RESOLVED 4629, WRITTEN-OFF 3026, RESUBMITTED 162, OPEN 75. " + str(rec.get("line") or "") + ". Work queue: plan 1393 rows (claude 162, RULE C 229, william 21, wait 558, hold 423); live pass acted 0, 35 CASCADE lines on 10 charts, 73 LIST, 0 cards (lock RUNNING 0840Z / DONE 0905Z); RULE C on the 10 charts: 4 re-routes acted (v19442543 chart 17475362 -> Medicare seq 2; v19442855 + v19442858 chart 17470791 -> Cigna seq 2; v19452955 chart 17474741 -> Medicare seq 1; 204 each), 13 re-routes of chart 17477774 (UMR first - chart order set 1,2) + 5 others wait for the 30-day guard, 10 --no-plan cards fell under the day's card cap; stale cards: 0 queue cards on his turn",
         counts={"charts": 896, "lines": 13251, "visits": 7892, "actionable": 60, "queue_rows": 1393, "acted": 4, "cascade_lines": 35, "cascade_charts_looked_up": 10, "listed": 73, "cards": 0}, dollars={"actionable": 11534.0, "recovered_week": rec.get("recovered", 0)},
         lines=[{"visit": "19442543", "chart": "17475362", "rule": "COB-WRONG-PAYER", "what": "REROUTE to Medicare seq 2 (BCBS PR22; Medicare's record: Part A/B, UHC = Part D only; date of death [DOB] after the DOS) -> 204", "dollars": 315.0},
                {"visit": "19442855", "chart": "17470791", "rule": "COB-WRONG-PAYER", "what": "REROUTE to Cigna seq 2 (member matches discovery, plan in force 01/01-12/31/2026) -> 204", "dollars": 111.0},
                {"visit": "19442858", "chart": "17470791", "rule": "COB-WRONG-PAYER", "what": "REROUTE to Cigna seq 2 -> 204", "dollars": 310.0},
                {"visit": "19452955", "chart": "17474741", "rule": "COB-WRONG-PAYER", "what": "REROUTE to Medicare seq 1 (Part B active at DOS; date of death [DOB] after the DOS, cache updated) -> 204", "dollars": 160.0}],
         started="2026-12-10T08:41:00Z", ended="2026-12-10T09:06:00Z"),
]
d = {"schema": "button-run/1", "stamp": S, "mode": "live", "status": "ok",
     "headline": "Columns CR/CI/Unb/Exc 0/0/2/4 -> 0/0/1/8 (inspector 7 cleared mid-run); ERA 0 checks $0 -> 0 checks $0; posted write-offs $9,701.81 (70 charges on William's answers); re-sent 45 visits ($7,961); plans added on 9 charts; 6 cards on William's turn $2,737",
     "note": "no BUTTON PRESS brief - mode live, all steps, every approved package (none)",
     "run_url": "https://claude.ai/code/session_01HHfWRBvkKy83f2YHi42sAE", "started": "2026-12-10T07:45:00Z", "ended": now,
     "engine": "claude", "trigger": "trig_01S771Si8VJ8DvcwgHMHGYB5",
     "summary": {"columns": {"before": cols_b, "after": cols_a},
                 "era": {"before": {"checks": 0, "unposted": 0.0}, "after": {"checks": 0, "unposted": 0.0}},
                 "posted": {"pay": 0.0, "woins": 0.0, "wocaid2nd": 0.0, "wolate": 0.0, "writeoffs_all_codes": 9701.81},
                 "resent": {"visits": 45, "dollars": 7961.0},
                 "written_off": {"count": 70, "dollars": 9701.81}, "voided": {"charges": 6, "dollars": 1406.0},
                 "board": {"william_turn": 6, "william_turn_dollars": 2737.0, "items": 6}, "packages": {"applied": 0, "refused": 0, "skipped": 0},
                 "outstanding": {"total": out.get("total"), "visits": out.get("visits"), "charts": out.get("charts"), "over_365": out.get("over_365")},
                 "denials": {"visits": 7892, "actionable": 60, "actionable_amt": 11534.0, "asof": "2026-12-10 08:45 UTC", "recovered": rec}},
     "steps": steps, "packages": [],
     "waiting": [
         "William's turn (email items 201-206, $2,737): 17476089 UMR under the spouse; 17477057 Surest carrier record; 17475362 after-death paid 99487 $206 (void needs his word); 17478200 Detego carrier city/state; 17477773 Cigna's three EOBs; 48449 Part A only - who pays Part B",
         "not worked this run, replied and left on Claude's turn: 17475970 VA per-stay referral plans; 17478526 TRICARE For Life photo; 17475392 TRICARE dx fix + freq 7; group-pr39 stay compare; 17477638 Humana count-and-one-try; 17473199 FB membership chase; 17473460 check number; group-zero-no-reason re-ask; 17469446 + 17471333 Humana shares; 24510 past-12-month look-up; hospice census marks 17477225 + 22603",
         "work queue: 13 re-routes of chart 17477774 to UMR first (chart order set 1,2) and 5 re-routes (17473460 x2 Medicare first; 12182947 x3 Sunshine/WellCare orders) wait for the 30-day guard; 10 --no-plan cards (17472396 x3 Part D only, 17473090 x6 HCSC primary through 11/30/2026 - no carrier record, 17475777 Preferred Care Partners MA - no carrier record) fell under the day's card cap - next run",
         "exclusions left: AET12 24750 carrier CPID (standing); CIGFS 42200 v19369637 (2023 secondary, wrong member - as 12/5); BCBS 48449 v19462421 (card); DET01 17478200 x2 (carrier - William); SIM01 17472491 (Medicaid enrollment, card); CIG09 17472043 + AET07 17471204 rows (dead secondary on the DOS; cost-share on the low-yield list)",
         "feed: v19458775 chart 17472729 clinician move (chat); retry-dx 1 visit with no diagnosis code (William)",
         "Lane chart 17478572: the feed sweep's standing-word guard refuses a chart with 2 open plans - the 2 visits went out through lane_1210.py on the card's TO DO"],
     "errors": ["phi_gate.py called with three source paths took the second as the DESTINATION and overwrote feed_order_coverage_20261210T082748Z.json in the clone for one commit (a20df60) - restored from the workspace and re-committed (de9cc78); nothing lost",
                "cascade_lookups_1014.py run by path from scripts/helpers used that folder's stedi.py (no key file there, proxy credential absent) -> 401 on every Stedi call; re-run from the workspace with its key - all 20 look-ups answered"]}
json.dump(d, open(R + S + ".json", "w"), indent=1); json.dump(d, open(R + "latest.json", "w"), indent=1)
print("report written", R + S + ".json")
