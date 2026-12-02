# PLAIN ENGLISH (nightly cascade 2026-12-02T0535Z, pre-check rule (a)): new feed visits (DOS 11/29-12/01) billed Medicare-first on
#   Medicare Advantage members whose chart order 1 is their Blue Cross MA plan (already on the chart, re-pointed the same way 11/25 and
#   11/28): chart 17472826 (BCBS of Michigan MA) and chart 17473090 (HCSC MA). Same as precheck_ma_1128.py, but the visits are found
#   from the live chart: unpaid, not void, DOS 11/29-12/01, visit insorder not already "1". dx_primary_fix.plan first (a never-primary
#   first code stops it), then freq1_visit.reroute(vid, cid, "1", 1) - full-visit echo of the order, ONE frequency-1 rebill.
# Never touches: other visits, paid visits, plans. Usage: python3 precheck_ma_1202.py [--live]
import amd, txh, dx_primary_fix, freq1_visit, json, sys, datetime
LIVE = "--live" in sys.argv
PIDS = ["17472826", "17473090"]
LO, HI = datetime.date(2026, 11, 29), datetime.date(2026, 12, 1)
amd.login_cached(); out = []
for pid in PIDS:
    root = txh.fetch(pid); byv = {}
    for c in root.iter("charge"):
        a = c.attrib
        if a.get("void") == "1" or (a.get("fee") or "").startswith("-") or not a.get("dos"): continue
        d = datetime.datetime.strptime(a["dos"], "%m/%d/%Y").date()
        if not (LO <= d <= HI): continue
        paid = any(p.get("void") != "1" and float(p.get("amount") or 0) != 0 for p in c.iter("payment"))
        v = byv.setdefault(a.get("visit"), {"cid": a.get("id"), "dos": str(d), "paid": False, "carrier": a.get("carrier")})
        v["paid"] |= paid
    for vid, v in sorted(byv.items()):
        cid = v["cid"]
        vis, pat, allc, m = dx_primary_fix.visit_dx(cid)
        line = {"pid": pid, "visit": vid, "charge": cid, "dos": v["dos"], "carrier": v["carrier"], "insorder_before": vis.get("insorder")}
        if v["paid"]: line["result"] = "skip - payment posted"; print(line); out.append(line); continue
        if (vis.get("insorder") or "").split(",")[0] == "1": line["result"] = "skip - already order 1"; print(line); out.append(line); continue
        codes = [m.get(x, x) for x in (allc[0].get("diagcodes") or "").split()]
        action, new = dx_primary_fix.plan(codes); line["dx_action"] = action
        if action != "ok": line["result"] = "STOP - never-primary first diagnosis, dx cascade first"; print(line); out.append(line); continue
        r = freq1_visit.reroute(vid, cid, "1", 1, dry=not LIVE); line["result"] = str(r)[:220]
        print(line); out.append(line)
json.dump(out, open("registers/precheck_ma_2026-12-02T0535Z%s.json" % ("" if LIVE else "_dry"), "w"), indent=1)
