import json, sys
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
from board_ops import clean_file
at = "2026-12-06T06:10:00Z"; stamp = "2026-12-06T0535Z"
api_max = {"src": "Stedi API - Florida Medicaid 271 (77027, name+DOB+gender+SSN) DOS 12/25/2025", "at": at,
           "text": "Florida Medicaid: MI I| Full Medicaid active 20251225. SMMC MMA Capitated - HUMANA MEDICAL PLAN INC; SMMC Long-Term Care (LTCC) - HUMANA MEDICAL PLAN INC; SMMC DENTAL - LIBERTY DENTAL PLAN OF FLORIDA INC.\nAMD 271 12/06: WEL04 35855243 INACTIVE; HUM01 H55610534 ACTIVE (MC MEDICAID GATE CAP DIR); Medicare ACTIVE A 19801201 B 20210701, other payer = WellCare Prescription Insurance (Part D only)."}
api_hal = {"src": "Stedi API - Florida Medicaid 271 (77027, name+DOB+gender+SSN) DOS 09/17/2026", "at": at,
           "text": "Florida Medicaid: MI S| Full Medicaid + QMB active 20260917 (Medicaid id ends 6851 - the chart's MCAD plan number answers AMD 271 REJECTED 72). SMMC MMA Capitated - HUMANA MEDICAL PLAN INC; SMMC DENTAL - DENTAQUEST OF FLORIDA, INC.\nAMD 271 12/06: MCAD REJECTED 72; HUM01 H63980399 INACTIVE today; Medicare ACTIVE A/B 20150801, FL QMB."}
chk = lambda res, src: {"ok": "ok", "src": src, "result": res, "when": "12/6"}
ops = []
def op(id, set_, note, api=None, checks=None):
    o = {"op": "upsert", "collection": "items", "id": id, "set": set_, "append": {"notes": [{"who": "Claude", "text": note, "at": at}]}}
    if api: o["append"]["api"] = [api]
    if checks: o["append"]["checks"] = checks
    ops.append(o)
c_max = [chk("Humana Medical Plan = the SMMC MMA plan (Full Medicaid) on 12/25/2025; WellCare is Part D only", "Stedi API - Florida Medicaid 271 DOS 12/25/2025")]
for vid, amt in (("19453765", "265.47"), ("19453852", "78.38"), ("19456748", "74.64")):
    op("denial-17469446-%s" % vid, {"status": "claude", "need": "Payment-reasons repair on v%s (the Medicare line carries no contractual write-off, so the balance is above Medicare's cost-share), then bill the cost-share to HUM01 (Humana Medicaid) behind Medicare - no decision needed from William" % vid},
       "Nightly cascade 12/06: answered by the look-up and by your 11/2 word 'Humana Medicaid' - Florida Medicaid's 271 names Humana Medical Plan as his SMMC MMA plan; WellCare is his Part D drug plan only. The work queue did not send this visit yet because Medicare's posting is missing its contractual write-off (balance above Medicare's cost-share); that repair is mine. Off your list.", api_max, c_max)
op("maplin-kendrew-17469446", {}, "Nightly cascade 12/06 (RULE C, look-up for the two-secondaries rule): Florida Medicaid 271 confirms Humana Medical Plan (SMMC MMA) as the Medicaid plan; 8 visits re-sent (336.38 dollars): 6 cost-share balances billed to HUM01 seq 2 behind Medicare (v19459287, v19459262, v19459274, v19459277, v19459301, v19459271), 2 visits re-pointed to order 3,2 and re-sent to Medicare first (v19429040, v19429041, 109 dollars each). 24 more visits: Humana already holds the claim (billed after Medicare paid) - claim status, no second claim. 4 visits wait for the payment-reasons repair.", api_max, c_max)
c_hal = [chk("Humana Medical Plan = the SMMC MMA plan (Full Medicaid + QMB) on 09/17/2026; chart MCAD number rejected (72)", "Stedi API - Florida Medicaid 271 DOS 09/17/2026")]
for vid in ("19455035", "19455031"):
    op("denial-17476583-%s" % vid, {"status": "claude", "need": "Payment-reasons repair on v%s (balance above Medicare's cost-share - contractual write-off missing), then bill the cost-share to HUM01 (Humana Medicaid SMMC) behind Medicare - no decision needed from William" % vid},
       "Nightly cascade 12/06: the look-up answers which secondary - Florida Medicaid's 271 for 9/17/2026 shows Full Medicaid + QMB with Humana Medical Plan as the SMMC MMA plan, so the cost-share is Humana's (the chart's MCAD number is invalid - AMD 271 rejected 72; straight Medicaid would not pay an SMMC member anyway). Not sent yet: Medicare's posting lacks its contractual write-off; that repair is mine. Off your list.", api_hal, c_hal)
doc = {"schema": "irb-board-updates/1", "source": "nightly cascade %s" % stamp, "created": "2026-12-06T06:12:00Z", "asof": "2026-12-06T06:05:00Z", "ops": ops}
doc = clean_file(doc)
json.dump(doc, open("/home/claude/unbilled/outbox/board_updates_%s.json" % stamp, "w"), indent=1)
print(len(doc["ops"]), "ops")
