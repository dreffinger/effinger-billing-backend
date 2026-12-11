#!/usr/bin/env python3
# PLAIN ENGLISH (Claims Submission > Historical - William 12/11/2026, with screenshots of the Historical tab showing a nightly
#   "Batch ... EFFINGER ... All ... Complete" request: "there is a historical tab yes add it if it fixes it". Why: the Main Dashboard's
#   "Claims submitted, past 2 weeks" box counts amd.claim_runs, which run_alerts.py fills from the Run Alerts tab only, and Run Alerts
#   listed no claim run after 12/4/2026 although AdvancedMD sent a batch every night.)
# Decides: NOTHING in AdvancedMD. READ-ONLY there - never Move, Refresh-to-resubmit, Complete or any other button that changes anything.
# Reads, with the call William captured from his browser 12/11/2026 (class claimbuilder):
#   getclaimrequests mode=History startdate/enddate            the Claim Requests pane: one <request> per batch (requestid, requestdate,
#                                                              requestby, step/status, childcount)
#   getclaimrequests ... requestid=<id> singlerequest=1         that request's Claim Run Details: <submitter> rows (Submitter/Template) each
#                                                              holding <submitterdetail claimrunid claimcount claimamount status>
# Writes: the practice database (Neon, HIPAA): amd.claim_requests (one row per batch request; a request with no runs is stored with
#   claims 0 - a night AdvancedMD sent nothing) and amd.claim_runs (run_id = Run #, run_at = the request's date and time, submitter,
#   sent = Count, amount = Amount) with ON CONFLICT (run_id) DO UPDATE of last_seen ONLY - a row run_alerts.py wrote keeps its values,
#   and run_alerts' own load later brings its full columns to the new rows; a new row is inserted with open = false.
#   The workspace keeps the raw answers under <ws>/claimhistory/. Dollar totals go to Neon only, never into the repository.
# Never touches: claims, charts, payments, the boards.
# ---
"""Usage:
  python3 claim_history.py pull --ws <dir> [--days 16]      live read (read-only): the window list + one call per request
  python3 claim_history.py load --ws <dir>                  parse <ws>/claimhistory/ and upsert into Neon (NEON_DATABASE_URL)
  python3 claim_history.py selftest"""
import datetime, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = sys.argv[1:]
def opt(n, d=None): return A[A.index(n) + 1] if n in A and A.index(n) + 1 < len(A) else d
ATTR = re.compile(r'(\w+)="([^"]*)"')
def attrs(tag): return dict(ATTR.findall(tag))
def num(x):
    try: return float(x or 0)
    except (TypeError, ValueError): return 0.0


def _ts(s):
    """'11/26/2026 05:08 AM' -> '2026-11-26T05:08:00' (None when unreadable)."""
    try: return datetime.datetime.strptime((s or "").strip(), "%m/%d/%Y %I:%M %p").isoformat()
    except ValueError: return None


# ---------------------------------------------------------------- parsing (pure: the selftest feeds it fixtures)
def parse_requests(xml):
    """The window answer -> [request dicts]."""
    out = []
    for t in re.findall(r"<request [^>]*>", xml or ""):
        a = attrs(t)
        if not a.get("requestid") or a.get("requestid") == "0": continue
        out.append({"request_id": a["requestid"], "requested_at": _ts(a.get("requestdate")), "request_type": "Batch" if a.get("runmode") == "1" else ("mode " + a.get("runmode", "")),
                    "submitted_by": a.get("requestby"), "parameters": ("patients %s-%s" % (a.get("patientlow"), a.get("patienthigh"))) if (a.get("patientlow") or a.get("patienthigh")) else "All",
                    "status": a.get("status") or a.get("step")})
    return out


def parse_runs(xml):
    """One request's answer -> [run dicts] (one per <submitterdetail> carrying a claimrunid)."""
    out = []
    for sub in re.findall(r"<submitter [^>]*>.*?</submitter>", xml or "", re.S):
        s = attrs(re.match(r"<submitter [^>]*>", sub).group(0))
        for t in re.findall(r"<submitterdetail [^>]*>", sub):
            d = attrs(t)
            if not re.match(r"^\d+$", d.get("claimrunid") or ""): continue
            out.append({"run_id": int(d["claimrunid"]), "submitter": d.get("name") or s.get("name"), "sent": int(num(d.get("claimcount"))),
                        "amount": round(num(d.get("claimamount")), 2), "status": d.get("status"), "paper": s.get("ispaperclaimrun") == "1"})
    return out


# ---------------------------------------------------------------- live read (AdvancedMD, read-only)
def pull(ws, days=16):
    sys.path.insert(0, HERE); sys.path.insert(0, ws)
    import amd
    out = os.path.join(ws, "claimhistory"); os.makedirs(out, exist_ok=True)
    today = datetime.date.today(); lo = today - datetime.timedelta(days=days)
    win = {"mode": "History", "startdate": lo.strftime("%m/%d/%Y"), "enddate": today.strftime("%m/%d/%Y"), "nocookie": "1"}
    x = amd.post(amd.msg("getclaimrequests", "claimbuilder", win))
    open(os.path.join(out, "window.xml"), "w", encoding="latin-1", errors="replace").write(x)
    json.dump({"low": win["startdate"], "high": win["enddate"], "pulled": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")},
              open(os.path.join(out, "window.json"), "w"))
    reqs = parse_requests(x); calls = 1; runs = 0
    for r in reqs:
        a = dict(win, requestid=r["request_id"], singlerequest="1")
        y = amd.post(amd.msg("getclaimrequests", "claimbuilder", a)); calls += 1
        open(os.path.join(out, "request_%s.xml" % r["request_id"]), "w", encoding="latin-1", errors="replace").write(y)
        runs += len(parse_runs(y))
    print("claim history pull: %d request(s) %s-%s, %d claim run(s), %d call(s)" % (len(reqs), win["startdate"], win["enddate"], runs, calls))


# ---------------------------------------------------------------- the practice database (Neon)
DDL = [
    """create table if not exists amd.claim_requests (request_id text primary key, requested_at timestamp, request_type text,
         submitted_by text, parameters text, status text, run_ids bigint[], claims integer, amount numeric, first_seen timestamptz default now(),
         last_seen timestamptz default now())""",
]


def db():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "credentialing")); sys.path.insert(0, HERE)
    saved = sys.argv[:]; sys.argv = sys.argv[:1]
    try:
        import cred_vault
    finally:
        sys.argv = saved
    return cred_vault.DB()


def gather(ws):
    d = os.path.join(ws, "claimhistory")
    w = os.path.join(d, "window.xml")
    if not os.path.exists(w): sys.exit("no claimhistory/window.xml in %s - run pull first" % ws)
    reqs = parse_requests(open(w, encoding="latin-1").read()); runs = []
    for r in reqs:
        f = os.path.join(d, "request_%s.xml" % r["request_id"])
        rr = parse_runs(open(f, encoding="latin-1").read()) if os.path.exists(f) else []
        for x in rr: x["run_at"] = r["requested_at"]
        r["run_ids"] = [x["run_id"] for x in rr]; r["claims"] = sum(x["sent"] for x in rr); r["amount"] = round(sum(x["amount"] for x in rr), 2)
        runs += rr
    return reqs, runs


def summary(reqs, runs, low):
    nights = sum(1 for r in reqs if not r["run_ids"])
    newest = max((r["requested_at"] or "")[:10] for r in reqs if r["run_ids"]) if any(r["run_ids"] for r in reqs) else "none"
    return "Claims history: %d batch requests since %s, %d claim runs (%d claims), %d nights with nothing sent; newest run %s" % (
        len(reqs), low, len(runs), sum(x["sent"] for x in runs), nights, newest)


def load(ws):
    reqs, runs = gather(ws)
    d = db()
    for s in DDL: d.q(s)
    if reqs:
        d.q("""insert into amd.claim_requests (request_id, requested_at, request_type, submitted_by, parameters, status, run_ids, claims, amount)
               select request_id, requested_at, request_type, submitted_by, parameters, status,
                      array(select jsonb_array_elements_text(run_ids)::bigint), claims, amount
               from jsonb_to_recordset(%s::jsonb) as x(request_id text, requested_at timestamp, request_type text, submitted_by text,
                    parameters text, status text, run_ids jsonb, claims int, amount numeric)
               on conflict (request_id) do update set requested_at = excluded.requested_at, request_type = excluded.request_type,
                    submitted_by = excluded.submitted_by, parameters = excluded.parameters, status = excluded.status,
                    run_ids = excluded.run_ids, claims = excluded.claims, amount = excluded.amount, last_seen = now()""",
            [json.dumps(reqs)])
    if runs:
        d.q("""insert into amd.claim_runs (run_id, run_at, submitter, sent, amount, open)
               select run_id, run_at, submitter, sent, amount, false
               from jsonb_to_recordset(%s::jsonb) as x(run_id bigint, run_at timestamp, submitter text, sent int, amount numeric)
               on conflict (run_id) do update set last_seen = now()""",
            [json.dumps([{k: r[k] for k in ("run_id", "run_at", "submitter", "sent", "amount")} for r in runs])])
    low = json.load(open(os.path.join(ws, "claimhistory", "window.json"))).get("low", "?") if os.path.exists(os.path.join(ws, "claimhistory", "window.json")) else "?"
    print(summary(reqs, runs, low))


# ---------------------------------------------------------------- selftest (fixtures shaped like the real 12/11/2026 answers;
#   every value that is not a run number, date, count, dollar amount, status or submitter code is replaced)
FIX_WINDOW = ('<?xml version=\'1.0\' encoding=\'ISO-8859-1\'?><PPMDResults><Results requestid="0"><requestlist>'
              '<request loginkey="000000" licensekey="000000" name="PRACTICE" requestid="426921" istrial="0" requestdate="11/26/2026 05:08 AM" '
              'requestby="EFFINGER" patientlow="" patienthigh="" stepid="255" stepordinal="17" step="Processing Complete" status="Processing Complete" '
              'childerrors="0" childprogress="25" childcount="5.000" runmode="1" updated="1" />'
              '<request loginkey="000000" licensekey="000000" name="PRACTICE" requestid="426922" istrial="0" requestdate="11/27/2026 05:09 AM" '
              'requestby="EFFINGER" patientlow="" patienthigh="" stepid="255" stepordinal="17" step="Processing Complete" status="Processing Complete" '
              'childcount="0.000" runmode="1" updated="1" /></requestlist></Results></PPMDResults>')
FIX_ONE = ('<?xml version=\'1.0\' encoding=\'ISO-8859-1\'?><PPMDResults><Results requestid="426921"><requestlist><request requestid="426921" '
           'requestdate="11/26/2026 05:08 AM" requestby="EFFINGER" status="Processing Complete" runmode="1" /></requestlist><submitterlist>'
           '<submitter id="1" submitterid="1" name="*[STANDARD] CMS-1500 (02-12) RED (PRIMARY)" ispaperclaimrun="1"><submitterdetaillist>'
           '<submitterdetail id="11" name="*[STANDARD] CMS-1500 (02-12) RED (PRIMARY)" claimrunid="1700412" claimcount="3" claimamount="630.0000" '
           'status="Processing Complete" /></submitterdetaillist></submitter>'
           '<submitter id="2" submitterid="2" name="*MCKESSON PRV" ispaperclaimrun="0"><submitterdetaillist>'
           '<submitterdetail id="12" name="*MCKESSON PRV" claimrunid="1700413" claimcount="41" claimamount="7890.5000" status="Processing Complete" />'
           '<submitterdetail id="13" name="*MCKESSON PRV" claimrunid="" claimcount="0" claimamount="0" status="Processing Complete" />'
           '</submitterdetaillist></submitter></submitterlist></Results></PPMDResults>')


def selftest():
    reqs = parse_requests(FIX_WINDOW)
    assert [r["request_id"] for r in reqs] == ["426921", "426922"], reqs
    assert reqs[0]["requested_at"] == "2026-11-26T05:08:00" and reqs[0]["request_type"] == "Batch" and reqs[0]["parameters"] == "All"
    runs = parse_runs(FIX_ONE)
    assert [r["run_id"] for r in runs] == [1700412, 1700413], runs
    assert runs[0]["paper"] and not runs[1]["paper"] and runs[1]["sent"] == 41 and runs[1]["amount"] == 7890.5
    for r in runs: r["run_at"] = reqs[0]["requested_at"]
    reqs[0]["run_ids"] = [1700412, 1700413]; reqs[0]["claims"] = 44; reqs[1]["run_ids"] = []
    s = summary(reqs, runs, "11/25/2026")
    assert "2 batch requests" in s and "2 claim runs (44 claims)" in s and "1 nights with nothing sent" in s and "newest run 2026-11-26" in s, s
    print("claim_history selftest OK")


if __name__ == "__main__":
    cmd = A[0] if A else ""
    if cmd == "pull": pull(opt("--ws", os.getcwd()), int(opt("--days", 16)))
    elif cmd == "load": load(opt("--ws", os.getcwd()))
    elif cmd == "selftest": selftest()
    else: print(__doc__)
