# PLAIN ENGLISH (Unbilled column - settle the visits the primary already PAID; William's RULE A of 10/14/2026)
# What it fixes: a visit that already carries the primary's payment can never be re-billed, so AdvancedMD lists it in Unbilled
#   every night: 'Date of service is outside insurance coverage effective dates' (the next plan on the chart does not cover the
#   date) or 'A payment from the prior payor is required' (the payment sits under a carrier that is not on the visit's order, so
#   the leftover can never move). Hiding such a row brings it back the next night - 30 visits were hidden 10-11 mornings in a
#   row (11/19-12/4/2026) and 21 coverage-date rows sat for weeks. Settling the leftover the way RULE A says ends it.
# Decides, per charge with an open insurance balance, in this order (the order of payreason_fix_1014.py):
#   1. the paying carrier's own CONTRACTUAL (CO / OA / PI reason amounts on live payments above $0) minus the write-offs
#      already on the charge -> WOINS;
#   2. the cost-share (PR) that is left:
#        a Medicaid-family plan already answered the charge with $0                      -> WOCAID2ND under that plan
#        'coverage dates' row on a dual's chart (a Medicaid-family plan on the chart, or
#           QMB / Medicaid on the stored eligibility answers)                             -> WOCAID2ND under MCAD
#                                                                                            (the 10/14 precedent, chart 20407)
#        'coverage dates' row, no Medicaid: no plan on the chart covers the date          -> WOCLTREQ (nothing stays on the patient)
#        'prior payor' row with cost-share left                                            -> NOT settled here (a secondary may
#                                                                                            be owed a claim) - reported
#   3. every charge of the visit at $0 -> release the row (hideunbillablevisits).
# Never touches: a visit where any open charge has no live reasoned payment above $0 (unpaid - that is roll-back / cascade
#   work), a visit with a patient balance, payments, plan dates, the visit's insurance order. Sends no claim (so no deceased
#   check applies). One JSON line per visit in settle_paid_rows.log; a live restart skips the visits already DONE.
#   python3 settle_paid_rows.py                         # dry: every row's verdict and why
#   python3 settle_paid_rows.py --live
#   python3 settle_paid_rows.py --only=19390716,19395842 [--live]      --skip=<visit ids>     --no-release
import amd, manual_post, payreasons, txh, json, re, sys, time, os, glob, datetime

LIVE = "--live" in sys.argv
NO_RELEASE = "--no-release" in sys.argv
def _ids(flag): return {x for a in sys.argv[1:] if a.startswith(flag + "=") for x in a.split("=", 1)[1].split(",") if x}
ONLY, SKIP = _ids("--only"), _ids("--skip")
WS = os.path.dirname(os.path.abspath(__file__))
amd.login_cached()
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
TAG = "PAYREASON" + datetime.datetime.now(datetime.timezone.utc).strftime("%m%d")
MEDICAID_FAMILY = {"MCAD", "SUN01", "FLO99", "SIM01", "HUM01", "WEL04", "FCC", "UHCMA"}
CODE_OF = {v: k for k, v in manual_post.CAR.items()}          # carN -> code
f = lambda x: round(float(x or 0), 2)
num = lambda s: re.sub(r"\D", "", str(s or ""))
LOGF = os.path.join(WS, "settle_paid_rows.log")
DONEF = os.path.join(WS, "registers", "settle_paid_rows_done.json")
done = set(json.load(open(DONEF))) if os.path.exists(DONEF) else set()
REG = {"run": stamp, "live": LIVE, "visits": [], "left": []}

def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True)
    open(LOGF, "a").write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + line + "\n")

def d8(s):
    try: return datetime.datetime.strptime(s, "%m/%d/%Y")
    except Exception: return None

_PL = {}
def plans(pid):
    if pid not in _PL:
        r = amd.post('<ppmdmsg action="getdemographic" class="demographics" msgtime="%s" patientid="%s" nocookie="1"/>' % (amd._msgtime(), pid))
        out = []
        for t in re.findall(r"<insplan [^>]*>", r):
            a = dict(re.findall(r'(\w+)="([^"]*)"', t))
            if a.get("id"): out.append({"seq": a.get("sequence", ""), "code": CODE_OF.get(a.get("carrier", ""), a.get("carrier", "")), "begin": a.get("begindate", ""), "end": a.get("enddate", "")})
        _PL[pid] = out; time.sleep(0.2)
    return _PL[pid]

def stored_medicaid(pid):
    """QMB / Medicaid named on the eligibility answers already stored for the chart (file content is never printed)."""
    for fn in glob.glob(os.path.join(WS, "patient_db", str(pid), "*")):
        try: s = open(fn, errors="ignore").read(400000)
        except Exception: continue
        if re.search(r"\bQMB\b|Qualified Medicare Beneficiary|\bSLMB\b|Full Medicaid|Medicaid", s, flags=re.I): return os.path.basename(fn)
    return ""

def kind(errors):
    e = errors.lower()
    if "outside insurance coverage" in e: return "DATES"
    if "prior payor" in e: return "PRIOR"
    return ""

rows = payreasons.unbilled_rows(all_rows=True)
log("== settle_paid_rows %s live=%s : %d Unbilled row(s) listed" % (stamp, LIVE, len(rows)))
seen = set()
for row in rows:
    vid, pid = row["visitid"], row["pid"]
    if vid in seen: continue
    seen.add(vid)
    k = kind(row["errors"])
    if not k or (ONLY and vid not in ONLY) or vid in SKIP: continue
    if LIVE and vid in done: log("   visit %s already DONE - skipped" % vid); continue
    rec = {"pid": pid, "vid": vid, "kind": k, "errors": row["errors"][:120], "charges": [], "released": None, "outcome": None}
    try:
        st = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
    except Exception as e:
        rec["outcome"] = "left"; rec["why"] = "history read failed: %s" % str(e)[:80]
        REG["left"].append({"pid": pid, "vid": vid, "why": rec["why"]}); REG["visits"].append(rec); continue
    pl = plans(pid)
    why_left = ""
    if any(c["patbalance"] > 0.005 for c in st): why_left = "patient balance on the visit"
    open_c = [c for c in st if c["insbalance"] > 0.005]
    if not why_left and not open_c: why_left = ""       # all at $0 already -> release only
    for c in open_c:
        if why_left: break
        pays = [p for p in c["pays"] if p["void"] != "1"]; wos = [w for w in c["wos"] if w["void"] != "1"]
        reasoned = [p for p in pays if p["reasons"] and p["amount"] > 0]
        cr = {"cid": c["cid"], "cpt": c["cpt"], "dos": c["dos"], "fee": c["fee"], "insbal": c["insbalance"], "plan": []}
        if not reasoned:
            why_left = "charge %s has no primary payment (unpaid - not this helper's work)" % c["cid"]; break
        co_total = round(sum(a for p in reasoned for code, a in p["reasons"] if str(code).upper().startswith(("CO", "OA", "PI"))), 2)
        pr_total = round(sum(a for p in reasoned for code, a in p["reasons"] if str(code).upper().startswith("PR")), 2)
        existing = round(sum(w["amount"] for w in wos), 2)
        remaining = c["insbalance"]
        payer = reasoned[0]["carrier"]
        base_car = c["carrier"] if c["carrier"] in manual_post.CAR else (payer if payer in manual_post.CAR else "FLO02")
        missing = round(co_total - existing, 2)
        if missing > 0.009:
            amt = min(missing, remaining)
            cr["plan"].append(["WOINS", amt, base_car, "contractual on %s's own reasons never written off (RULE A)" % payer]); remaining = round(remaining - amt, 2)
        if remaining > 0.009:
            if remaining > pr_total + 0.011:
                why_left = "charge %s: $%.2f left is more than the cost-share on the remit ($%.2f)" % (c["cid"], remaining, pr_total); break
            answered = sorted({p["carrier"] for p in pays if p["carrier"] in MEDICAID_FAMILY and p["amount"] <= 0.005 and p["carrier"] != payer})
            dos = d8(c["dos"])
            chart_mcaid = sorted({p["code"] for p in pl if p["code"] in MEDICAID_FAMILY})
            if answered:
                cr["plan"].append(["WOCAID2ND", remaining, answered[0], "cost-share answered $0 by the Medicaid-family plan %s (RULE A)" % answered[0]])
            elif k == "DATES":
                covering = [p["code"] for p in pl if p["code"] != payer and d8(p["begin"]) and dos and d8(p["begin"]) <= dos and (not p["end"] or (d8(p["end"]) and d8(p["end"]) >= dos))]
                # HUM01 / UHCMA / WEL04 are also Medicare Advantage carriers: only a plain Medicaid carrier on the chart proves a dual by itself
                sure = [x for x in chart_mcaid if x in ("MCAD", "SUN01", "FLO99", "SIM01", "FCC")]
                basis = ("Medicaid plan %s on the chart" % "/".join(sure)) if sure else ""
                if not basis:
                    sm = stored_medicaid(pid); basis = ("Medicaid / QMB on the stored eligibility answer") if sm else ""
                if covering:
                    why_left = "charge %s: plan %s covers the date - a secondary claim is owed, not a write-off" % (c["cid"], "/".join(covering)); break
                if basis:
                    cr["plan"].append(["WOCAID2ND", remaining, "MCAD", "dual (%s): Medicare cost-share belongs to Medicaid and no Medicaid plan on the chart covers the date (RULE A; 10/14 precedent)" % basis])
                else:
                    cr["plan"].append(["WOCLTREQ", remaining, base_car, "cost-share, no plan on the chart covers the date of service - nothing stays on the patient (RULE A)"])
            else:
                why_left = "charge %s: prior-payor row with $%.2f cost-share left - the secondary is owed its answer" % (c["cid"], remaining); break
        rec["charges"].append(cr)
    if why_left:
        rec["outcome"] = "left"; rec["why"] = why_left; rec["charges"] = []
        REG["left"].append({"pid": pid, "vid": vid, "kind": k, "why": why_left}); REG["visits"].append(rec)
        log("   LEFT %s visit %s chart %s: %s" % (k, vid, pid, why_left)); continue
    log("   PLAN %s visit %s chart %s: %s" % (k, vid, pid, "; ".join("charge %s %s %s: %s" % (cr["cid"], cr["cpt"], cr["dos"], " + ".join("%s $%.2f (%s)" % (x[0], x[1], x[2]) for x in cr["plan"])) for cr in rec["charges"]) or "already $0 - release only"))
    all_ok = True
    for cr in rec["charges"]:
        for code, amt, car, note in cr["plan"]:
            ok, msg = manual_post.post(cr["cid"], car, 0.0, round(amt, 2), code, TAG, None, "%s - billing run %s" % (note, stamp), dry=not LIVE)
            cr.setdefault("posted", []).append([code, round(amt, 2), car, ok, str(msg)[:90]])
            if not ok: all_ok = False; log("      write-off FAILED charge %s %s $%.2f: %s" % (cr["cid"], code, amt, str(msg)[:120]))
            time.sleep(0.35 if LIVE else 0)
    if not LIVE:
        rec["outcome"] = "dry"; REG["visits"].append(rec); continue
    if not all_ok:
        rec["outcome"] = "write-off failed"; REG["left"].append({"pid": pid, "vid": vid, "why": "a write-off failed"}); REG["visits"].append(rec); continue
    after = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid)); left = round(sum(c["insbalance"] + c["patbalance"] for c in after), 2)
    if left > 0.005:
        rec["outcome"] = "balance left"; rec["left_balance"] = left; REG["left"].append({"pid": pid, "vid": vid, "why": "balance %.2f after posting" % left})
    else:
        if NO_RELEASE: rec["outcome"] = "settled"
        else:
            rok, msg = payreasons.release_visit(vid); rec["released"] = rok; rec["outcome"] = "settled+released" if rok else "settled, release failed"
        done.add(vid); json.dump(sorted(done), open(DONEF, "w"))
    REG["visits"].append(rec); log("      -> %s" % rec["outcome"]); time.sleep(0.3)
fn = os.path.join(WS, "registers", "settle_paid_rows_%s%s.json" % (stamp, "" if LIVE else "_dry"))
if os.path.exists(fn): fn = fn.replace(".json", "_%s.json" % time.strftime("%S", time.gmtime()))
json.dump(REG, open(fn, "w"), indent=1, default=str)
tot = {}
for r in REG["visits"]:
    for c in r["charges"]:
        for x in c["plan"]: tot[x[0]] = round(tot.get(x[0], 0) + x[1], 2)
log("RESULT settle_paid_rows: visits %d (%s), write-offs by code %s, left %d, live=%s -> %s" % (len(REG["visits"]),
    ", ".join("%s %d" % (o, sum(1 for r in REG["visits"] if r["outcome"] == o)) for o in sorted({r["outcome"] for r in REG["visits"]})), tot, len(REG["left"]), LIVE, os.path.basename(fn)))
