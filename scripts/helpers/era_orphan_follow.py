# PLAIN ENGLISH (ERA Center - an 'orphan' money line whose charge was voided and re-created under a new charge number)
# What it fixes: when a visit is re-rendered to Dr. Effinger (medicaid_garland_g_fix), recoded, re-dated, or moved to the
#   patient's other chart (move_visit), AdvancedMD voids the charge and makes a new one. A payer that already had the OLD claim
#   pays that claim, and the 835 line then matches no live charge ('Procedure codes do not match'): the check sits on the ERA
#   list "for William" and the re-created visit stays unpaid or unbilled for good. Found 12/5/2026 on checks 1053664, 1053683
#   and 1053748 (10 days held; one of the three re-created visits was also listed in the Unbilled column every night).
# Decides: for every unvalidated MONEY line on the unposted checks, the live charge that replaced the voided one =
#   the same chart (or the chart a registers/move_visit_*.json entry names as the target of that visit), same CPT, same date
#   of service, same fee, not void, an open insurance balance, no payment from this check on it - and EXACTLY ONE such charge.
#   Every charge of that code on the old visit must be void (so this really is a void + re-create, not a second service).
#   Then it posts the line onto the live charge the ERA-linked way (payreasons.era_linked_xml: paid as paid capped at the open
#   balance, CO / OA adjustments written off by their code, PR amounts left on the visit for the secondary or the patient).
#   A visit that reaches $0 and is listed in Unbilled is released.
# Never touches: a line with no candidate or more than one (reported, stays for William), a claim where any money line cannot
#   be placed (the whole claim is left), the ERA Center Post button, the check itself (era_clear dismisses it on its next pass
#   once the money is on the charge), denial ($0) lines, reversals.
# Sends no claim, so no deceased check applies.
#   python3 era_orphan_follow.py                 # dry: prints the plan
#   python3 era_orphan_follow.py --live
#   python3 era_orphan_follow.py --check=1053664 [--live]     # one check only
import amd, payreasons, txh, resave, json, re, sys, time, glob, os, datetime
import xml.etree.ElementTree as ET

LIVE = "--live" in sys.argv
ONLY = {a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--check=")}
WS = os.path.dirname(os.path.abspath(__file__))
amd.login_cached()
f = lambda x: round(float(x or 0), 2)
num = lambda s: re.sub(r"\D", "", str(s or ""))
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
REG = {"run": stamp, "live": LIVE, "claims": [], "left": []}

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    open(os.path.join(WS, "era_orphan_follow.log"), "a").write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + line + "\n")

def mdy(iso):
    s = str(iso or "")[:10]
    return "%s/%s/%s" % (s[5:7], s[8:10], s[:4]) if "-" in s else s

def move_targets():
    """old visit id -> set of target chart ids, from the visit-move registers (ids only are read)."""
    idx = {}
    for fn in sorted(glob.glob(os.path.join(WS, "registers", "move_visit_*.json"))):
        try: data = json.load(open(fn))
        except Exception: continue
        for e in (data if isinstance(data, list) else data.get("moves") or data.get("visits") or []):
            if not isinstance(e, dict): continue
            src, tgt = e.get("source") or {}, e.get("target") or {}
            if src.get("visit") and tgt.get("pid"): idx.setdefault(num(src["visit"]), set()).add(num(tgt["pid"]))
    return idx

_TX = {}
def chart(pid):
    if pid not in _TX: _TX[pid] = txh.fetch(pid); time.sleep(0.2)
    return _TX[pid]

def live_candidates(pid, cpt, dos, fee, checkno):
    out = []
    for c in chart(pid).iter("charge"):
        if c.get("void") == "1" or c.get("proccode") != cpt or c.get("dos") != dos: continue
        if abs(f(c.get("fee")) - fee) > 0.005 or f(c.get("insbal")) <= 0.005: continue
        has = any(p.get("void") != "1" and (p.get("checknumber") or "").split("(")[0] == checkno for p in c.iter("payment"))
        if has: continue
        out.append({"pid": pid, "cid": num(c.get("id")), "vid": num(c.get("visit")), "insbal": f(c.get("insbal"))})
    return out

def old_visit_all_void(pid, vid, cpt):
    rows = [c for c in chart(pid).iter("charge") if num(c.get("visit")) == str(vid) and c.get("proccode") == cpt and f(c.get("fee")) > 0]
    return bool(rows) and all(c.get("void") == "1" for c in rows)

MOVES = move_targets()
checks = payreasons.checks_index(refresh=True)
log("== era_orphan_follow %s live=%s : %d unposted check(s)%s" % (stamp, LIVE, len(checks), (" only " + ",".join(sorted(ONLY))) if ONLY else ""))
for chkid in sorted(checks):
    if ONLY and chkid not in ONLY: continue
    try: d = payreasons.details(chkid, fresh=True)
    except Exception as e:
        log("   check %s details failed: %s" % (chkid, str(e)[:120])); continue
    for v in d.get("eracheckdetails") or []:
        money = [ch for ch in v.get("charges") or [] if f(ch.get("paymentamount")) > 0]
        orphan = [ch for ch in money if int(ch.get("chargedetailid") or -1) <= 0]
        if not orphan: continue
        opid, ovid = num(v.get("patientid")), num(v.get("visitid"))
        chk = payreasons.check_meta(chkid, v)
        checkno = str(chk.get("paymentnumber", "")).split("(")[0]
        rec = {"check": chkid, "old_chart": opid, "old_visit": ovid, "lines": [], "outcome": None}
        plan, ok_claim = [], len(orphan) == len(money)
        if not ok_claim: rec["why"] = "claim mixes matched and unmatched money lines"
        for ch in orphan:
            cpt, dos, fee = str(ch.get("chargecode") or ""), mdy(ch.get("dos")), f(ch.get("claimamount"))
            cands = []
            for pid in [opid] + sorted(MOVES.get(ovid, set()) - {opid}):
                cands += live_candidates(pid, cpt, dos, fee, checkno)
            line = {"cpt": cpt, "dos": dos, "fee": fee, "paid": f(ch.get("paymentamount")), "candidates": [(c["pid"], c["vid"], c["cid"]) for c in cands]}
            if len(cands) != 1:
                line["why"] = "no live replacement charge" if not cands else "more than one live candidate"; ok_claim = False
            elif not old_visit_all_void(opid, ovid, cpt):
                line["why"] = "the old visit still has a live charge of this code"; ok_claim = False
            else:
                c = cands[0]; pay, wo, code, resid = payreasons.line_amounts(ch, c["insbal"])
                line.update({"to_chart": c["pid"], "to_visit": c["vid"], "to_charge": c["cid"], "pay": pay, "wo": wo, "wocode": code, "residual": resid,
                             "pr_left": round(c["insbal"] - pay - wo, 2)})
                plan.append((c, ch, pay, wo, code))
            rec["lines"].append(line)
        if not ok_claim or not plan or len({(c["pid"], c["vid"]) for c, *_ in plan}) != 1:
            rec["outcome"] = "left"; rec.setdefault("why", "; ".join(l.get("why", "") for l in rec["lines"] if l.get("why")) or "lines land on different visits")
            REG["left"].append({"check": chkid, "old_visit": ovid, "why": rec["why"]}); REG["claims"].append(rec)
            log("   LEFT check %s old visit %s chart %s: %s" % (chkid, ovid, opid, rec["why"])); continue
        tpid, tvid = plan[0][0]["pid"], plan[0][0]["vid"]
        # the live visit's own profile goes on the payment line (the 835 names the old rendering profile)
        rt = ET.fromstring(resave.detail(plan[0][0]["cid"])); vis = rt.find(".//visit")
        v2 = dict(v); v2["profileid"] = num(vis.get("profile")) or v.get("profileid")
        lines = [(c["cid"], ch, pay, wo, code) for c, ch, pay, wo, code in plan]
        log("   PLAN check %s (%s) old visit %s chart %s -> chart %s visit %s: %s" % (chkid, checkno, ovid, opid, tpid, tvid,
            "; ".join("charge %s %s pay %.2f wo %.2f %s" % (cid, ch.get("chargecode"), pay, wo, code) for cid, ch, pay, wo, code in lines)))
        if not LIVE:
            rec["outcome"] = "dry"; REG["claims"].append(rec); continue
        try:
            xml, applied, wot = payreasons.era_linked_xml(tpid, chk, v2, lines)
            r = amd.post(xml); ok = 'success="1"' in r and "<Fault" not in r
        except Exception as e:
            ok, r, applied, wot = False, "EXC %s" % e, 0.0, 0.0
        rec["post"] = {"ok": ok, "applied": applied, "wo": wot, "head": re.sub(r"\s+", " ", str(r))[:160]}
        log("      addpayments-era -> %s applied %.2f wo %.2f %s" % (ok, applied, wot, rec["post"]["head"][:100]))
        time.sleep(1.2)
        _TX.pop(tpid, None)
        after = payreasons.visit_state(tpid, tvid)
        good = ok and all(any(p["void"] != "1" and abs(p["amount"] - pay) < 0.011 and p["reasons"] for c in after if c["cid"] == cid for p in c["pays"]) for cid, ch, pay, wo, code in lines)
        left = round(sum(c["insbalance"] for c in after), 2)
        rec["after"] = [{"cid": c["cid"], "insbal": c["insbalance"], "patbal": c["patbalance"]} for c in after]
        rec["outcome"] = "posted" if good else ("posted-unverified" if ok else "post-failed")
        if good and left <= 0.005 and round(sum(c["patbalance"] for c in after), 2) <= 0.005:
            listed = any(r_["visitid"] == str(tvid) for r_ in payreasons.unbilled_rows(all_rows=True))
            if listed:
                rok, msg = payreasons.release_visit(tvid); rec["released"] = rok
                log("      visit %s at $0 and listed in Unbilled -> release %s" % (tvid, rok))
        if rec["outcome"] != "posted": REG["left"].append({"check": chkid, "old_visit": ovid, "why": rec["outcome"]})
        REG["claims"].append(rec)
fn = os.path.join(WS, "registers", "era_orphan_follow_%s%s.json" % (stamp, "" if LIVE else "_dry"))
if os.path.exists(fn):   # two starts in the same minute (one check each) share one register - never overwrite a live record
    try:
        prev = json.load(open(fn)); REG["claims"] = (prev.get("claims") or []) + REG["claims"]; REG["left"] = (prev.get("left") or []) + REG["left"]
    except Exception: fn = fn.replace(".json", "_%s.json" % time.strftime("%S", time.gmtime()))
json.dump(REG, open(fn, "w"), indent=1, default=str)
log("RESULT era_orphan_follow: claims %d, posted %d, dry %d, left %d, live=%s -> %s" % (len(REG["claims"]), sum(1 for c in REG["claims"] if c["outcome"] == "posted"),
    sum(1 for c in REG["claims"] if c["outcome"] == "dry"), len(REG["left"]), LIVE, os.path.basename(fn)))
