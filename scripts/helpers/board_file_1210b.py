# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, board reply file part 2 - after the work-queue cascade look-ups): adds to
# outbox/board_updates_2026-12-10T0745Z.json (1) the hand-back of rowley-corinne-48449 now that every look-up is on it (William 12/9: look-ups
# first, then the ask), (2) a new card for chart 17475362's paid after-death care-management charge (the after-death word is a void; a charge
# that carries a payer's money is William's call, as on the 12/9 answer for chart 17476865), (3) a note on hall-shari-denials for the two Cigna re-sends.
import json, sys, datetime
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
import board_ops, facesheets_needed as fn
F = "outbox/board_updates_2026-12-10T0745Z.json"; NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
doc = json.load(open(F)); items = fn.load_items("/tmp/claude-0/-home-claude-effinger-billing-backend/6b3a12c3-f91f-5589-ae19-4fa83787c709/scratchpad/board_items", None)
if isinstance(items, dict): items = [dict(v, id=k) for k, v in items.items()]
R = "Billing Button run 2026-12-10T0745Z: "
def note(t): return {"who": "Claude", "text": t, "at": NOW}
doc["ops"].append(fn.handback_op("rowley-corinne-48449",
    "ONE QUESTION - PART A ONLY: WHO PAYS HER PART B SERVICES? Every look-up is on this card now (12/10): Medicare's own record - Part A since 07/01/2007, NO Part B (the look-up at 8/23/2026 and AdvancedMD's 271 both say so); Florida Blue (State PPO 'Standard', member on the chart) ACTIVE; insurance discovery finds only an Aetna DENTAL plan (PPO Dental 2000, since 2014) and Medicare itself - no medical plan besides Florida Blue. Open on the chart: v19458947 (8/23/2026, 99487+99489 $315, Medicare PR204/PR27), v19452567 ($206, Medicare PR204/PR27), v19462421 (11/24/2026 99487 $206, Florida Blue PREF0283 - exclusion run 1700435) and Unbilled v19448810 (MSP type). Say one of: (a) 'Florida Blue is primary' - the run sets Florida Blue first on the chart, fills the MSP type you name, re-sends the open visits to Florida Blue as originals and completes the exclusion; (b) 'patient responsibility' - the run moves them to the patient side; (c) 'write off' with the code.",
    R + "every look-up done (Medicare record Part A only; Florida Blue active; discovery: Aetna dental only) - nothing more the back end can decide; one question for you above.", at=NOW))
new = {"id": "denial-17475362-19446235-after-death-paid", "amdid": "17475362", "status": "william", "kind": "deceased", "amount": 206,
       "need": "AFTER-DEATH CARE MANAGEMENT THAT A PAYER PAID - YOUR CALL ($206; chart 17475362). Medicare's record (look-up 12/10/2026) carries a date of death of [DOB] (now in the deceased cache). Charge 23355240 - 99487 of 06/25/2026 (v19446235) - is dated after it and shows $206.00 PAID (balance $0). Your after-death word is a void; a charge carrying a payer's money is not voided by the run (as on chart 17476865, 12/9). Say 'void and refund' (the run voids the charge; the payment becomes an unapplied credit for the payer's takeback) or 'leave it'. The 05/17/2026 visit (before the death, v19442543, $315) was re-sent to Medicare today as an original claim after Florida Blue answered PR22.",
       "why": "charge dated after Medicare's date of death carries a payment",
       "notes": [note(R + "new card: after-death 99487 ([DOB]) paid $206 on chart 17475362 - void needs your word because money is on it.")]}
doc["ops"] += board_ops.plan_new_row(items, new, same_item=False, now=NOW)
doc["ops"].append({"op": "upsert", "collection": "items", "id": "hall-shari-denials", "set": {}, "append": {"notes": [note(R + "cascade look-up: the Cigna plan on the chart (member ending 6901) is the plan insurance discovery finds in force 01/01-12/31/2026 (Choice Fund HSA Open Access Plus; the Florida Blue plan ended 05/17/2026); both visits re-sent to Cigna once as original claims - v19442855 (05/18/2026, $111) and v19442858 (05/19/2026, $310), 204 each. Cigna's next answer decides it.")]}})
board_ops.clean_file(doc); json.dump(doc, open(F, "w"), indent=1); print("ops now", len(doc["ops"]))
