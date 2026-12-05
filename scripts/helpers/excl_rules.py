# PLAIN ENGLISH (Exclusions column - the standing-rule pass over every open rejected claim; replaces the dated one-off excl_<date>.py scripts)
# What it fixes: rejected claims sat in the column for days (and the 6-hourly run re-sent some of them into the same rejection) because only
#   duplicate and crossover rows were handled by the engine; everything else waited for a chat pass that wrote a new script with visit ids typed in.
# Decides, per row of a fresh re-list (William 10/14/2026: re-list right before acting), in this order:
#   0. RULE A, step 1 (10/14/2026), on every row: a charge whose Medicare (FLO02) payment names a contractual (CO-45 / CO-253 / CO-144) that was
#      never written off gets WOINS for the missing amount under FLO02 - the payer's own adjustment; nothing else about the row changes.
#   1. CROSSOVER (William 9/20/2026, the Florida Blue Medigap crossover-wait rule): a BCBS row whose every error is PREF0283 / PREF0264
#      'missing payer doc control num', Medicare answered EVERY charge of the visit with cost-share only (PR-1 deductible / PR-2 coinsurance /
#      PR-3 copay - a PR-27 or other denial does not count), BCBS paid nothing, and the open insurance balance equals that cost-share (after step 0)
#      -> the row is COMPLETED and never re-sent: Medicare's crossover carries the cost-share to Florida Blue. 12/5/2026: these visits already carry
#      frequency 1, so the 10/14 'resend as an original' reading of PREF0283 only loops them (11/25: three re-sent, all rejected again).
#   2. STROKE (William 9/1/2026): 'ACUTE ISCHEMIC STROKE DIAGNOSIS SHOULD NOT BE BILLED IN AN OUTPATIENT SETTING' on a visit with no payment and a
#      place of service that is not the hospital (21) -> I63.9 is swapped to I69.30 (i63_apply.swap_and_rebill: full-echo resave, ONE rebill to the
#      visit's first plan), then the row is completed.
#   3. ADMISSION DATE: 'MISSING RELATED ADMISSION DATE' (PDTP0303) on an unpaid visit -> the hospitalization-from date = the DOS of the visit's own
#      99221-99223, else the latest 99221-99223 on the chart within 45 days before the DOS (none -> left, never guessed); written on the visit's
#      extra-insurance info for every code, read back, then freq1_visit.run sends ONE frequency-1 claim to the visit's first plan; row completed.
#   Everything else is LEFT and printed with the reason it needs a person or a lookup: carrier record (PREF0288 payer id, missing payer city /
#   state), VA member id (ICN / EDIPI), wrong member (cascade: AMD 271, Stedi), Medicare denial (PR-27), other.
# Guards: one action per visit per run; every re-send goes through amd.rebill_charge (deceased guard: nothing is sent for a date of service after a
#   date of death; one rebill per visit per run); a visit on the timely-filing watch (registers/tf_writeoff_watch.json) is never re-sent; a re-send
#   rule never touches a visit that carries any payment. Write-offs only WOINS (Rule A's contractual), under the paying carrier.
# Never touches: plans, member ids, payments, voids, carrier records, any row a rule above does not name.
#   python3 excl_rules.py                    # dry: every row's rule and plan
#   python3 excl_rules.py --live
#   python3 excl_rules.py --only=19462121,19416417 [--live]
#   register -> registers/excl_rules_<stamp>[_dry].json ; log -> excl_rules.log
import amd, txh, resave, payreasons, manual_post, freq1_visit, json, re, sys, os, time, datetime
import xml.etree.ElementTree as ET

LIVE = "--live" in sys.argv
ONLY = {x for a in sys.argv[1:] if a.startswith("--only=") for x in a.split("=", 1)[1].split(",") if x}
WS = os.path.dirname(os.path.abspath(__file__))
amd.login_cached()
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
TAG = "EXCLRULES" + datetime.datetime.now(datetime.timezone.utc).strftime("%m%d")
num = lambda s: re.sub(r"\D", "", str(s or ""))
mask = lambda s: re.sub(r"\d{9,}", lambda m: "#" * (len(m.group(0)) - 3) + m.group(0)[-3:], s or "")
CONTRACTUAL = {"CO45", "CO253", "CO144"}
COSTSHARE = {"PR1", "PR2", "PR3"}
ADMIT_CODES = {"99221", "99222", "99223"}
REG = {"run": stamp, "live": LIVE, "rows": [], "left": []}

def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True)
    open(os.path.join(WS, "excl_rules.log"), "a").write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + line + "\n")

def code(c): return str(c).upper().replace("-", "").replace(" ", "")

def relist():
    x = amd.post(amd.msg("getclaimexclusionclaimruns", "claimsreports", {"nocookie": "1"}), timeout=150)
    runs = [dict(re.findall(r'(\w+)="([^"]*)"', m)) for m in re.findall(r"<claimrun [^>]*/?>", x)]
    if runs and ("claimcount" in runs[0] or "exclusioncount" in runs[0]):
        runs = [r for r in runs if int(r.get("claimcount") or r.get("exclusioncount") or 0) > 0]
    rows = []
    for r in runs:
        rid = r.get("id")
        y = amd.post(amd.msg("getclaimexclusioncharges", "claimsreports", {"claimrunid": rid, "clearinghouse": "1", "payer": "1", "nocookie": "1"}), timeout=150)
        for m in re.finditer(r"<visit [^>]*>(.*?)</visit>", y, re.S):
            a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(0).split(">")[0] + ">"))
            errs = [dict(re.findall(r'(\w+)="([^"]*)"', e)) for e in re.findall(r"<error [^>]*/?>", m.group(1))]
            rows.append({"run": rid, "visit": a.get("id"), "claimid": a.get("claimid"), "pid": a.get("patientid"),
                         "carrier": a.get("carriercodeshort") or (a.get("carriercode") or "").split(" ")[0],
                         "errors": [e.get("name") or e.get("text") or "" for e in errs]})
        time.sleep(0.3)
    return rows

def watch_text():
    try: return json.dumps(json.load(open(os.path.join(WS, "registers", "tf_writeoff_watch.json"))).get("items") or [])
    except Exception: return ""
WATCH = watch_text()

def complete(row):
    if not LIVE: return True, "dry"
    lst = '<visit id="%s" claimid="%s"/>' % (row["visit"], row["claimid"])
    x = amd.post(amd.msg("hideexclusions", "claimsreports", {"claimrunid": row["run"], "hide": "-1", "nocookie": "1"}, "<visitlist>%s</visitlist>" % lst), timeout=120)
    return ('success="1"' in x and "Fault" not in x), re.sub(r"\s+", " ", x[:160])

def medicare_view(st):
    """per live charge: Medicare's contractual, cost-share and denial amounts, write-offs already posted, BCBS money."""
    out = []
    for c in st:
        fl = [p for p in c["pays"] if p["void"] != "1" and p["carrier"] == "FLO02" and p["reasons"]]
        contr = round(sum(a for p in fl for k, a in p["reasons"] if code(k) in CONTRACTUAL), 2)
        cost = round(sum(a for p in fl for k, a in p["reasons"] if code(k) in COSTSHARE), 2)
        other_pr = round(sum(a for p in fl for k, a in p["reasons"] if code(k).startswith("PR") and code(k) not in COSTSHARE), 2)
        wos = round(sum(w["amount"] for w in c["wos"] if w["void"] != "1"), 2)
        bcbs = round(sum(p["amount"] for p in c["pays"] if p["void"] != "1" and p["carrier"] == "BCBS"), 2)
        out.append({"cid": c["cid"], "cpt": c["cpt"], "dos": c["dos"], "insbal": c["insbalance"], "patbal": c["patbalance"], "answered": bool(fl),
                    "contractual": contr, "costshare": cost, "other_pr": other_pr, "wos": wos, "missing_contractual": round(max(0.0, contr - wos), 2), "bcbs_paid": bcbs,
                    "any_payment": any(p["void"] != "1" for p in c["pays"])})
    return out

def admission_date(pid, vid, st):
    own = [c for c in st if c["cpt"] in ADMIT_CODES]
    if own: return own[0]["dos"], "the visit's own %s" % own[0]["cpt"]
    dos = min(datetime.datetime.strptime(c["dos"], "%m/%d/%Y") for c in st)
    best = None
    for c in txh.fetch(pid).iter("charge"):
        if c.get("void") == "1" or c.get("proccode") not in ADMIT_CODES: continue
        try: d = datetime.datetime.strptime(c.get("dos") or "", "%m/%d/%Y")
        except ValueError: continue
        if dos - datetime.timedelta(days=45) <= d <= dos and (best is None or d > best[0]): best = (d, c.get("proccode"))
    return (best[0].strftime("%m/%d/%Y"), "%s on %s within 45 days" % (best[1], best[0].strftime("%m/%d/%Y"))) if best else (None, "no 99221-99223 within 45 days before the DOS")

def kind(errs):
    E = " || ".join(errs).upper()
    if errs and all(re.search(r"PREF0283|PREF0264", e, re.I) for e in errs): return "CROSSOVER?"
    if "ACUTE ISCHEMIC STROKE" in E: return "STROKE"
    if "MISSING RELATED ADMISSION DATE" in E or "PDTP0303" in E: return "ADMIT"
    if "PREF0288" in E or "MISSING PAYER CITY" in E or "MISSING STATE CODE" in E: return "LEAVE carrier record (William's master files)"
    if "NPV074" in E or "SUBSCRIBER ICN" in E: return "LEAVE VA member id: the veteran's ICN (17) or EDIPI (10) from a facesheet"
    if re.search(r"ENTITY NOT FOUND|INVALID MBR|MBR NOT VALID|ELIGIBILITY NOT FOUND|SUBSCRIBER AND SUBSCRIBER ID NOT FOUND", E): return "LEAVE wrong member - cascade (AMD 271, Stedi)"
    if "DUPLICATE" in E: return "LEAVE duplicate (excl_dup_complete.py)"
    return "LEAVE other"

rows = relist()
log("== excl_rules %s live=%s : %d open row(s)%s" % (stamp, LIVE, len(rows), (" only " + ",".join(sorted(ONLY))) if ONLY else ""))
acted = set()
for row in rows:
    vid, pid = row["visit"], row["pid"]
    if ONLY and vid not in ONLY: continue
    k = kind(row["errors"])
    rec = {"run": row["run"], "visit": vid, "claimid": row["claimid"], "pid": pid, "carrier": row["carrier"], "rule": k, "errors": [mask(e)[:160] for e in row["errors"]], "steps": []}
    if vid in acted:
        rec["outcome"] = "skipped - one action per visit per run"; REG["rows"].append(rec); continue
    try:
        st = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
    except Exception as e:
        rec["outcome"] = "left"; rec["why"] = "history read failed: %s" % str(e)[:80]; REG["left"].append(rec); REG["rows"].append(rec); log("   LEFT %s: %s" % (vid, rec["why"])); continue
    mv = medicare_view(st)
    rec["charges"] = mv
    # step 0 - Rule A contractual, on every row
    for c in mv:
        if c["missing_contractual"] > 0.009 and c["answered"]:
            amt = round(min(c["missing_contractual"], c["insbal"]), 2)
            if amt <= 0.009: continue
            ok, msg = manual_post.post(c["cid"], "FLO02", 0.0, amt, "WOINS", TAG, None,
                                       "Medicare's own contractual (CO-45/CO-253/CO-144) never written off - Rule A 10/14/2026 - billing run %s" % stamp, dry=not LIVE)
            rec["steps"].append(["WOINS", c["cid"], amt, ok, str(msg)[:80]])
            log("   %s chart %s visit %s charge %s: WOINS $%.2f Medicare contractual never written off -> %s" % ("PLAN" if not LIVE else "POST", pid, vid, c["cid"], amt, ok))
            if ok: c["insbal"] = round(c["insbal"] - amt, 2); c["missing_contractual"] = round(c["missing_contractual"] - amt, 2)
            time.sleep(0.35 if LIVE else 0)
    if k == "CROSSOVER?":
        bad = [c for c in mv if c["insbal"] > 0.005 and (not c["answered"] or c["other_pr"] > 0.005 or c["bcbs_paid"] > 0.005 or abs(c["insbal"] - c["costshare"]) > 0.02)]
        if row["carrier"] != "BCBS" or bad or not any(c["insbal"] > 0.005 for c in mv):
            why = "not BCBS" if row["carrier"] != "BCBS" else ("nothing open" if not any(c["insbal"] > 0.005 for c in mv) else
                  "; ".join("charge %s: %s" % (c["cid"], "Medicare never answered" if not c["answered"] else ("Medicare denial PR %.2f" % c["other_pr"] if c["other_pr"] > 0.005 else
                  ("BCBS paid %.2f" % c["bcbs_paid"] if c["bcbs_paid"] > 0.005 else "open %.2f is not the cost-share %.2f" % (c["insbal"], c["costshare"])))) for c in bad))
            rec["rule"] = "LEAVE PREF0283 that is not a crossover-wait"; rec["outcome"] = "left"; rec["why"] = why
            REG["left"].append(rec); REG["rows"].append(rec); log("   LEFT %s chart %s visit %s: %s" % (row["run"], pid, vid, why)); continue
        rec["rule"] = "CROSSOVER"
        ok, msg = complete(row); rec["steps"].append(["complete", ok, msg]); rec["outcome"] = ("completed" if LIVE else "dry") if ok else "complete failed"
        log("   %s CROSSOVER run %s visit %s chart %s: open = Medicare cost-share $%.2f -> complete, no re-send %s" % ("PLAN" if not LIVE else "DONE", row["run"], vid, pid,
            sum(c["insbal"] for c in mv), "" if ok else msg))
    elif k in ("STROKE", "ADMIT"):
        if any(c["any_payment"] for c in mv):
            rec["outcome"] = "left"; rec["why"] = "the visit carries a payment - a re-send rule never touches it"; REG["left"].append(rec); REG["rows"].append(rec); log("   LEFT %s: %s" % (vid, rec["why"])); continue
        if WATCH and str(vid) in WATCH:
            rec["outcome"] = "left"; rec["why"] = "on the timely-filing watch - never re-sent"; REG["left"].append(rec); REG["rows"].append(rec); log("   LEFT %s: %s" % (vid, rec["why"])); continue
        first = mv[0]["cid"]
        if k == "STROKE":
            import i63_apply
            if not LIVE:
                root = ET.fromstring(resave.detail(first)); vis = root.find(".//visit")
                hit = [c for c in vis.findall(".//charge") if i63_apply.I639 in (c.get("diagcodes") or "") and c.get("void") != "1"]
                pos = sorted({c.get("pos") for c in hit})
                rec["plan"] = "swap I63.9 -> I69.30 on %d charge(s), POS %s, rebill seq %s" % (len(hit), pos, (vis.get("insorder") or "1").split(",")[0])
                rec["outcome"] = "dry" if hit and "21" not in pos else "left"
                if rec["outcome"] == "left": rec["why"] = "no I63.9 on a non-hospital charge"; REG["left"].append(rec)
                log("   %s STROKE run %s visit %s chart %s: %s" % ("PLAN" if rec["outcome"] == "dry" else "LEFT", row["run"], vid, pid, rec.get("why") or rec["plan"]))
            else:
                res = i63_apply.swap_and_rebill({"firstcid": first, "payer": row["carrier"], "dos": mv[0]["dos"]})
                rec["steps"].append(["i63 swap + rebill", res])
                if str(res).startswith("OK rebill_http=204"):
                    ok, msg = complete(row); rec["steps"].append(["complete", ok, msg]); rec["outcome"] = "swapped+rebilled+completed" if ok else "swapped+rebilled, complete failed"
                else:
                    rec["outcome"] = "left"; rec["why"] = "i63: %s" % res; REG["left"].append(rec)
                log("   STROKE run %s visit %s chart %s: %s -> %s" % (row["run"], vid, pid, res, rec["outcome"]))
        else:
            adate, basis = admission_date(pid, vid, st)
            if not adate:
                rec["outcome"] = "left"; rec["why"] = basis; REG["left"].append(rec); REG["rows"].append(rec); log("   LEFT ADMIT %s: %s" % (vid, basis)); continue
            vis, pat, allc = resave.visit_charges(first)
            seq = (vis.get("insorder") or "1").split(",")[0]
            rec["plan"] = "hospitalization-from %s (%s), freq-1 rebill seq %s" % (adate, basis, seq)
            if not LIVE:
                rec["outcome"] = "dry"; log("   PLAN ADMIT run %s visit %s chart %s: %s" % (row["run"], vid, pid, rec["plan"]))
            else:
                e = vis.find("extins"); base = dict(e.attrib) if e is not None else {}; base.pop("id", None)
                base["hospitalizationfrom"] = adate
                for kk, val in {"patsignature": "1", "emergency": "0", "epsdt": "0", "payprov": "1", "employment": "0", "autoaccident": "0", "otheraccident": "0", "pregnant": "0", "outsidelab": "0"}.items(): base.setdefault(kk, val)
                base = resave.clean_extins(base); fault = None
                for pc in sorted({c.get("proccode") for c in allc if c.get("void") != "1"}):
                    base["txtChargeCode"] = pc
                    r = amd.post(amd.msg("updextrainsinfo", "chargeentry", {"visitid": str(vid), "nocookie": "1"}, "<extins %s/>" % " ".join('%s="%s"' % (kk, val) for kk, val in base.items())))
                    if "Fault" in r: fault = r[:160]; break
                time.sleep(0.6)
                ex2 = ET.fromstring(resave.detail(first)).find(".//visit/extins")
                got = ex2.get("hospitalizationfrom") if ex2 is not None else None
                rec["steps"].append(["set hospitalization-from", adate, got, fault])
                if fault or got != adate:
                    rec["outcome"] = "left"; rec["why"] = "admission date did not read back (%s)" % (fault or got); REG["left"].append(rec)
                else:
                    res = freq1_visit.run(vid, first, seq); rec["steps"].append(["freq1 + rebill", res])
                    if "-> 204" in str(res) and "SKIPPED" not in str(res):
                        ok, msg = complete(row); rec["steps"].append(["complete", ok, msg]); rec["outcome"] = "dated+rebilled+completed" if ok else "dated+rebilled, complete failed"
                    else:
                        rec["outcome"] = "left"; rec["why"] = "rebill: %s" % res; REG["left"].append(rec)
                log("   ADMIT run %s visit %s chart %s: %s -> %s" % (row["run"], vid, pid, rec["plan"], rec["outcome"]))
    else:
        rec["outcome"] = "left"; rec["why"] = k.replace("LEAVE ", ""); REG["left"].append(rec)
        log("   LEFT run %s visit %s chart %s %s: %s | %s" % (row["run"], vid, pid, row["carrier"], rec["why"], mask(" || ".join(row["errors"]))[:140]))
    acted.add(vid); REG["rows"].append(rec)
    time.sleep(0.3 if LIVE else 0.1)
fn = os.path.join(WS, "registers", "excl_rules_%s%s.json" % (stamp, "" if LIVE else "_dry"))
if os.path.exists(fn): fn = fn.replace(".json", "_%s.json" % time.strftime("%S", time.gmtime()))
json.dump(REG, open(fn, "w"), indent=1, default=str)
by = {}
for r in REG["rows"]: by[r.get("outcome")] = by.get(r.get("outcome"), 0) + 1
wo = round(sum(s[2] for r in REG["rows"] for s in r["steps"] if s and s[0] == "WOINS" and s[3]), 2)
log("RESULT excl_rules: rows %d %s, WOINS contractual $%.2f, left %d, live=%s -> %s" % (len(REG["rows"]), by, wo, len(REG["left"]), LIVE, os.path.basename(fn)))
