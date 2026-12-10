# PLAIN ENGLISH (AARP Medigap filed under UNI20 on chart 17475599 - same fix as aarp_fix_1128_1840.py / aarp_fix_1010_1710.py; 1:39 PM ET 12/05/2026 run 2026-12-05T1839Z, claim run 1700443, v19460173 11/02/2026 99223 and v19460203 11/03/2026 99232 Medicare-secondary claims (letter B) rejected SUBSCRIBER AND SUBSCRIBER ID NOT FOUND + MEMBER PICK REJECT from UHC (carrier UNI20, car6404)).
# Decides: nothing new - the chart's seq-2 plan ins9517634 is an AARP MEDICARE SUPPLEMENT PLAN F: AMD's own 271 (12/05) names 'AARP SUPPLEMENTAL PLANS INS BY
#   UNITEDHEALTHCARE' and Stedi payer 36273 answers Active Coverage, AARP MEDICARE SUPPLEMENT PLAN F - so it belongs on carrier AAR01 (car6600), not UNI20.
#   Steps: (1) ins_update.update(pid, insid, carrier="car6600"); (2) per visit ONE re-route freq1_visit.reroute(vid, cid, "1,2", 2) (Medicare first /
#   Medigap second, frequency 1, one chargerebill at seq 2 - the payer never adjudicated these claims); (3) hideexclusions on run 1700443 once both answered 204.
# Rules it uses: lookup order done before this script (patient_db -> AMD 271 -> Stedi 36273); ONE REBILL PER VISIT; no group numbers; --dry first.
# Never touches: payments, write-offs, the Medicare plan or its payments, any other chart or visit, the plan's dates or member id.
# Usage: cd /home/claude/unbilled && python3 aarp_fix_1205_1839.py [--live]      (default = dry run)
# Register: registers/aarp_fix_2026-12-05T1839Z[_dry].json
import sys, json, time, re
import amd, ins_update, freq1_visit
LIVE = "--live" in sys.argv
S = "2026-12-05T1839Z"
PID = "17475599"; INSID = "9517634"; NEWCAR = "car6600"; OLDCAR = "car6404"
VISITS = [("19460173", "23372797", "19460173B"), ("19460203", "23372832", "19460203B")]
RUN = "1700443"
REG = "registers/aarp_fix_%s%s.json" % (S, "" if LIVE else "_dry")
rec = {"stamp": S, "live": LIVE, "pid": PID, "insid": INSID, "carrier_from": OLDCAR, "carrier_to": NEWCAR, "steps": []}
def L(m): print(m, flush=True); rec["steps"].append(m)
amd.login_cached()
_, plans, order = ins_update._plans(PID)
summ = [(k, v.get("carrier"), v.get("sequence"), v.get("enddate")) for k, v in plans.items()]
L("chart %s plans before: %s | patient insorder %r" % (PID, summ, order))
cur = plans.get("ins" + INSID)
if not cur:
    L("ABORT - plan ins%s not on the chart" % INSID); json.dump(rec, open(REG, "w"), indent=1); sys.exit(2)
if cur.get("carrier") == NEWCAR:
    L("plan ins%s already carries %s - carrier step skipped" % (INSID, NEWCAR)); carrier_ok = True
elif cur.get("carrier") != OLDCAR:
    L("ABORT - plan ins%s carries %s, expected %s" % (INSID, cur.get("carrier"), OLDCAR)); json.dump(rec, open(REG, "w"), indent=1); sys.exit(2)
elif LIVE:
    ok, msg = ins_update.update(PID, INSID, carrier=NEWCAR)
    L("updateinsurance carrier -> %s: ok=%s %s" % (NEWCAR, ok, msg))
    carrier_ok = ok
    time.sleep(0.5)
    _, plans2, order2 = ins_update._plans(PID)
    L("chart plans after: %s | patient insorder %r" % ([(k, v.get("carrier"), v.get("sequence")) for k, v in plans2.items()], order2))
    carrier_ok = carrier_ok and plans2.get("ins" + INSID, {}).get("carrier") == NEWCAR
else:
    L("DRY updateinsurance ins%s carrier %s -> %s (original-value echo)" % (INSID, OLDCAR, NEWCAR)); carrier_ok = True
if not carrier_ok:
    L("STOP - carrier not changed, nothing rebilled"); json.dump(rec, open(REG, "w"), indent=1); sys.exit(1)
rebilled = []
for vid, cid, claim in VISITS:
    r = freq1_visit.reroute(vid, cid, "1,2", 2, dry=not LIVE)
    L("visit %s charge %s reroute 1,2 seq 2 -> %s" % (vid, cid, r))
    if LIVE and ("204" in str(r) or "SKIPPED - already rebilled" in str(r)): rebilled.append((vid, claim))
    time.sleep(0.5)
if LIVE and rebilled:
    child = "<visitlist>" + "".join('<visit id="%s" claimid="%s"/>' % (v, c) for v, c in rebilled) + "</visitlist>"
    rr = amd.post(amd.msg("hideexclusions", "claimsreports", {"claimrunid": RUN, "hide": "-1", "nocookie": "1"}, child), timeout=120)
    ok = "Fault" not in rr and 'success="1"' in rr
    L("hideexclusions run %s %s -> %s %s" % (RUN, [c for _, c in rebilled], "OK" if ok else "NOT OK", re.sub(r"\s+", " ", rr[100:300])))
elif not LIVE:
    L("DRY hideexclusions run %s for %s after the rebills" % (RUN, [c for _, _, c in VISITS]))
json.dump(rec, open(REG, "w"), indent=1)
print("register", REG)
