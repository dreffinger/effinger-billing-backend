# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, work-queue cascade, chart 17477774): Medicare's own record (Stedi Medicare look-up at
# DOS 11/18/2026) names UMR as the PRIMARY payer (coordination of benefits from 07/01/2026; Medicare type 43 = disability, employer plan first),
# and Medicare answered CO22 on 13 visits because they went to Medicare first. The chart's default order is 2,1 (Medicare first) - this
# helper sets it to 1,2 (UMR ins9519461 first, Medicare ins9519462 second) through ins_update (sequence= sets the patient insorder, read back).
# The 13 visits themselves are re-routed by work_queue_act.py --reroute <visit>=1,2 (one frequency-1 claim each to UMR).
import sys, json
import ins_update
LIVE = "--live" in sys.argv
PID, INS, ORDER = 17477774, "ins9519461", "1,2"
raw, plans, order = ins_update._plans(PID)
print("before: patient order", order)
out = {"pid": PID, "before": order, "live": LIVE}
if LIVE:
    ok, msg = ins_update.update(PID, INS, sequence=ORDER)
    raw, plans, order2 = ins_update._plans(PID)
    out.update({"result": [ok, str(msg)[:200]], "after": order2}); print("update:", ok, str(msg)[:200]); print("after: patient order", order2)
else: print("DRY: would set the patient order to", ORDER)
json.dump(out, open("registers/order_1210_%s.json" % ("live" if LIVE else "dry"), "w"), indent=1)
