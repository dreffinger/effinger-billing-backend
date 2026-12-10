# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, board reply file part 3 - the CHECK lines of facesheets_needed build): every card William
# answered on 12/9-12/10 that carried no reply yet gets this run's reply (what was done, what waits and for what); the Pellam card goes back
# to William per its own TO DO step 4 (Cigna's remit of 9/21/2026 is nowhere in the workspace's ERA cache, Availity or paper registers).
import json, sys, datetime
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
import board_ops, facesheets_needed as fn
F = "outbox/board_updates_2026-12-10T0745Z.json"; NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
doc = json.load(open(F)); R = "Billing Button run 2026-12-10T0745Z (read 4:08 AM ET): "
def note(t): return {"who": "Claude", "text": t, "at": NOW}
def keep(card, t): doc["ops"].append({"op": "upsert", "collection": "items", "id": card, "set": {}, "append": {"notes": [note(t)]}})
WAIT = "your answer is on file and nothing is needed from you; the card stays on Claude's turn and the work queue holds the visits - "
keep("[name]-17478525", R + WAIT + "the 7 re-sent visits (11/24-11/30/2026, $1,074) wait for Capital Health Plan's answer; the queue closes the card on the payment.")
keep("dashwood-kathryn-admit-1127", R + "not worked this run (the ID-card photo read and the TRICARE For Life plan): next run; nothing sent.")
keep("denial-17473199-19455653", R + "not chased this run (Florida Blue membership and routing, oldest visits first): the chase is queued for the next run; nothing sent, nothing written off.")
keep("denial-17473460-19432494", R + "the check number was not asked for this run. The cascade look-up on the chart today: Medicare's record carries the chart's Medicare number and Part A/B; Florida Blue answered PR22 on v19462074 (11/17) and v19462601 (11/24) and the balances sit on the patient side - the re-route to Medicare first is queued and waits for the 30-day guard (those two were sent 11/21 and 11/25).")
keep("denial-17476928-19460671", R + WAIT + "the $133 advance-care-planning line waits for Capital Health Plan's own denial of that line before any write-off (your 12/9 file-all answer).")
keep("denial-17477638-19461185", R + "not worked this run (the Humana CO236/N781-N782 count-and-one-try on the 11/12/2026 admission): next run; nothing sent.")
keep("denial-17477966-19456752", R + WAIT + "Florida Blue's deductible ($230.44, 9/30/2026) is the patient's share with no second plan: it follows the cost-share line (written off WOCLTREQ when the visit is a year old). Card closed.")
doc["ops"][-1]["set"] = {"status": "done"}
keep("denial-21772-19463186", R + "the Credentialing Board line 'Florida Medicaid provider ID' (renewal submitted 11/27/2026) is not approved yet - the visit waits, nothing re-sent. Same hold made today for chart 17472491 v19463365 (Simply rejected the rendering provider's state registration, card denial-17472491-19463365-medicaid-enrollment).")
keep("[name]-17477225-hospice-1205", R + "not done this run: the hospice mark on the practice census (practice_db) - next run; her visits keep going out as the census says.")
keep("[name]-22603-hospice-1205", R + "not done this run: the hospice mark on the practice census (practice_db) - next run; her visits keep going out as the census says.")
keep("group-17469028-fb-second-1209", R + WAIT + "the five care-management balances wait for Florida Blue's answer as the second plan (the queue asks its claim status at 61 days and brings the card back only on a denial).")
keep("group-17469446-humana-second-1209", R + "not worked this run (the repair of the three visits' reason codes and the one claim to Humana Medicaid): queued for the next run; nothing sent.")
keep("group-17471238-medicare-resent-1209", R + WAIT + "the two visits re-sent to Medicare with the face-sheet number wait for Medicare's answer.")
keep("group-17471333-humana-share-1209", R + "not worked this run (the two patient shares to Humana): queued for the next run; nothing sent.")
keep("group-17475392-tricare-pr167-1209", R + "not worked this run (the diagnosis fix and the frequency-7 corrected claims to TRICARE East with check 0010151228ER7's claim numbers): queued for the next run; nothing sent.")
keep("group-17475638-two-second-plans-1209", R + "the work queue's look-up for these two visits (which second plan was in force on 9/17-9/18/2026) was planned this run but fell under its per-run cascade cap - next run; nothing sent.")
keep("group-17476583-humana-second-1209", R + "the work queue's look-up for this chart's visits (LOOKUP-TWO-SECONDARIES) was planned this run but fell under its per-run cascade cap - next run; nothing sent.")
keep("group-17477267-fb-second-1209", R + WAIT + "the two balances wait for Florida Blue's answer as the second plan (claim status at 61 days).")
keep("group-17477777-deductible-1209", R + WAIT + "the two deductible balances ($272.36) follow the cost-share line (no second plan on the chart; WOCLTREQ at one year). Card closed.")
doc["ops"][-1]["set"] = {"status": "done"}
keep("group-20709-medicare-resent-1209", R + WAIT + "the three visits re-sent to Medicare with the face-sheet number wait for Medicare's answer.")
keep("group-24510-past12m-1209", R + "not worked this run (the Medicare look-up for the plan in force on 10/30-11/02/2025 and the one send): queued for the next run; nothing sent, nothing written off.")
keep("group-pr39-hospital-auth-1209", R + "not worked this run (the stay comparison on the three PR39 visits): queued for the next run; nothing sent, nothing written off.")
keep("group-zero-no-reason-1209", R + "not worked this run (the re-ask of the five $0 claims and the remit search): queued for the next run; nothing sent.")
doc["ops"].append(fn.handback_op("group-17477773-cigna-then-medicare-1210",
    "ONE ASK - CIGNA'S THREE EXPLANATIONS OF BENEFITS ($532; 3 hospital visits 9/14-9/16/2026, chart 17477773). On your 'bill to medicare': Medicare is his SECOND plan (working aged), so its claim must carry Cigna's own result for each visit. Cigna's remit of 9/21/2026 is nowhere the back end can read (AdvancedMD's ERA list, the cached remit details, the Availity and paper-remit registers; its claim status gives no reason). Please pull the three EOBs from Cigna's provider portal - claims 8652626292548 (v19454900 9/14 $310), 8652626292549 (v19454915 9/15 $111), 8652626292550 (v19454944 9/16 $111) - and drop them on this card (or say the reason and amounts): patient share -> the run posts Cigna's $0 with those reasons and sends each visit to Medicare second; a denial -> say which. Nothing goes to Medicare on a guess.",
    R + "on your 'bill to medicare' the card's TO DO was followed: Cigna's 9/21/2026 remit was looked for in every place the back end can read and is not there (step 4) - one ask for you above; nothing was sent to Medicare.", at=NOW))
board_ops.clean_file(doc); json.dump(doc, open(F, "w"), indent=1); print("ops now", len(doc["ops"]))
