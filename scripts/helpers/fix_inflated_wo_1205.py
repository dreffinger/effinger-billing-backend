# PLAIN ENGLISH (William 12/5/2026 in chat, "Fix all three" - chart 44997, the 8 secondary claims the work queue held)
# Decides: nothing new. Two of the three steps William approved for chart 44997; the third (the insurance look-up for the coinsurance) is
#   the look-up's own helpers, and nothing is billed until it names the plan.
#   1. The 13 Medicare lines of the 9/9/2026 check 816705526 carry balanced CO45 / PR / CO253 reasons but no WOINS write-off, so each
#      balance is fee - paid instead of the PR cost-share (an "inflated line"). Same check, same defect and same recipe as
#      fix_inflated_wo_1007.py (William 10/7/2026): that check is a PROCESSED check - checkdetails answers no claims, no era_details cache
#      of it exists - so the ERA relink cannot run. Per line: manual_post.post(cid, "FLO02", 0, CO45+CO253, "WOINS", checknumber=816705526,
#      depositdate=09/09/2026), the $0 code-less payment addpayments adds beside it is VOIDED, then verified live (non-void WOINS = CO, no
#      code-less payment, payreasons.balanced()), and a PR share AdvancedMD parks on the patient goes back to insurance with NO rebill.
#   2. UNI20 (ins9616, the chart's old UHC Advantage plan: it paid as the primary through DOS 1/25/2024 and answered PR-27 'coverage
#      terminated' for every DOS from 4/8/2024) is end-dated 04/07/2024 - the day before the first PR-27 date (ins_update.update; it puts
#      back the patient's insurance order if AdvancedMD blanks it).
#   No reroute and no rebill: the cost-share goes to the plan the look-up names (William: nothing is billed until then).
#   --dry (default) reads and prints the plan, sends nothing; --live writes; --first-only stops after the first corrected line;
#   --end-date-only / --lines-only run one step. 3 consecutive faults stop. Register registers/fix_inflated_wo_2026-12-05_44997[_dry|_first].json.
# Never touches: PR amounts, payments that carry reasons (UNI20's $0 PR-27 answers stay), any charge not in LINES, any other plan, visits'
#   insurance orders, claims.
import amd, payreasons, manual_post, void_tx, move_to_ins, ins_update, txh, json, sys, time

DRY = "--live" not in sys.argv; FIRST = "--first-only" in sys.argv
DO_LINES = "--end-date-only" not in sys.argv; DO_END = "--lines-only" not in sys.argv
PID, CHECK, PAYDATE = "44997", "816705526", "09/09/2026"
PLAN, PLAN_CAR, ENDDATE = "ins9616", "car6404", "04/07/2024"            # UNI20 = car6404 (carriers.json)
LINES = {                                                                # visit -> its charges on the 9/9/2026 check (12/5 read-back)
    "19395068": ["22467928"], "19395377": ["22468293"], "19395614": ["22468602"], "19395987": ["22469073", "22469074"],
    "19394002": ["22466416", "22466417"], "19397795": ["22471096", "22471097"], "19398900": ["22472799", "22472800"], "19401675": ["22475892"]}
NOTE = "9/9/2026 Medicare check %s contractual CO45+CO253 (no WOINS was posted) - William 12/5/2026 chart 44997" % CHECK
STAMP = "2026-12-05"
out = {"stamp": STAMP, "pid": PID, "dry": DRY, "steps": [], "done": [], "hold": []}
def L(m): print(m, flush=True); out["steps"].append(m)

def charge_state(vid, cid):
    st = payreasons.visit_state(PID, vid, txh.fetch_visit(PID, vid)); c = [x for x in st if x["cid"] == cid]
    return (c[0] if c else None), st
def medicare_payment(c):
    pays = [p for p in c["pays"] if p["void"] != "1" and p["carrier"] == "FLO02" and p["checkno"] == CHECK and p["amount"] > 0.005]
    return pays[0] if len(pays) == 1 else None
def co_of(p): return round(sum(a for k, a in p["reasons"] if k in ("CO45", "CO253")), 2)
def pr_of(p): return round(sum(a for k, a in p["reasons"] if k.startswith("PR")), 2)
def woins_live(c, co): return [w for w in c["wos"] if w["void"] != "1" and w["code"].strip() == "WOINS" and abs(w["amount"] - co) < 0.011]
def codeless_live(c): return [p for p in c["pays"] if p["void"] != "1" and not p["reasons"]]

def correct(vid, cid):
    c, st = charge_state(vid, cid)
    if not c: return False, "charge not live on the visit"
    p = medicare_payment(c)
    if not p: return False, "no single live Medicare payment of check %s on the charge - review first" % CHECK
    co, pr = co_of(p), pr_of(p)
    if co <= 0.005: return False, "the Medicare payment carries no CO45 / CO253 - nothing to write off"
    if woins_live(c, co): return True, "already corrected (WOINS %.2f live)" % co
    if codeless_live(c): return False, "a non-void code-less payment already sits on the charge (%s) - review first" % [(x["id"], x["amount"]) for x in codeless_live(c)]
    if abs(c["insbalance"] + c["patbalance"] - (co + pr)) > 0.011:
        return False, "open balance %.2f is not CO %.2f + PR %.2f - not the inflated pattern; review first" % (c["insbalance"] + c["patbalance"], co, pr)
    plan = "WOINS %.2f (CO45+CO253) on check %s dd %s, then void the $0 line -> balance PR %.2f" % (co, CHECK, PAYDATE, pr)
    if DRY: return True, "DRY " + plan
    ok, msg = manual_post.post(cid, "FLO02", 0.0, co, "WOINS", checknumber=CHECK, depositdate=PAYDATE, note=NOTE)
    L("   manual_post WOINS %.2f -> %s %s" % (co, ok, str(msg)[:120]))
    if not ok: return False, "manual_post fault: " + str(msg)[:160]
    time.sleep(1.0); c, st = charge_state(vid, cid)
    if not c or not woins_live(c, co): return False, "write-off did not land"
    for x in codeless_live(c):
        okv, msgv = void_tx.void_payment(PID, cid, x["id"]); L("   void $0 code-less payment %s -> %s %s" % (x["id"], okv, str(msgv)[:100]))
        if not okv: return False, "void of the $0 payment %s failed: %s" % (x["id"], str(msgv)[:120])
    time.sleep(1.0); c, st = charge_state(vid, cid)
    if c and c["patbalance"] > 0.005:          # AdvancedMD parks the PR share on the patient when the write-off lands (9/29 lesson) - back, no rebill
        mv = move_to_ins.move(cid, rebill=False); L("   move_to_ins (patient %.2f -> insurance, no rebill) -> %s" % (c["patbalance"], str(mv)[:120]))
        time.sleep(0.8); c, st = charge_state(vid, cid)
    good = bool(c) and bool(woins_live(c, co)) and not codeless_live(c) and payreasons.balanced(st)
    return good, "verified: WOINS %.2f live, code-less %d, balanced %s, insbal %.2f patbal %.2f (PR %.2f)" % (
        co, len(codeless_live(c)), payreasons.balanced(st), c["insbalance"], c["patbalance"], pr)

amd.login_cached()
if DO_LINES:
    faults = 0; n = 0
    for vid, cids in LINES.items():
        for cid in cids:
            ok, msg = correct(vid, cid); n += 1
            L("v%s c%s | %s" % (vid, cid, msg))
            (out["done"] if ok else out["hold"]).append({"vid": vid, "cid": cid, "result": msg})
            if DRY: continue
            faults = 0 if ok else faults + 1
            if faults >= 3: L("3 consecutive faults - stopping the lines"); break
            if FIRST and ok and not msg.startswith("already"): L("--first-only: stopping after the first corrected line"); break
        else: continue
        break
if DO_END and not (FIRST and not DRY):
    raw, plans, order = ins_update._plans(PID)
    a = plans.get(PLAN) or {}
    tag = "plan %s carrier %s seq %s begin %s end %s | patient insorder %s" % (PLAN, a.get("carrier"), a.get("sequence"), a.get("begindate"), a.get("enddate") or "-", order)
    if a.get("carrier") != PLAN_CAR: L("END-DATE HOLD: %s is not the UNI20 plan (%s)" % (PLAN, tag)); out["hold"].append({"plan": PLAN, "result": "not UNI20"})
    elif (a.get("enddate") or "").strip(): L("END-DATE already set: " + tag); out["done"].append({"plan": PLAN, "result": "already end-dated %s" % a.get("enddate")})
    elif DRY: L("DRY end-date %s -> %s | %s" % (PLAN, ENDDATE, tag)); out["done"].append({"plan": PLAN, "result": "DRY end-date %s" % ENDDATE})
    else:
        ok, msg = ins_update.update(PID, PLAN, enddate=ENDDATE)
        _, plans2, order2 = ins_update._plans(PID); a2 = plans2.get(PLAN) or {}
        L("END-DATE %s -> %s: %s %s | now end %s, patient insorder %s (was %s)" % (PLAN, ENDDATE, ok, str(msg)[:160], a2.get("enddate") or "-", order2, order))
        (out["done"] if ok and a2.get("enddate") == ENDDATE else out["hold"]).append({"plan": PLAN, "result": "%s end %s insorder %s" % (ok, a2.get("enddate"), order2)})
json.dump(out, open("registers/fix_inflated_wo_%s_%s%s.json" % (STAMP, PID, "_dry" if DRY else ("_first" if FIRST else "")), "w"), indent=1)
L("SUMMARY chart %s: done %d hold %d (dry=%s)" % (PID, len(out["done"]), len(out["hold"]), DRY))
