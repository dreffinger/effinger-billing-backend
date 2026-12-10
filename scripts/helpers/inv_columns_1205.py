# PLAIN ENGLISH (Unbilled column - read-only chart investigation, chat billing run 12/5/2026)
# Decides: nothing. For every visit listed in the Unbilled column by the scan it reads the chart's insurance plans
#   (getdemographic), the visit's own insurance order (charge detail) and the visit's transaction history
#   (gettxhistory visitid=): charges, last-billed carrier, bill date, payments with their reason codes, write-offs, balances.
# Writes: registers/inv_columns_<stamp>.json (chart ids, visit ids, dates, dollars - no names, no member numbers).
# Never touches: AdvancedMD writes of any kind; no login of its own (amd.login_cached() re-uses the run's token).
#   python3 inv_columns_1205.py <scan folder> [--only=PRIOR|DATES|OTHER]
import amd, txh, resave, payreasons, json, re, sys, time, collections
import xml.etree.ElementTree as ET

SCAN = sys.argv[1]
ONLY = ([a[7:] for a in sys.argv[2:] if a.startswith("--only=")] or [""])[0]
amd.login_cached()
num = lambda s: re.sub(r"\D", "", str(s or ""))

def short(e):
    e = e.lower()
    if "prior payor" in e: return "PRIOR"
    if "outside insurance coverage" in e: return "DATES"
    if "insurance order is missing" in e: return "ORDER"
    if "msp code" in e: return "MSP"
    if "one or more charges" in e: return "CHGERR"
    return e[:40]

try:
    CARS = json.load(open("carriers.json"))
except Exception:
    CARS = {}
def carcode(carid):
    n = num(carid)
    if isinstance(CARS, dict):
        for k, v in CARS.items():
            if num(k) == n and n: return v if isinstance(v, str) else (v.get("code") or v.get("name") or k)
            if isinstance(v, (str, int)) and num(v) == n and n: return k
            if isinstance(v, dict) and num(v.get("id") or v.get("carrier") or "") == n and n: return k
    return "car" + n

def plans(pid):
    r = amd.post('<ppmdmsg action="getdemographic" class="demographics" msgtime="%s" patientid="%s" nocookie="1"/>' % (amd._msgtime(), pid))
    pl = []
    for t in re.findall(r"<insplan [^>]*>", r):
        a = dict(re.findall(r'(\w+)="([^"]*)"', t))
        if not a.get("id"): continue
        pl.append({"ins": num(a.get("id")), "car": carcode(a.get("carrier")), "carid": a.get("carrier", ""), "seq": a.get("sequence", ""),
                   "begin": a.get("begindate", ""), "end": a.get("enddate", ""), "coverage": a.get("coverage", ""),
                   "has_member_id": bool((a.get("subscribernum") or "").strip()), "eligdate": a.get("eligibilitydate", a.get("eligdate", "")),
                   "eligstatus": a.get("eligibilitystatus", a.get("eligstatus", ""))})
    m = re.search(r'<patient [^>]*?insorder="([^"]*)"', r)
    dd = re.search(r'<patient [^>]*?deceased(?:date)?="([^"]*)"', r)
    return pl, (m.group(1) if m else ""), (dd.group(1) if dd else "")

d = json.load(open(SCAN + "/summary_before.json"))
visits = collections.OrderedDict()
for r in d["unbilled"]:
    v = visits.setdefault(r["id"], {"vid": r["id"], "pid": r["patientid"], "rowcar": set(), "errs": set(), "cids": []})
    if r.get("carriercode"): v["rowcar"].add(r["carriercode"])
    for e in r["_errs"]: v["errs"].add(short(e))
    for c in r["_chgs"]:
        if c["id"] not in v["cids"]: v["cids"].append(c["id"])

def klass(v):
    if v["errs"] == {"PRIOR"}: return "PRIOR"
    if v["errs"] == {"DATES"}: return "DATES"
    return "OTHER"

out = {"scan": SCAN, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "charts": {}, "visits": []}
chart_cache = {}
for vid, v in visits.items():
    if ONLY and klass(v) != ONLY: continue
    pid = v["pid"]
    if pid not in chart_cache:
        try:
            pl, order, dec = plans(pid)
        except Exception as e:
            pl, order, dec = [], "ERR %s" % e, ""
        chart_cache[pid] = (pl, order, dec)
        out["charts"][pid] = {"plans": pl, "insorder": order, "deceased_attr": dec}
        print("CHART %s insorder=[%s] %s" % (pid, order, " | ".join("%s:%s %s-%s cov%s%s" % (p["seq"], p["car"], p["begin"] or "?", p["end"] or "open", p["coverage"], "" if p["has_member_id"] else " NO-ID") for p in pl) or "NO PLANS"), flush=True)
        time.sleep(0.25)
    rec = {"vid": vid, "pid": pid, "errs": sorted(v["errs"]), "rowcar": sorted(v["rowcar"]), "charges": []}
    try:
        root = txh.fetch_visit(pid, vid)
        st = payreasons.visit_state(pid, vid, root)
        billd = {num(c.get("id")): (c.get("billdate") or c.get("datebilled") or "") for c in root.iter("charge")}
        mods = {num(c.get("id")): (c.get("modifiers") or c.get("modcodes") or "") for c in root.iter("charge")}
    except Exception as e:
        st, billd, mods = [], {}, {}
        rec["read_error"] = str(e)[:200]
    try:
        vis, pat, allc = resave.visit_charges(num(v["cids"][0]))
        rec["visit_insorder"] = vis.get("insorder", "")
        rec["order_list"] = resave.order_list(vis)
        rec["facility"] = vis.get("facility", "")
        rec["refplan_preauth"] = bool((vis.get("preauth") or "").strip())
        rec["billed_reasons"] = resave.billed_reasons(allc)
        det = {num(c.get("id")): c for c in allc}
    except Exception as e:
        det = {}
        rec["detail_error"] = str(e)[:200]
    for c in st:
        dc = det.get(c["cid"])
        ch = {"cid": c["cid"], "cpt": c["cpt"], "dos": c["dos"], "fee": c["fee"], "paid": c["paid"], "insbal": c["insbalance"], "patbal": c["patbalance"],
              "lastcar": c["carrier"], "billdate": billd.get(c["cid"], ""), "mods": mods.get(c["cid"], ""),
              "billins": (dc.get("billins") if dc is not None else ""), "finclass": (dc.get("finclasscode") if dc is not None else ""),
              "insbilled": (dc.get("insbilled") if dc is not None else ""),
              "pays": [{"car": p["carrier"], "amt": p["amount"], "date": p["date"], "check": p["checkno"], "void": p["void"], "reasons": p["reasons"]} for p in c["pays"]],
              "wos": [{"code": w["code"], "amt": w["amount"], "date": w["date"], "void": w["void"]} for w in c["wos"]]}
        rec["charges"].append(ch)
    out["visits"].append(rec)
    line = "  V %s %s order=[%s] list=[%s]" % (vid, "+".join(rec["errs"]), rec.get("visit_insorder", "?"), rec.get("order_list", "?"))
    for ch in rec["charges"]:
        pays = "; ".join("%s $%.2f %s chk=%s%s r=%s" % (p["car"], p["amt"], p["date"], p["check"][:14], " VOID" if p["void"] == "1" else "", ",".join("%s:%.2f" % (a, b) for a, b in p["reasons"])) for p in ch["pays"]) or "no payments"
        wos = "; ".join("%s $%.2f %s%s" % (w["code"], w["amt"], w["date"], " VOID" if w["void"] == "1" else "") for w in ch["wos"])
        line += "\n     C %s %s %s fee%.2f ins%.2f pat%.2f last=%s billed=%s m=%s bi=%s fc=%s | %s%s" % (ch["cid"], ch["dos"], ch["cpt"], ch["fee"], ch["insbal"], ch["patbal"], ch["lastcar"], ch["billdate"], ch["mods"], ch["billins"], ch["finclass"], pays, (" | WO " + wos) if wos else "")
    if rec.get("read_error") or rec.get("detail_error"): line += "\n     READ PROBLEM: %s %s" % (rec.get("read_error", ""), rec.get("detail_error", ""))
    print(line, flush=True)
    time.sleep(0.25)

stamp = time.strftime("%Y-%m-%dT%H%MZ", time.gmtime())
fn = "registers/inv_columns_%s%s.json" % (stamp, ("_" + ONLY) if ONLY else "")
json.dump(out, open(fn, "w"), indent=1)
print("saved", fn, "visits", len(out["visits"]), "charts", len(out["charts"]))
