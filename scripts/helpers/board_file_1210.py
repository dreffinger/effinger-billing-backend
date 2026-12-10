# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z - the board reply file): every card this run worked gets its reply here, as ops of ONE
# irb-board-updates/1 file (outbox/board_updates_2026-12-10T0745Z.json) that the board page applies when William opens it. The run never
# writes the board database itself (BOARD ACCESS RULE). Shapes: a card closed = upsert set {status: done} + an appended Claude note; a card
# handed back to William = facesheets_needed.handback_op (status william, need rewritten, note); a new card = board_ops.plan_new_row; a card
# that stays = append-only. Never `updated` in a set (board_ops.clean_file). The work-queue actor appends its own cards to the same file later.
import json as _j; IDS = _j.load(open("/home/claude/unbilled/patient_db/run_ids_1210.json"))  # member numbers live in the workspace (PHI), never in git

import json, os, sys, datetime
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
import board_ops, facesheets_needed as fn
STAMP = "2026-12-10T0745Z"; ASOF = "2026-12-10T07:56:00Z"; NOW = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
ITEMS_DIR = "/tmp/claude-0/-home-claude-effinger-billing-backend/6b3a12c3-f91f-5589-ae19-4fa83787c709/scratchpad/board_items"
OUT = "outbox/board_updates_%s.json" % STAMP
items = fn.load_items(ITEMS_DIR, None)
by_id = {r.get("id"): r for r in items} if isinstance(items, list) else items
if isinstance(items, dict):
    items = [dict(v, id=k) for k, v in items.items()]
    by_id = {r["id"]: r for r in items}
ops = []
def note(text): return {"who": "Claude", "text": text, "at": NOW}
def close(card, text, amount=None):
    assert card in by_id, card
    s = {"status": "done"}
    if amount is not None: s["amount"] = amount
    ops.append({"op": "upsert", "collection": "items", "id": card, "set": s, "append": {"notes": [note(text)]}})
def keep(card, text):
    assert card in by_id, card
    ops.append({"op": "upsert", "collection": "items", "id": card, "set": {}, "append": {"notes": [note(text)]}})
def handback(card, need, text, amount=None):
    assert card in by_id, card
    ops.append(fn.handback_op(card, need, text, amount=amount, at=NOW))
R = "Billing Button run %s (fired 2:45 AM ET 12/10): " % STAMP

# ---- write-offs on William's 12/9-12/10 answers (board_wo_1210.py, reference BOARD1210; register registers/board_wo_2026-12-10T0745Z.json)
wo = json.load(open("registers/board_wo_2026-12-10T0745Z.json"))
from collections import defaultdict
agg = defaultdict(lambda: {"n": 0, "amt": 0.0, "visits": set(), "codes": set(), "zero": 0})
for r in wo:
    a = agg[r["card"]]
    if r.get("ok"):
        a["n"] += 1; a["amt"] += float(r.get("insbalance") or 0) + float(r.get("patbalance") or 0); a["visits"].add(r["visit"]); a["codes"].add(r["code"])
    elif "no open balance" in str(r.get("result")): a["zero"] += 1
for card, a in agg.items():
    if a["n"]:
        t = R + "written off on your answer: %d charge(s) on %d visit(s), $%.2f (%s, check reference BOARD1210); every line read back at $0. Card closed." % (a["n"], len(a["visits"]), a["amt"], "/".join(sorted(a["codes"])))
    else:
        t = R + "nothing left to write off - the visit's lines were already at $0 (%d charge(s) read). Card closed." % a["zero"]
    if a["zero"] and a["n"]: t += " (%d line(s) were already at $0.)" % a["zero"]
    close(card, t)

# ---- plans added / claims sent (board_plans_1210.py)
close("[name]-17478598", R + "Capital Health Plan added (ins9521543, member from your card, plan sequence 1, no group number); AdvancedMD's eligibility answers ACTIVE. The feed sweep then saved the insurance order on her hospital visits (v19463607, v19463581, v19463757, v19463938) and they go out on the next claim run. Card closed.")
close("[name]-17478600", R + "Capital Health Plan added (ins9521544, sequence 1, no group number); AdvancedMD's eligibility answers ACTIVE. The feed sweep saved the order on v19463604 and v19463580 - they go out on the next claim run. Card closed.")
close("[name]-17478571", R + "Capital Health Plan added (ins9521545, sequence 1, no group number); eligibility ACTIVE. The feed sweep saved the order on the 4 hospital visits (v19463185, v19463359, v19463339, v19463507, admission 11/30/2026) - $790 goes out on the next claim run. Card closed.")
handback("[name]-17478628",
         "CARRIER NEEDED: BANKERS FIDELITY (Medicare supplement) IS NOT IN ADVANCEDMD'S CARRIER LIST - add the carrier (Bankers Fidelity Life Insurance, Medigap; the practice's BAN07 record is Bankers LIFE, a different company), then say 'added' here and the run puts the supplement on the chart behind Medicare. Medicare itself is on the chart and billed: Florida Medicare ins9521546 (Part A 04/01/2024, Part B 10/01/2026 per the 271, ACTIVE), sequence 1; his hospital visit v19463953 (12/07/2026) was saved to it by the feed sweep and goes out on the next claim run.",
         R + "Medicare plan added (ins9521546, sequence 1) and AdvancedMD's 271 answers ACTIVE (Part A from 04/01/2024, Part B from 10/01/2026); the feed sweep saved the order on v19463953. The Bankers Fidelity supplement could not be entered: no carrier record exists for Bankers Fidelity (lookupcarrier finds only BAN07 Bankers Life, a different payer) - one question for you above.")
close("[name]-17478572", R + "Humana Medicare Advantage added as plan 1 (ins9521547, member " + IDS["HUM_LANE"] + ", begin 01/01/2026, no group) and Medicare behind it for the record (ins9521548, sequence 2; patient order 1,2); AdvancedMD's 271 on the Humana plan answers ACTIVE. Both hospital visits sent to Humana as original claims: v19463184 (11/30/2026, 99223, $310) and v19463347 (12/01/2026, 99233, $160) - 204 each. Card closed; Humana's answer decides the rest.")
close("[name]-17471619", R + "Anthem plan added (ins9521549, sequence 3, no group), AdvancedMD's 271 ACTIVE; patient order set 3,2; the 3 visits re-routed to it and sent as original claims: v19463497, v19463518, v19463600 (204 each). Card closed.")
close("[name]-17478516", R + "Anthem plan added (ins9521550, sequence 2, no group), 271 ACTIVE; patient order 2,1; v19462690 and v19462733 re-routed and sent as original claims (204 each, $470). Card closed.")
close("denial-17478331-19460349", R + "Medicare plan fixed on your answer: member number " + IDS["MBI_GANDY"] + ", begin 04/01/2017, end date removed, last name written as 'GANDY JR' (Medicare matches the name with its suffix - the suffix field alone left the 271 REJECTED 73; with it in the last name the 271 answers ACTIVE). Order 2,1. The 4 visits were moved off the patient side and sent to Medicare as original claims: v19460342, v19460349, v19460404, v19460528 (204 each, $643). Card closed.")
keep("[name]-17475222-medicaid-id-1127", R + "the Sunshine plan already carries the Medicaid number " + IDS["SUN_HUMPHREY"] + "; AdvancedMD's 271 on it answers INACTIVE today - so nothing was sent. The $13.64 is a leftover share a Medicaid plan did not answer: it goes to the low-yield list (card group-low-yield-later-1210) and this card is closed.")
ops[-1]["set"] = {"status": "done"}
close("group-17472397-humana-records-1210", R + "Florida Medicare added (ins9521551, member " + IDS["MBI_CURLES"] + "; 271 ACTIVE from 11/01/2026), the Humana id corrected to " + IDS["HUM_CURLES"] + ", patient order 3,1 (Medicare first). 9 visits re-routed to Medicare and sent as original claims: v19461786, v19462590, v19463326, v19463364, v19463509, v19463585, v19463597, v19463762, v19463949 (204 each). Card closed; Medicare's answers decide the rest.")
close("group-17478223-bcbs-pr204-1209", R + "on your 'rebill these': the 14 visits (10/31-11/13/2026, 99233, $2,240) were moved off the patient side and each sent to Florida Blue as an original claim (plan sequence 1; 204, no fault). The 10 earlier visits of the stay (10/21-10/30) are still pending at Florida Blue - neither paid nor denied on 12/10 - so the 14 went exactly as those did (same plan, member number and rendering provider). Card closed; if Florida Blue answers 'not covered' again, the queue makes the card again with its answer.")
close("[name]-99344-1001-1209", R + "on your 'rebill as 99349, always': each denied 99344 was re-entered as a new visit with 99349 ($198) and the old line voided with its denial postings (redate_recode_1119.py), sent once as a first claim: chart 17471216 v19464062 (charge 23377576), chart 17473233 v19464063 (23377578), chart 17473236 v19464064 (23377580), chart 44954 v19464065 (23377582). The Claim Inspector's 'source of payment' advisory on each was bypassed and the four left the inspector. Card closed.")
close("denial-17473440-19462120", R + "on your 'rebill as 99349, always': the 99344 of v19462120 (charge 23375135) was re-entered as v19464066 with 99349 ($198, charge 23377584), the old line voided, sent once as a first claim; the inspector's 'same day as the voided 99344' advisory bypassed. Card closed.")
close("group-17478013-va-auth-1209", R + "read the ledger before re-sending: all 8 visits of the first stay are already PAID by VA Community Care (payments dated 11/29-12/01/2026; every line's balance $0) - nothing to send, nothing owed. Card closed.")
close("rowantree-[first]-17476865-medicare-match", R + "(1) charge 23362986 (99487 of 8/23/2026, after Medicare's date of death [DOB]): no money on it - its $206 write-off (wo22433375) and Medicare's $0 posting (pay24595103) were voided and the charge voided (read back void=1). (2) Florida Blue Medicare added as plan 2 (ins9521552, member " + IDS["BCBS1_ROWANTREE"] + ", 04/01/2026 to 07/29/2026); the CO24 postings on v19445391 (99344 $300 + 99497 $133) and v19446155 (99487 + 99489) were voided and both visits sent to Florida Blue Medicare as original claims (204 each); the chart's patient order read back as 1,2. The Claim Inspector's advisories on the two (unspecified C64.9 - logged; the 99489 add-on) were bypassed. Card closed.")
close("[name]-17476789-va-icn", R + "the exclusion row for v19444459 (claim run 1700415) was completed - the claim is in play under the ICN; nothing else waits on this card. Card closed.")
keep("group-17475970-va-auth-1209", R + "not worked this run: the chart needs one referral plan per VA stay (a shared plan is overwritten by each authorization write) and the ledger shows most of the summer visits already written off or paid - July 7 visits written off 9/04 ($0 from VA CCN), August visits written off 9/02 and 12/05, 9/07-9/08 $160 open and billed 12/08, 9/09-9/14 written off 12/05, 11/04-11/06 $603 on the patient side after Medicare's $0, 11/07 written off 11/19, 11/08-11/18 paid by VA CCN. A chat session with the face sheets open should decide the per-stay plans; the card stays on Claude's turn.")
handback("denial-17476089-19437665",
         "ONE QUESTION - ADD UMR UNDER THE SPOUSE? The look-up found UMR (payer id 39026), member [member id], insured = his spouse CARLA K COXWELL, him as her dependent (spouse), ACTIVE on 4/06/2026 and 6/29/2026 (plan begin 7/01/2024). AdvancedMD's plan-add call the back end holds writes a plan for the patient as the subscriber (relationship self) - no captured call writes a plan whose subscriber is another person with her own name and birth date. Say 'add it as self with his number' (the claim then carries him as the subscriber, which UMR may reject) or add the plan yourself on the Insurance tab with Carla as the insured (relationship spouse, her DOB), then say 'added' here and the run sends the 4 visits ($842) once.",
         R + "not done: the UMR plan needs a subscriber who is not the patient (his spouse), and the back end has no captured call for that shape (add_ins writes relationship self only) - one question for you above. No claim was sent.")
handback("denial-17477057-19447725",
         "ONE QUESTION - SUREST (BIND) HAS NO CARRIER RECORD. The look-up names Surest (UnitedHealthcare's Bind product, payer id 25463) as the plan on the date of service; AdvancedMD's carrier list has no Surest/Bind record (lookupcarrier finds none), so no plan can be entered. Add the carrier (Surest, payer id 25463) and say 'added' here, and the run puts the plan on the chart and sends the visit ($421) once.",
         R + "not done: no carrier record exists for Surest/Bind in AdvancedMD - one question for you above. No claim was sent.")
# the six 'confirm and close' cards: a balance IS open after all - the secondary refused the leftover -> low-yield list, no write-off, no card
six = {"denial-x-19461451": "v19461451 (chart 21915, 99309 11/09/2026): Medicare paid $121.47; $19.53 open at Florida Medicaid (billed 12/01, answered CO16/CO185 on 12/07)",
       "denial-x-19461461": "v19461461 (chart 17470899, 99309 11/02/2026): Medicare paid $124.07; $16.93 open at Humana (billed 12/01, answered CO16/CO185 on 12/07)",
       "denial-x-19461456": "v19461456 (chart 20452, 99309 11/02/2026): Medicare paid $121.47; $19.53 open at Florida Medicaid (billed 12/01, CO16 on 12/07)",
       "denial-x-19461465": "v19461465 (chart 17471462, 99308 11/12/2026): Medicare paid $95.41; $11.59 open at Florida Community Care (billed 12/01, CO16 on 12/07)",
       "denial-x-19461439": "v19461439 (chart 17472491, 99233 11/16/2026): Medicare paid $138.20; $21.80 open at the Colonial Penn supplement (billed 12/01, CO208 on 12/07)",
       "denial-x-19461145": "v19461145 (chart 17471462, 99309 11/05/2026): Medicare paid $121.47; $19.53 open at Florida Community Care (billed 11/26, CO16 on 12/07)"}
for card, t in six.items():
    close(card, R + "one live look at the ledger: " + t + " - a leftover share the second plan refused. Per your low-yield line it is not written off and makes no card: it waits on the low-yield list (card group-low-yield-later-1210). Card closed.")
keep("group-low-yield-later-1210", R + "added to the low-yield list after one live look each (nothing written off, nothing sent): " + "; ".join(six.values()) + "; chart 17475222 $13.64 (card [name]-17475222-medicaid-id-1127; the Sunshine plan's 271 answers INACTIVE); chart 17472043 v19388474 (08/23/2024) $29.64 cost-share after Medicare's 09/09/2026 payment - the Cigna plan answered 'not eligible on those dates' and AdvancedMD's 271 REJECTED 72, so it was end-dated 08/22/2024 (exclusion run 1700444 left open); chart 17471204 v19415416 (09/03/2025) $15.21 cost-share after UnitedHealthcare's 09/04/2026 payment - Aetna answered 'not eligible on those dates' (its plan is active today; exclusion run 1700446 left open). The cost-share lines become WOCLTREQ when the primary's payment is 12 months old.")
close("denial-17474336-19446035", R + "ledger read: nothing is on the patient side any more - the leftovers of v19446035 ($31.94) and v19446047 ($14.38) sit on the insurance side at UnitedHealthcare (the second plan), billed 12/03/2026, waiting for its answer. Nothing to do; card closed - the aging follows the claim.")
close("denial-17469591-19445849", R + "ledger read: nothing is on the patient side - the leftovers of the chart's visits sit on the insurance side at TRICARE For Life (6/17-6/23/2026 billed 12/03/2026; the 4/2025 and 5/2025 visits billed 09/09/2026), waiting for its answers. Nothing to do; card closed - the aging follows the claims.")
handback("[name]-17478200",
         "CARRIER RECORD: ADD CITY AND STATE TO THE DETEGO HEALTH CARRIER (DET01). Change Healthcare rejected both hospital claims (10/14/2026 99223 $310 v19459188; 10/15/2026 99232 $111 v19459194) with 'MISSING PAYER CITY' and 'missing state code' - the carrier record you created on 11/25 has no city/state (the payer's address: PO Box 211609, Saint Paul MN 55121). Fix the carrier's address on the Carriers screen, say 'fixed' here, and the run re-sends both visits as original claims and completes the exclusion rows (claim run 1700408).",
         R + "exclusion run 1700408 holds both visits for the carrier record (payer city/state missing) - the claim data itself is fine; one fix for you above. Nothing re-sent.")
# new card: the Simply rejection is the Florida Medicaid enrollment, not the claim
new = {"id": "denial-17472491-19463365-medicaid-enrollment", "amdid": "17472491", "status": "claude", "kind": "denial", "amount": 141,
       "need": "HOLD FOR THE FLORIDA MEDICAID RENEWAL, THEN RE-SEND ONCE ($141, v19463365, DOS 11/30/2026, 99309, chart 17472491). Simply Healthcare (a Medicaid plan, billed first on this visit) rejected the claim at the clearinghouse: 'RENDERING PROVIDER NPI MUST BE REGISTERED WITH THE STATE' (exclusion run 1700441). That is the Florida Medicaid provider-ID renewal submitted 11/27/2026 (Credentialing Board line 'Florida Medicaid provider ID'), the same hold as card denial-21772-19463186. Nothing is needed from William. TO DO: each run read that Credentialing Board line; not yet approved: leave the exclusion row and the visit as they are; approved: re-send once as a first claim to Simply and complete the exclusion row.",
       "why": "clearinghouse rejection - rendering provider not registered with the state (Medicaid enrollment pending)",
       "notes": [note(R + "new card: Simply rejected v19463365 for the rendering provider's state registration - the Medicaid renewal of 11/27/2026 is pending; the visit waits, nothing re-sent.")]}
ops += board_ops.plan_new_row(items, new, same_item=False, now=NOW)
keep("rowley-corinne-48449", R + "still waiting on this card's answer: exclusion run 1700435 v19462421 (11/24/2026 99487 $206, Florida Blue PREF0283) and Unbilled v19448810 (MSP type on the Insurance tab) were left as they are, as on 12/5.")
doc = {"schema": "irb-board-updates/1", "source": "ehpa Billing Button run %s (Claude)" % STAMP, "created": NOW, "asof": ASOF, "ops": ops}
board_ops.clean_file(doc)
os.makedirs("outbox", exist_ok=True); json.dump(doc, open(OUT, "w"), indent=1)
print("wrote", OUT, len(ops), "ops")
