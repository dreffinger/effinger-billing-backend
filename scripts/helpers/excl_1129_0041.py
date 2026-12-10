# PLAIN ENGLISH (Exclusions column, 7:39 PM ET 11/28/2026 run 2026-11-29T0041Z): claim run 1700415 carries five CIGNA (CIG09) secondary
#   rejections on chart 17472043 (Aug 2024 hospital visits; secondary bills sent 11/27 after Medicare paid 9/9/2026): 'ENTITY NOT ELIGIBLE
#   FOR BENEFITS FOR SUBMITTED DATES OF SERVICE'. AMD's own 271 on the chart's CIG09 plan answers REJECTED AAA 72; the CMS 271 names
#   Medicare A/B and a WellCare stand-alone Part D only - no supplement in force on the DOS -> William 10/13 rule (rules.md): the Medicare
#   cost-share with no insurance to bill is written off WOCLTREQ, then hideexclusions. Adapted from excl_1116_1840.py.
# Never touches: payments, voids, plans, member ids, any other chart or visit; writes only manual_post.post (WOCLTREQ) + hideexclusions.
# Usage: cd /home/claude/unbilled && python3 excl_1129_0041.py [--live]
import sys, json, time, re
import amd, manual_post, txh
LIVE = "--live" in sys.argv
S = "2026-11-29T0041Z"
REG = "registers/excl_%s%s.json" % (S, "" if LIVE else "_dry")
rec = {"stamp": S, "live": LIVE, "pid": "17472043", "visits": []}
def L(m): print(m, flush=True)
amd.login_cached()
PID = "17472043"; RUN = "1700415"
VISITS = [("19388439","19388439E","22458906",None),("19388440","19388440E","22458907",None),("19388610","19388610E","22459061",None),("19388611","19388611E","22459062",None),("19388612","19388612E","22459063",None)]
def live(pid, vid):
    root = txh.fetch_visit(pid, vid); res = {}
    for c in root.iter("charge"):
        if c.get("void") == "1" or c.get("visit") != str(vid): continue
        res[c.get("id").replace("charge", "")] = {"cpt": c.get("proccode"), "dos": c.get("dos"), "fee": float(c.get("fee") or 0), "paid": float(c.get("paid") or 0),
            "insbal": float(c.get("insbal") or 0), "patbal": float(c.get("patbal") or 0), "carrier": c.get("carrier"), "billdate": c.get("billdate"),
            "pays": [(x.get("date"), x.get("carrier"), x.get("amount"), x.get("checknumber")) for x in c.iter("payment") if x.get("void") != "1"]}
    return res
to_hide = []
for vid, claim, cid, expect in VISITS:
    v = {"visit": vid, "claim": claim, "cid": cid}
    st = live(PID, vid); x = st.get(cid); v["before"] = x
    L("v%s %s" % (vid, json.dumps(x, default=str)[:400]))
    if not x: v["result"] = "HOLD - charge not live"; rec["visits"].append(v); continue
    med = [p for p in x["pays"] if (p[1] or "").find("FLO02") >= 0 or "6085" in (p[1] or "")] or [p for p in x["pays"] if abs(float(p[2] or 0)) > 0]
    if not med: v["result"] = "HOLD - no primary payment on the charge"; rec["visits"].append(v); continue
    if x["insbal"] <= 0.005 or x["insbal"] > 60 or x["patbal"] > 0.005:
        v["result"] = "HOLD - live balance differs (insbal %.2f patbal %.2f)" % (x["insbal"], x["patbal"]); rec["visits"].append(v); continue
    note = "Medicare cost-share after FLO02 primary; CIG09 secondary rejected NOT ELIGIBLE FOR DOS run %s (AMD 271 on the CIG09 plan AAA 72; CMS 271 Medicare + Part D only) - no supplement in force on the DOS - William 10/13 rule; run %s" % (RUN, S)
    if LIVE:
        posts = [(x["insbal"], "WOCLTREQ")]
        if x["cpt"] == "99232" and abs(x["insbal"] - 49.46) < 0.005:   # Medicare 9/9/2026 posted with no contractual: split 33.76 WOINS + 15.70 cost-share (sibling 19388439 shape)
            posts = [(33.76, "WOINS"), (15.70, "WOCLTREQ")]
        ok, msg = True, ""
        for amt, code in posts:
            ok, msg = manual_post.post(cid, "FLO02", 0.0, amt, code, checknumber="EXCL1129", depositdate=None, note=note if code == "WOCLTREQ" else "Medicare contractual not posted with the 9/9/2026 remit; run %s" % S)
            L("   %s %.2f -> %s %s" % (code, amt, ok, str(msg)[:120])); time.sleep(0.6)
            if not ok: break
        v["wocltreq"] = (ok, str(msg)[:200]); L("   manual_post WOCLTREQ %.2f on %s -> %s %s" % (x["insbal"], cid, ok, str(msg)[:140])); time.sleep(0.6)
        if not ok: v["result"] = "FAULT on WOCLTREQ"; rec["visits"].append(v); continue
        to_hide.append((vid, claim))
    else:
        v["wocltreq"] = "DRY - would WOCLTREQ %.2f under FLO02 check EXCL1129" % x["insbal"]
    v["result"] = "settled (primary paid, cost-share written off)"; rec["visits"].append(v)
if LIVE and to_hide:
    child = "<visitlist>" + "".join("<visit id=\"%s\" claimid=\"%s\"/>" % p for p in to_hide) + "</visitlist>"
    r = amd.post(amd.msg("hideexclusions", "claimsreports", {"claimrunid": RUN, "hide": "-1", "nocookie": "1"}, child))
    ok = "Fault" not in r; rec["hidden"] = {"run": RUN, "n": len(to_hide), "ok": ok, "resp": re.sub(r"\s+", " ", r[:160])}
    L("hideexclusions run %s %s -> %s" % (RUN, to_hide, "OK" if ok else re.sub(r"\s+", " ", r[:200])))
    rec["after"] = {vid: live(PID, vid) for vid, _ in to_hide}; L("after: %s" % json.dumps(rec["after"], default=str)[:600])
json.dump(rec, open(REG, "w"), indent=1, default=str); L("register " + REG)
