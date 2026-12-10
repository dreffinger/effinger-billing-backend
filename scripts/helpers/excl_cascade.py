# PLAIN ENGLISH (Exclusions column - the insurance cascade for "member not found" rejections; the stage after excl_rules.py)
# What it fixes: a claim the payer rejected because it cannot find the member (ENTITY NOT FOUND, INVALID MBR, MBR NOT VALID AT DOS,
#   PATIENT ELIGIBILITY NOT FOUND, SUBSCRIBER AND SUBSCRIBER ID NOT FOUND) = the chart names the wrong plan or the wrong member number.
#   William 10/14/2026 (rule 8): "do the insurance discovery ... fix and resubmit". Until 12/5/2026 every such row was worked by hand.
# Evidence it reads, free first: AMD's own 271 on the rejected plan (elig_amd.run_plan, cached per day), then Florida Medicaid's 271 for
#   the date of service (Stedi 77027, the 10/5/2026 shape: name, birth date, gender, SSN; the raw answer is saved under patient_db/,
#   never printed; the Medicaid number is used in memory only and never logged).
# Decides (one action per visit per run; each rule is William's):
#   R1 FIX-ID   Florida Medicaid names the SAME managed-care plan on the date of service and the chart's member number for that plan is
#               not the Medicaid number (Florida's managed-care plans use the Medicaid number): write the Medicaid number on the plan;
#               AMD's 271 must then FIND the member (ACTIVE or INACTIVE - it answers for today only, Florida Medicaid already named the
#               plan for the date of service; REJECTED stops); send the visit again as an original claim to that plan; complete the row.
#               A run that wrote the number but stopped before the re-send is finished by the next run (registers + rebill_log).
#   R2 SWITCH   Florida Medicaid names a DIFFERENT plan (or straight Medicaid with no managed-care plan = MCAD) and the rejected plan is
#               a Medicaid plan: add the named plan with the Medicaid number when the chart lacks it (no group number, ever), end-date the
#               rejected plan the day before the new plan's first month (found by asking Florida Medicaid month by month, up to 3 back),
#               give the new plan the rejected plan's place in the chart order, re-route the visit (ONE frequency-1 claim), complete.
#               Precedent dual_fcc_1012_1710.py (10/12/2026); the 10/5 dual rule (FCC's later $0 answer is the ERA dual helpers' WOCAID2ND).
#   R3 NONE     the rejected plan is a secondary, the open balance is only Medicare cost-share (PR1-PR3), AMD's 271 on the rejected plan is
#               not ACTIVE and Florida Medicaid answers with no Medicaid on the date of service: write the cost-share off WOCLTREQ under
#               Medicare and complete the row (William 10/13/2026; precedent excl_1129_0041.py).
#   R4 LTC-PLAN the rejected plan is the PRIMARY and Florida Medicaid names it as the patient's Long-Term Care plan (custodial - never a
#               physician payer) and names a Dual Special Needs plan the chart holds as a plan in force: re-route the visit to that plan
#               (straight Medicaid second when the chart holds it), give the chart the same order, complete the row.
#   Anything else is LEFT with the evidence, for the board.
# Before any rule on a secondary row: a patient balance on the visit goes back to insurance first (move_to_ins.move, no re-send) - the
#   cost-share belongs to the secondary (William 10/5/2026), and an insurance write-off can leave it on the patient (12/5/2026 lesson).
# "Answered" means adjudicated: money moved or the payer's CO45 / PR1-3 / OA23 codes - a denial or a $0 line with no reason is no answer.
# Guards: nothing on a visit on the timely-filing watch, on a visit the rejected plan already answered, or on a visit re-sent this run
#   (amd.rebill_charge keeps one re-send per visit per run and the deceased check on every re-send).
# Writes: registers/excl_cascade_<stamp>[_dry].json and excl_cascade.log (ids, dates, dollars, plan codes - no names, no member numbers).
#   python3 excl_cascade.py [--only=<visit>,...]          # dry: prints the decision and the evidence for each row
#   python3 excl_cascade.py --live [--only=<visit>,...]
import amd, txh, payreasons, manual_post, ins_update, add_ins, freq1_visit, elig_amd, resave, stedi, excl_lib, move_to_ins
import requests, json, re, sys, os, time, datetime, glob
import xml.etree.ElementTree as ET

LIVE = "--live" in sys.argv
ONLY = {x for a in sys.argv[1:] if a.startswith("--only=") for x in a.split("=", 1)[1].split(",") if x}
WS = os.path.dirname(os.path.abspath(__file__))
amd.login_cached()
NOW = datetime.datetime.now(datetime.timezone.utc)
stamp = NOW.strftime("%Y-%m-%dT%H%MZ")
TAG = "EXCLCASC" + NOW.strftime("%m%d")
num = lambda s: re.sub(r"\D", "", str(s or ""))
hide = lambda s: re.sub(r"\d{5,}", "#", re.sub(r"\s+", " ", str(s or "")))[:160]
CAR = json.load(open(os.path.join(WS, "carriers.json")))            # code -> carNNNN
CODE_OF = {v: k for k, v in CAR.items()}
MEDICAID_FAMILY = {"SUN01", "FLO99", "HUM01", "SIM01", "MOL10", "MCAD"}
# Florida Medicaid's 271 names the managed-care plan by company; the AdvancedMD carrier each one bills as
PLAN_CARRIER = [("SUNSHINE STATE HEALTH", "SUN01"), ("FLORIDA COMMUNITY CARE", "FLO99"), ("HUMANA MEDICAL PLAN", "HUM01"),
                ("SIMPLY HEALTHCARE", "SIM01"), ("MOLINA", "MOL10")]
DSNP_CARRIERS = [("CARE IMPROVEMENT PLUS", ("UNI20", "UHCMA")), ("UNITEDHEALTHCARE", ("UNI20", "UHCMA"))]
COSTSHARE = {"PR1", "PR2", "PR3"}
REG = {"run": stamp, "live": LIVE, "rows": []}
try:
    WATCH = json.dumps(json.load(open(os.path.join(WS, "registers", "tf_writeoff_watch.json"))).get("items") or [])
except Exception:
    WATCH = ""


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    open(os.path.join(WS, "excl_cascade.log"), "a").write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + line + "\n")


def pmdy(s):
    m = re.match(r"\s*(\d\d)/(\d\d)/(\d{4})", s or "")
    return datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else None


def fmdy(d): return d.strftime("%m/%d/%Y")


def demo(pid):
    return amd.post('<ppmdmsg action="getdemographic" class="demographics" msgtime="%s" patientid="pat%s" nocookie="1"/>' % (amd._msgtime(), pid))


def plans(pid):
    """({insplan number: {seq, code, begin, end, sub}}, patient order). `sub` (the member number) stays in memory, never logged."""
    r = demo(pid); out = {}
    for t in re.findall(r"<insplan [^>]*>", r):
        a = dict(re.findall(r'(\w+)="([^"]*)"', t))
        if a.get("id"):
            out[num(a["id"])] = {"seq": a.get("sequence", ""), "code": CODE_OF.get(a.get("carrier", ""), a.get("carrier", "")),
                                 "begin": pmdy(a.get("begindate")), "end": pmdy(a.get("enddate")),
                                 "sub": re.sub(r"\s", "", a.get("subscribernum") or "")}
    m = re.search(r'<patient [^>]*?insorder="([^"]*)"', r)
    return out, (m.group(1) if m else "")


def covers(p, day): return (p["begin"] is None or p["begin"] <= day) and (p["end"] is None or p["end"] >= day)


def plan_code(entity):
    e = (entity or "").upper()
    return next((code for key, code in PLAN_CARRIER if key in e), None)


def amd271(pid, insid, force=False):
    try:
        return (elig_amd.run_plan(pid, insid, force).get("status") or "UNKNOWN").strip()
    except Exception as e:
        return "ERROR %s" % str(e)[:60]


def fl_medicaid(pid, day):
    """Florida Medicaid's 271 for one date (Stedi 77027, 10/5/2026 shape), cached per chart and date under patient_db/."""
    d8 = day.strftime("%Y%m%d")
    fn = os.path.join(WS, "patient_db", "pat%s" % pid, "stedi_elig_77027_%s.json" % d8)
    if os.path.exists(fn):
        j = json.load(open(fn))
    else:
        r = demo(pid)
        pat = dict(re.findall(r'(\w+)="([^"]*)"', re.search(r"<patient [^>]*>", r).group(0)))
        last, first = (pat.get("name", "").split(",") + [""])[:2]
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", pat.get("dob") or "")
        sub = {"firstName": first.strip().split(" ")[0], "lastName": last.strip(),
               "dateOfBirth": "%s%s%s" % (m.group(3), m.group(1), m.group(2)) if m else None}
        sex = (pat.get("sex") or "").strip()[:1].upper(); ssn = (pat.get("ssn") or "").replace("-", "")
        if sex: sub["gender"] = sex
        if ssn: sub["ssn"] = ssn
        body = {"tradingPartnerServiceId": "77027", "provider": stedi.PROV, "subscriber": sub,
                "encounter": {"dateOfService": d8, "serviceTypeCodes": ["30"]}}
        rr = requests.post(stedi.API + "/change/medicalnetwork/eligibility/v3", headers=stedi.H, json=body, timeout=130)
        j = rr.json() if rr.content else {"errors": [{"code": "HTTP%s" % rr.status_code}]}
        os.makedirs(os.path.dirname(fn), exist_ok=True); json.dump(j, open(fn, "w"))
        time.sleep(0.5)
    b = j.get("benefitsInformation") or []
    txt = lambda x: (x.get("planCoverage") or "").upper()
    ent = lambda x: " ".join(e.get("entityName") or "" for e in x.get("benefitsRelatedEntities") or []).strip()
    act = [x for x in b if x.get("code") == "1"]
    return {"errors": [str(e.get("code")) for e in j.get("errors") or []],
            "full": any("FULL MEDICAID" in txt(x) for x in act),
            "qmb": any(txt(x).startswith("QMB") for x in act),
            "any_medicaid": any(x.get("insuranceTypeCode") in ("MC", "QM") for x in act),
            "mma": next((ent(x) for x in b if "SMMC MMA" in txt(x) and ent(x)), ""),
            "ltc": next((ent(x) for x in b if "LONG-TERM CARE" in txt(x) and ent(x)), ""),
            "dsnp": next((ent(x) for x in b if "DUAL-SPECIAL NEEDS" in txt(x) and ent(x)), ""),
            "_mid": str((j.get("subscriber") or {}).get("memberId") or "")}


def adjudicated(p):
    """A payment line that is a real answer on the claim: money moved, or the payer's contractual / cost-share codes."""
    codes = {(r.get("code") or "").upper() for r in p.iter("payreason")}
    return abs(float(p.get("amount") or 0)) > 0.005 or bool(codes & {"CO45", "PR1", "PR2", "PR3", "OA23"})


def medicaid_target(fm):
    """The carrier Florida Medicaid says pays the cost-share on that date: the managed-care plan, else straight Medicaid, else None."""
    if fm["mma"]: return plan_code(fm["mma"]) or "?" + fm["mma"]
    return "MCAD" if (fm["full"] or fm["qmb"]) else None


def left(rec, why):
    rec["outcome"] = "left"; rec["why"] = why


def finish(rec, row, sent):
    """After a re-send that answered 204 (or a write-off that cleared the balance): complete the row."""
    if not sent:
        return
    ok, msg = excl_lib.complete(row, LIVE)
    rec["completed"] = ok; rec["steps"].append("hideexclusions -> %s %s" % (ok, hide(msg)[:80]))
    rec["outcome"] = "done" if ok else "sent-not-completed"


def r1_written_at(vid):
    """The stamp of the latest live run of this helper that wrote the Medicaid number for this visit (or None)."""
    best = None
    for fn in glob.glob(os.path.join(WS, "registers", "excl_cascade_*.json")):
        if fn.endswith("_dry.json"): continue
        try: d = json.load(open(fn))
        except Exception: continue
        for r in d.get("rows") or []:
            if str(r.get("visit")) == str(vid) and r.get("rule") == "R1" and any(str(s).startswith("member number written: ok=True") for s in r.get("steps") or []):
                best = max(best or "", d.get("run") or "")
    return best


def resent_since(vid, stamp):
    t = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H%MZ").replace(tzinfo=datetime.timezone.utc)
    try:
        for line in open(os.path.join(WS, "registers", "rebill_log.jsonl")):
            try: e = json.loads(line)
            except Exception: continue
            if str(e.get("visit")) == str(vid) and datetime.datetime.strptime(e.get("at", "")[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc) >= t:
                return True
    except FileNotFoundError:
        pass
    return False


def resend_found(rec, row, pid, rid, rp, vid, first):
    """AMD's 271 answers for TODAY only: for a past date of service Florida Medicaid's 271 for that date already names the plan, so
    'found' (ACTIVE or INACTIVE today) is enough; REJECTED (not found) stops the re-send."""
    s = amd271(pid, rid, force=True); rec["amd271_after"] = s
    if not (s.startswith("ACTIVE") or s.startswith("INACTIVE")): return left(rec, "AMD's 271 answers %s with the Medicaid number - not re-sent" % s)
    out = freq1_visit.run(vid, first, int(rp["seq"])); rec["steps"].append(out)
    if "-> 204" not in out: return left(rec, "the re-send did not answer 204: %s" % out[:100])
    finish(rec, row, True)


def fix_id(rec, row, pid, rid, rp, mid, vid, first):
    rec["rule"] = "R1"
    rec["plan"] = "%s seq %s: member number -> the Medicaid number from Florida Medicaid's 271; AMD's 271 must find the member; original claim to seq %s" % (rp["code"], rp["seq"], rp["seq"])
    if not LIVE:
        rec["outcome"] = "dry"; return
    ok, msg = ins_update.update(pid, rid, subscribernum=mid)
    rec["steps"].append("member number written: ok=%s %s" % (ok, hide(msg)[:100]))
    if not ok: return left(rec, "the member number did not save")
    pl2, _ = plans(pid)
    if (pl2.get(rid) or {}).get("sub") != mid: return left(rec, "the member number did not read back")
    resend_found(rec, row, pid, rid, rp, vid, first)


def switch(rec, row, pid, pl, porder, rid, rp, tgt, mid, dos, vid, first, primary_seq):
    rec["rule"] = "R2"
    have = [i for i, p in pl.items() if p["code"] == tgt and covers(p, dos)]
    begin = dos.replace(day=1)
    for _ in range(12):                                   # the month the new plan started: ask Florida Medicaid month by month (12 back)
        prev = (begin - datetime.timedelta(days=1)).replace(day=1)
        if medicaid_target(fl_medicaid(pid, prev)) != tgt: break
        begin = prev
    end = begin - datetime.timedelta(days=1)
    later = []                                            # the rejected plan ADJUDICATED a date of service on or after that month?
    for c in txh.fetch(pid).iter("charge"):              # (a denial, or a $0 line with no reason - internal bookkeeping - is no answer)
        d = pmdy(c.get("dos"))
        if c.get("void") != "1" and d and d >= begin and any(p.get("void") != "1" and p.get("carrier") == rp["code"] and adjudicated(p) for p in c.iter("payment")):
            later.append(c.get("dos"))
    if later: return left(rec, "%s answered dates of service on/after %s (%s) - the switch month is unclear" % (rp["code"], fmdy(begin), ",".join(sorted(set(later))[:4])))
    new_seq = pl[have[0]]["seq"] if have else "(new)"
    rec["plan"] = "%s %s from %s (Medicaid number, no group); end %s seq %s on %s; chart order: %s takes seq %s's place; visit order %s,%s + ONE original claim to %s" % (
        "use" if have else "add", tgt, fmdy(begin), rp["code"], rp["seq"], fmdy(end), tgt, rp["seq"], primary_seq, new_seq, tgt)
    if not LIVE:
        rec["outcome"] = "dry"; return
    if have:
        insid, seq = have[0], pl[have[0]]["seq"]
    else:
        insid, seq = add_ins.add(pid, CAR[tgt], mid, fmdy(begin), "2", "MD")
        if not insid: return left(rec, "adding %s failed: %s" % (tgt, hide(seq)))
        insid = num(insid)
    rec["steps"].append("plan %s seq %s ready" % (tgt, seq))
    ok, msg = ins_update.update(pid, rid, enddate=fmdy(end))
    rec["steps"].append("end-date %s %s: ok=%s %s" % (rp["code"], fmdy(end), ok, hide(msg)[:100]))
    po = [s for s in porder.replace(" ", "").split(",") if s]
    new_po = [seq if s == rp["seq"] else s for s in po] if rp["seq"] in po else (po + [seq] if po else [primary_seq, seq])
    new_po = [s for i, s in enumerate(new_po) if s and s not in new_po[:i]]
    ok2, msg2 = ins_update.update(pid, insid, sequence=",".join(new_po))
    rec["steps"].append("chart order %s: ok=%s %s" % (",".join(new_po), ok2, hide(msg2)[:100]))
    if tgt != "FLO99":                                    # FCC answers AAA 41 in AMD's 271 but pays claims (skill note 9/23/2026)
        s = amd271(pid, insid, force=True); rec["amd271_new_plan"] = s
        if not s.startswith("ACTIVE"): return left(rec, "%s added but AMD's 271 answers %s - not re-sent" % (tgt, s))
    out = freq1_visit.reroute(vid, first, "%s,%s" % (primary_seq, seq), int(seq)); rec["steps"].append(out)
    if "-> 204" not in out: return left(rec, "the re-route did not answer 204: %s" % out[:120])
    finish(rec, row, True)


def writeoff(rec, row, st, pid, vid, primary_code):
    rec["rule"] = "R3"
    lines = [(c["cid"], round(c["insbalance"], 2)) for c in st if c["insbalance"] > 0.005]
    rec["plan"] = "WOCLTREQ under %s: %s" % (primary_code, "; ".join("charge %s $%.2f" % l for l in lines))
    if not LIVE:
        rec["outcome"] = "dry"; return
    note = ("Medicare cost-share, no insurance to bill: %s rejected the claim (member not found), AMD 271 %s, Florida Medicaid none on the "
            "date of service - William 10/13/2026 rule; run %s" % (row["carrier"], rec.get("amd271_rejected_plan", "?"), stamp))
    for cid, amt in lines:
        ok, msg = manual_post.post(cid, primary_code, 0.0, amt, "WOCLTREQ", checknumber=TAG, depositdate=None, note=note)
        rec["steps"].append("WOCLTREQ charge %s $%.2f -> %s %s" % (cid, amt, ok, hide(msg)[:60]))
        time.sleep(0.8)
    after = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
    left_bal = round(sum(c["insbalance"] for c in after), 2); rec["ins_after"] = left_bal
    if left_bal > 0.005: return left(rec, "insurance balance still %.2f after the write-off" % left_bal)
    finish(rec, row, True)


def work(row, rec):
    pid, vid, rc = row["pid"], row["visit"], row["carrier"]
    if WATCH and '"%s"' % vid in WATCH: return left(rec, "on the timely-filing watch")
    st = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
    if not st: return left(rec, "no live charges")
    first = st[0]["cid"]
    vis = ET.fromstring(resave.detail(first)).find(".//visit")
    vorder = vis.get("insorder", "") if vis is not None else ""
    pl, porder = plans(pid)
    dos = pmdy(st[0]["dos"]); rec.update({"dos": st[0]["dos"], "visit_order": vorder, "chart_order": porder})
    cands = [i for i, p in pl.items() if p["code"] == rc]
    rid = next((i for i in cands if covers(pl[i], dos)), cands[0] if cands else None)
    if not rid: return left(rec, "the rejected carrier %s is not on the chart" % rc)
    rp = pl[rid]
    seqs = [s for s in vorder.replace(" ", "").split(",") if s]
    pays = [p for c in st for p in c["pays"] if p["void"] != "1"]
    if any(p["carrier"] == rc for p in pays): return left(rec, "%s already answered this visit" % rc)
    primary = [p for p in pays if p["carrier"] != rc and p["reasons"]]
    secondary = bool(seqs) and seqs[0] != rp["seq"] and bool(primary)
    pat = round(sum(c["patbalance"] for c in st), 2)
    if secondary and pat > 0.005:                         # the cost-share belongs to the secondary (William 10/5/2026) - back first
        if not LIVE:
            rec["steps"].append("would move the patient balance $%.2f back to insurance first (no re-send)" % pat)
            for c in st: c["insbalance"] += c["patbalance"]
        else:
            out = move_to_ins.move(first); rec["steps"].append("patient balance $%.2f back to insurance: %s" % (pat, hide(out)[:80]))
            time.sleep(0.8)
            st = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
            if round(sum(c["patbalance"] for c in st), 2) > 0.005: return left(rec, "the patient balance did not move back")
    rec.update({"role": "secondary" if secondary else "primary", "ins_open": round(sum(c["insbalance"] for c in st), 2),
                "rejected_plan_seq": rp["seq"], "amd271_rejected_plan": amd271(pid, rid)})
    fm = fl_medicaid(pid, dos); mid = fm.pop("_mid")
    rec["fl_medicaid"] = fm
    if fm["errors"] and not fm["any_medicaid"]: return left(rec, "Florida Medicaid's 271 answered error %s" % ",".join(fm["errors"]))
    if not secondary:                                     # R4 - the Long-Term Care plan was billed as the physician payer
        if fm["ltc"] and plan_code(fm["ltc"]) == rc and fm["dsnp"]:
            fam = next((codes for key, codes in DSNP_CARRIERS if key in fm["dsnp"].upper()), ())
            tgt = [i for i, p in pl.items() if p["code"] in fam and covers(p, dos)]
            if not tgt: return left(rec, "the Dual Special Needs plan (%s) is not on the chart" % fm["dsnp"])
            s = amd271(pid, tgt[0])
            if not s.startswith("ACTIVE"): return left(rec, "the Dual Special Needs plan answers %s in AMD's 271" % s)
            mc = [i for i, p in pl.items() if p["code"] == "MCAD" and covers(p, dos)]
            order = pl[tgt[0]]["seq"] + ("," + pl[mc[0]]["seq"] if mc else "")
            rec["rule"] = "R4"
            rec["plan"] = "visit order %s + ONE original claim to %s seq %s; chart order %s (%s is the Long-Term Care plan)" % (order, pl[tgt[0]]["code"], pl[tgt[0]]["seq"], order, rc)
            if not LIVE:
                rec["outcome"] = "dry"; return
            out = freq1_visit.reroute(vid, first, order, int(pl[tgt[0]]["seq"])); rec["steps"].append(out)
            ok, msg = ins_update.update(pid, tgt[0], sequence=order)
            rec["steps"].append("chart order %s: ok=%s %s" % (order, ok, hide(msg)[:100]))
            if "-> 204" not in out: return left(rec, "the re-route did not answer 204: %s" % out[:120])
            return finish(rec, row, True)
        return left(rec, "primary rejection - no rule fits (Florida Medicaid: LTC plan %s, D-SNP %s)" % (fm["ltc"] or "none", fm["dsnp"] or "none"))
    primary_seq = seqs[0]
    tgt = medicaid_target(fm)
    if tgt and tgt.startswith("?"): return left(rec, "Florida Medicaid names %s - no carrier mapping yet" % tgt[1:])
    if tgt:
        if not mid: return left(rec, "Florida Medicaid's 271 carries no Medicaid number")
        if tgt == rc:
            if rp["sub"] == mid:
                w = r1_written_at(vid)
                if w and not resent_since(vid, w):            # an earlier run wrote the number and stopped before the re-send
                    rec["rule"] = "R1"; rec["plan"] = "the Medicaid number was written by run %s and never re-sent with it: original claim to %s seq %s" % (w, rp["code"], rp["seq"])
                    if not LIVE:
                        rec["outcome"] = "dry"; return
                    return resend_found(rec, row, pid, rid, rp, vid, first)
                return left(rec, "same plan and the chart already carries the Medicaid number - a payer question")
            return fix_id(rec, row, pid, rid, rp, mid, vid, first)
        if rc in MEDICAID_FAMILY:
            return switch(rec, row, pid, pl, porder, rid, rp, tgt, mid, dos, vid, first, primary_seq)
        return left(rec, "Medicaid (%s) on the date of service but the rejected secondary %s is not a Medicaid plan" % (tgt, rc))
    # R3 - no Medicaid on the date of service: the open balance must be Medicare cost-share only
    if fm["errors"]: return left(rec, "Florida Medicaid's 271 answered error %s" % ",".join(fm["errors"]))
    if rec["amd271_rejected_plan"].startswith("ACTIVE"): return left(rec, "AMD's 271 says %s is ACTIVE" % rc)
    pcode = primary[0]["carrier"]
    for c in st:
        if c["insbalance"] <= 0.005: continue
        prs = [(a, b) for p in c["pays"] if p["void"] != "1" and p["carrier"] == pcode for a, b in p["reasons"] if a.upper().startswith("PR")]
        if any(a.upper() not in COSTSHARE for a, b in prs): return left(rec, "charge %s carries a Medicare denial code (%s), not cost-share" % (c["cid"], ",".join(a for a, b in prs)))
        if abs(sum(b for a, b in prs) - c["insbalance"]) > 0.02: return left(rec, "charge %s open %.2f is not the Medicare cost-share %.2f" % (c["cid"], c["insbalance"], sum(b for a, b in prs)))
    return writeoff(rec, row, st, pid, vid, pcode)


rows = [r for r in excl_lib.relist() if any(excl_lib.WRONG_MEMBER.search(e) for e in r["errors"]) and not any(excl_lib.SKIP_KINDS.search(e) for e in r["errors"])]
if ONLY: rows = [r for r in rows if r["visit"] in ONLY]
log("== excl_cascade %s live=%s : %d member-not-found row(s)" % (stamp, LIVE, len(rows)))
done = set()
for row in rows:
    rec = {"run": row["run"], "visit": row["visit"], "claimid": row["claimid"], "pid": row["pid"], "carrier": row["carrier"], "steps": []}
    REG["rows"].append(rec)
    if row["visit"] in done:
        left(rec, "one action per visit per run")
    else:
        done.add(row["visit"])
        try:
            work(row, rec)
        except Exception as e:
            rec["outcome"] = "error"; rec["why"] = hide(e)
    fm = rec.get("fl_medicaid") or {}
    log("  %s chart %s visit %s %s %s dos %s open %s | AMD271 %s | FL Medicaid: full=%s qmb=%s mma=%s ltc=%s dsnp=%s err=%s" % (
        rec.get("outcome", "?").upper(), row["pid"], row["visit"], row["carrier"], rec.get("role", ""), rec.get("dos", ""), rec.get("ins_open", ""),
        rec.get("amd271_rejected_plan", ""), fm.get("full"), fm.get("qmb"), fm.get("mma") or "-", fm.get("ltc") or "-", fm.get("dsnp") or "-", ",".join(fm.get("errors") or []) or "-"))
    log("     %s %s%s" % (rec.get("rule", ""), rec.get("plan", ""), (" | WHY " + rec["why"]) if rec.get("why") else ""))
    for s in rec["steps"]: log("       . " + str(s)[:200])
fn = os.path.join(WS, "registers", "excl_cascade_%s%s.json" % (stamp, "" if LIVE else "_dry"))
json.dump(REG, open(fn, "w"), indent=1, default=str)
log("RESULT excl_cascade: rows %d, done %d, dry %d, left %d, live=%s -> %s" % (len(REG["rows"]), sum(1 for r in REG["rows"] if r.get("outcome") == "done"),
    sum(1 for r in REG["rows"] if r.get("outcome") == "dry"), sum(1 for r in REG["rows"] if r.get("outcome") in ("left", "error", "sent-not-completed")), LIVE, os.path.basename(fn)))
