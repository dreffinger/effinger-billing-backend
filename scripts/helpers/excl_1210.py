# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, step 5 Exclusions - the one write the rules call for):
# chart 17472043, exclusion run 1700444 v19388474 (DOS 08/23/2024, 99233 + G0316): Medicare paid 09/09/2026; the $29.64 cost-share went to the
# Cigna plan (CIG09, ins9511369) on 12/05 and came back 'ENTITY NOT ELIGIBLE FOR BENEFITS FOR SUBMITTED DATES OF SERVICE'; AdvancedMD's 271 on
# that plan answers REJECTED AAA 72 (subscriber not found) = a dead plan (Exclusions rule: wrong member / not eligible = wrong insurance -> end-date
# the dead plan the day before the first rejected DOS; ins_update restores the patient order). The cost-share itself is NOT written off: it waits on
# the low-yield list (William 12/10/2026) until the Medicare payment is 12 months old. The exclusion row stays (not re-sent, not $0).
import sys, json, datetime
import ins_update
LIVE = "--live" in sys.argv
PID, INS, END = 17472043, "ins9511369", "08/22/2024"
out = {"stamp": "2026-12-10T0745Z", "live": LIVE, "pid": PID, "ins": INS, "enddate": END}
raw, plans, order = ins_update._plans(PID)
out["before"] = {"order": order, "plan": {k: plans[INS].get(k) for k in ("carrier", "sequence", "begindate", "enddate")}}
print("before:", out["before"])
if LIVE:
    ok, msg = ins_update.update(PID, INS, enddate=END)
    out["result"] = [ok, str(msg)[:300]]; print("update:", ok, msg)
    raw, plans, order = ins_update._plans(PID)
    out["after"] = {"order": order, "plan": {k: plans[INS].get(k) for k in ("carrier", "sequence", "begindate", "enddate")}}
    print("after:", out["after"])
else:
    print("DRY: would set enddate=%s on %s of pat%s" % (END, INS, PID))
json.dump(out, open("registers/excl_1210_%s.json" % ("live" if LIVE else "dry"), "w"), indent=1)
