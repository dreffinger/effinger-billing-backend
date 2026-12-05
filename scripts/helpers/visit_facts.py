# PLAIN ENGLISH (read-only: the facts every rule needs before a claim is re-sent, settled or completed - one visit at a time)
# What it prints, per chart:visit pair: the chart's plans (sequence, carrier, dates, coverage), the visit's insurance order, place of service,
#   every live charge (code, date, fee, insurance and patient balance, last-billed carrier) with its payments (carrier, amount, date, reason
#   codes) and write-offs, the claims AdvancedMD has billed for the charge (carrier, date, X = crossover mark: the supplement already holds
#   the claim), the run history of re-sends for the visit (registers/rebill_log.jsonl), whether the visit is on the timely-filing watch
#   (William 10/6/2026: never re-send a watch visit), and whether the date of service falls after a date of death on the guard's cache.
# Why: William 10/14/2026 - "read the transaction history first"; a visit that carries the primary's payment is settled, never re-billed, and a
#   claim a supplement already holds (crossover X) is never sent a second time.
# Writes: registers/visit_facts_<stamp>.json (chart/visit/charge ids, dates, dollars, codes; no names, no member numbers, no dates of death).
# Never touches: AdvancedMD writes of any kind; no login of its own. Sends no claim.
#   python3 visit_facts.py 21577:19389101 21577:19389662 ...
import amd, txh, resave, payreasons, manual_post, json, re, sys, os, time, datetime
import xml.etree.ElementTree as ET

amd.login_cached()
WS = os.path.dirname(os.path.abspath(__file__))
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
num = lambda s: re.sub(r"\D", "", str(s or ""))
mask = lambda s: re.sub(r"\d{9,}", lambda m: "#" * (len(m.group(0)) - 3) + m.group(0)[-3:], str(s or ""))
CODE_OF = {v: k for k, v in manual_post.CAR.items()}
pairs = [a.split(":") for a in sys.argv[1:] if ":" in a]

REB = []
try:
    for line in open(os.path.join(WS, "registers", "rebill_log.jsonl")):
        try: REB.append(json.loads(line))
        except Exception: pass
except FileNotFoundError: pass
try:
    WATCH = json.dumps(json.load(open(os.path.join(WS, "registers", "tf_writeoff_watch.json"))).get("items") or [])
except Exception: WATCH = ""
try:
    import deceased_guard
    DEAD = deceased_guard._load()
except Exception: DEAD = {}

def iso(mdy):
    m = re.match(r"(\d\d)/(\d\d)/(\d{4})", str(mdy or "").strip()); return "%s-%s-%s" % (m.group(3), m.group(1), m.group(2)) if m else ""

_PL = {}
def plans(pid):
    if pid not in _PL:
        r = amd.post('<ppmdmsg action="getdemographic" class="demographics" msgtime="%s" patientid="%s" nocookie="1"/>' % (amd._msgtime(), pid))
        out = []
        for t in re.findall(r"<insplan [^>]*>", r):
            a = dict(re.findall(r'(\w+)="([^"]*)"', t))
            if a.get("id"): out.append({"ins": num(a["id"]), "seq": a.get("sequence", ""), "code": CODE_OF.get(a.get("carrier", ""), a.get("carrier", "")),
                                        "begin": a.get("begindate", ""), "end": a.get("enddate", ""), "cov": a.get("coverage", ""),
                                        "has_id": bool((a.get("subscribernum") or "").strip())})
        m = re.search(r'<patient [^>]*?insorder="([^"]*)"', r)
        _PL[pid] = (out, m.group(1) if m else ""); time.sleep(0.2)
    return _PL[pid]

OUT = {"run": stamp, "visits": []}
for pid, vid in pairs:
    rec = {"pid": pid, "vid": vid}
    try:
        pl, porder = plans(pid)
        rec["plans"], rec["chart_order"] = pl, porder
        st = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
        rec["charges"] = [{"cid": c["cid"], "cpt": c["cpt"], "dos": c["dos"], "fee": c["fee"], "paid": c["paid"], "insbal": c["insbalance"], "patbal": c["patbalance"],
                           "lastcar": c["carrier"],
                           "pays": [{"car": p["carrier"], "amt": p["amount"], "date": p["date"], "void": p["void"], "reasons": p["reasons"]} for p in c["pays"] if p["void"] != "1"],
                           "wos": [{"code": w["code"], "amt": w["amount"], "date": w["date"]} for w in c["wos"] if w["void"] != "1"]} for c in st]
        first = rec["charges"][0]["cid"] if rec["charges"] else None
        if first:
            root = ET.fromstring(resave.detail(first)); vis = root.find(".//visit")
            rec["visit_order"] = vis.get("insorder", "") if vis is not None else ""
            rec["facility"] = vis.get("facility", "") if vis is not None else ""
            bills = []
            for ch in root.iter("charge"):
                if ch.get("void") == "1": continue
                rec.setdefault("pos", ch.get("pos", ""))
                for b in ch.iter("insbill"):
                    a = {k: v for k, v in b.attrib.items() if not re.search(r"name|subscriber|member|policy", k, re.I)}
                    bills.append({"cid": num(ch.get("id")), **{k: a[k] for k in a if k in ("carrier", "sequence", "datebilled", "billdate", "paperedi", "status", "claimid", "frequency")}})
                for k in ("insbilled", "lastbilledcarrier", "datebilled", "aging"):
                    rec.setdefault("detail_" + k, ch.get(k, ""))
            rec["billed"] = bills[:30]
        rec["resends"] = [{k: e.get(k) for k in ("at", "seq", "status", "by")} for e in REB if str(e.get("visit")) == str(vid)][-8:]
        rec["on_tf_watch"] = bool(WATCH) and ('"%s"' % vid in WATCH or ": %s" % vid in WATCH or str(vid) in WATCH)
        d = DEAD.get(num(pid)) if isinstance(DEAD, dict) else None
        dod = iso(d.get("dod")) if isinstance(d, dict) and d.get("dod") else ""
        if isinstance(d, dict) and d.get("dod") and not dod:
            dod = str(d.get("dod"))[:10] if re.match(r"\d{4}-\d\d-\d\d", str(d.get("dod"))) else "?"
        rec["after_death"] = (dod not in ("", "?")) and any(iso(c["dos"]) > dod for c in rec["charges"])
        rec["death_on_record"] = bool(dod)
    except Exception as e:
        rec["error"] = str(e)[:160]
    OUT["visits"].append(rec)
    # one compact block per visit
    print("== chart %s visit %s  order[%s] chart-order[%s] fac %s pos %s  insbilled=%s lastbilled=%s datebilled=%s  watch=%s death_on_record=%s AFTER_DEATH=%s" % (
        pid, vid, rec.get("visit_order"), rec.get("chart_order"), rec.get("facility"), rec.get("pos"), rec.get("detail_insbilled"), rec.get("detail_lastbilledcarrier"),
        rec.get("detail_datebilled"), rec.get("on_tf_watch"), rec.get("death_on_record"), rec.get("after_death")))
    print("   plans:", " | ".join("%s:%s %s-%s cov%s%s" % (p["seq"], p["code"], p["begin"] or "?", p["end"] or "open", p["cov"], "" if p["has_id"] else " NO-ID") for p in rec.get("plans", [])))
    for c in rec.get("charges", []):
        pays = "; ".join("%s $%.2f %s %s" % (p["car"], p["amt"], p["date"], ",".join("%s:%.2f" % (a, b) for a, b in p["reasons"])) for p in c["pays"]) or "no payments"
        wos = "; ".join("%s $%.2f %s" % (w["code"], w["amt"], w["date"]) for w in c["wos"])
        print("   C %s %s %s fee %.2f ins %.2f pat %.2f last=%s | %s%s" % (c["cid"], c["cpt"], c["dos"], c["fee"], c["insbal"], c["patbal"], c["lastcar"], pays, (" | WO " + wos) if wos else ""))
    if rec.get("billed"): print("   billed:", " ; ".join("%s seq%s %s %s%s" % (b.get("cid"), b.get("sequence", "?"), b.get("carrier", ""), b.get("datebilled") or b.get("billdate", ""), " X" if b.get("paperedi") == "X" else "") for b in rec["billed"][:12]))
    if rec.get("resends"): print("   resends:", " ; ".join("%s seq%s %s %s" % (str(e["at"])[:16], e["seq"], e["status"], e["by"]) for e in rec["resends"]))
    if rec.get("error"): print("   ERROR", rec["error"])
    time.sleep(0.2)
fn = os.path.join(WS, "registers", "visit_facts_%s.json" % stamp)
json.dump(OUT, open(fn, "w"), indent=1, default=str)
print("saved", os.path.basename(fn), "visits", len(OUT["visits"]))
