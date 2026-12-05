#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test of the practice census in the billing runs - William, 12/5/2026: "all billing runs should check in with
#   this current practice census database when billing for example to know if they are on hospice they will need a gv modifier added, i
#   dont want anything in this to hold up billing codes though")
# Decides: nothing. Runs scripts/helpers/census_advice.py and scripts/helpers/claimocity_import.py INSIDE this process with stand-in
#   amd / resave / txh modules, a stand-in practice database and throwaway folders (no AdvancedMD, no practice database, no network, no
#   patient data - every chart id, date, name and number below is invented and put together at run time; the last checks prove the
#   privacy gate leaves this file and the helper alone). It proves the two halves of William's sentence:
#   THE CENSUS IS USED
#     - the helper asks the practice database ONE read-only question (a single SELECT of the census's billing view over the HTTPS route)
#       and reads of a row only chart_id, hospice, hospice_since, hospice_until and as_of - a name, a building or any other column a row
#       carries reaches no printed line and no saved file; a number in another column is never taken for a chart id;
#     - GV is due on a date of service only when the census positively shows the chart on hospice that day: from the day hospice began
#       (the census's own day; when it names none, the first day this helper saw the chart on hospice - carried from run to run in the
#       saved copy) to the day it ended; a chart no longer on hospice still gets GV for a visit inside the period the census gives;
#     - the feed import puts mcode713 on every visit and care-management line of such a visit - behind modifier 25 where the line has
#       it - and never on the quality lines; the register row names the codes (census_gv); the run prints ONE line that starts 'CENSUS:'
#       with counts only, keeps it in its register, and the feed digest prints it;
#   NOTHING IS HELD FOR IT
#     - every way the read can fail (no connection string, the view not made yet, an HTTP error, an answer that is not JSON, an empty
#       view, a time-out, a read that never answers, a helper that is missing or broken, the switch CENSUS_ADVICE=off) ends in the same
#       place: the import sends, byte for byte, the requests it sends with no census, enters every visit, and the line says why; the
#       helper never raises and every command ends with exit code 0; the connection string and the server's own text are in no message;
#     - the saved copy answers for 14 days when the database cannot be reached, and not a day longer;
#     - a visit AdvancedMD refuses WITH GV goes in WITHOUT it in the same run (the second request is the no-census request, byte for
#       byte) and no further line gets GV in that run; a visit refused with and without GV ends exactly as a refused visit ends with no
#       census; a refused visit the chart already shows part of is not sent a second time; an error of the second send is handled like an
#       error of the first - the run goes on with the next visit;
#     - the helper has two answers only ('GV' and 'as it is'), talks to nobody but the practice database, and the texts the scheduled
#       runs read say the census never holds a charge - the one-patient hospice hold that stood in two prompts is gone.
# Run: python3 tools/selftest/test_census_advice.py   (exit 1 on any failure; the last line says how many checks ran and how many failed)
import os, sys, io, re, json, time, types, shutil, atexit, tempfile, datetime, contextlib, subprocess, importlib.util, urllib.error
import xml.etree.ElementTree as ET
# THIS SELF-TEST NEVER REACHES ADVANCEDMD, THE PRACTICE DATABASE OR ANY OTHER HOST. Every network route is closed here, before anything
# else is loaded, and the names a shell may export for the practice database are taken out of this process.
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("the self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
for _k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"): os.environ[_k] = "http://127.0.0.1:9"
os.environ.update(NO_PROXY="", no_proxy="")
for _k in ("NEON_DATABASE_URL", "DATABASE_URL", "CENSUS_ADVICE", "EHPA_WS"): os.environ.pop(_k, None)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REL_HELPER = "scripts/helpers/census_advice.py"; REL_IMPORT = "scripts/helpers/claimocity_import.py"; REL_REPORT = "scripts/helpers/claimocity_report.py"
HELPER = os.path.join(ROOT, *REL_HELPER.split("/")); IMPORT = os.path.join(ROOT, *REL_IMPORT.split("/"))
def _read(rel):
    with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f: return f.read()
def _git(): return subprocess.run(["git", "-C", ROOT, "status", "--porcelain"], capture_output=True, text=True).stdout
BEFORE = _git()
N = [0]; FAILS = []
def check(name, cond, extra=""):
    """cond and extra may be functions: a check that raises is a failed check, not the end of the test"""
    N[0] += 1
    try: ok = bool(cond() if callable(cond) else cond)
    except Exception as e: ok = False; extra = "raised %s: %s" % (type(e).__name__, str(e)[:300])
    if not ok:
        try: extra = extra() if callable(extra) else extra
        except Exception as e: extra = "(detail raised %s)" % type(e).__name__
    print(("ok   " if ok else "FAIL ") + name + (("  -> " + str(extra)[:900]) if not ok and extra != "" else ""))
    if not ok: FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="census_selftest_"); atexit.register(shutil.rmtree, TMP, True)
WS = os.path.join(TMP, "ws"); os.makedirs(WS)                                   # the billing workspace of this test: the saved copy lives under it
os.environ.update(BILLING_WORKSPACE=WS, EHPA_REPO=os.path.join(TMP, "no_repo"), HOME=os.path.join(TMP, "home"))      # the helper finds no connection string anywhere
SNAP = os.path.join(WS, "patient_db", "census_snapshot.json")
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
CA = load("census_advice_selftest", HELPER)
DAY = [datetime.date(2026, 12, 5)]; CA.today = lambda: DAY[0]                   # the helper's day is fixed here
D = lambda s: datetime.date(*[int(x) for x in s.split("-")])
C_ = lambda n: "pat%d" % (40000 + n)                                            # invented chart ids
NAME = "ZZ " + "INVENTED" + " PERSON"; BUILDING = "Invented " + "Manor"         # what a census row may carry besides - and must stay out of every line and file
def rows(**change):
    r = [{"chart_id": C_(1), "hospice": True, "hospice_since": "2026-11-20", "hospice_until": None, "facility": BUILDING, "patient_name": NAME, "as_of": "2026-12-04T10:00:00Z"},
         {"chart_id": str(40002), "hospice": "t", "hospice_since": None, "hospice_until": None, "patient_name": NAME},            # on hospice, no start day on the census
         {"chart_id": C_(3).upper(), "hospice": False, "hospice_since": "2026-10-01", "hospice_until": "2026-10-31"},               # was on hospice in October
         {"chart_id": C_(4), "hospice": False, "facility": BUILDING},                                                              # never on hospice
         {"chart_id": C_(5), "status": "On Hospice", "hospice_start": "12/01/2026"},                                               # the same said with other column names
         {"chart_id": None, "hospice": True, "patient_id": "40099", "mrn": "40098"},                                               # no chart id: passed over
         {"chart_id": "MRN-" + "77", "hospice": True}]                                                                             # not a chart id
    for k, v in change.items(): r[int(k[1:]) - 1].update(v)
    return r
def read(rws=None, why="", ws=WS, **kw):
    return CA.census(force=True, fetcher=(lambda: (rws, why)), ws=ws, **kw)

# ---- 1. what the helper reads of a census row, and the day rule ----------------------------------------------------------------------
c = read(rows())
check("1a a census of 5 charts: 3 on hospice today, one of them with no start day on the census, 2 rows without a chart id passed over - and the census is usable",
      lambda: c["ok"] is True and c["source"] == "the practice database" and (c["total"], c["hospice"], c["nostart"], c["unread"]) == (5, 3, 1, 2) and c["as_of"] == "2026-12-04", lambda: {k: v for k, v in c.items() if k != "charts"})
G = lambda n, d, cc=None: CA.gv_due(C_(n), d, cc if cc is not None else c)
check("1b hospice with a start day: no GV the day before, GV on the day and on every day after it (no end day)",
      lambda: [G(1, x) for x in ("11/19/2026", "11/20/2026", "12/05/2026", "01/15/2027")] == [False, True, True, True])
check("1c hospice with NO start day on the census: GV only from the first day this helper saw the chart on hospice (today) - a visit dated before it goes as it is",
      lambda: [G(2, x) for x in ("11/01/2026", "12/04/2026", "12/05/2026", "12/06/2026")] == [False, False, True, True])
check("1d no longer on hospice, but the census gives both days: GV for a visit inside the period, none before or after it",
      lambda: [G(3, x) for x in ("09/30/2026", "10/01/2026", "10/31/2026", "11/01/2026", "12/05/2026")] == [False, True, True, False, False])
check("1e a chart not on hospice, a chart the census does not list, and the number of ANOTHER column of a row with no chart id: never GV",
      lambda: [G(4, "12/05/2026"), G(77, "12/05/2026"), CA.gv_due("pat40099", "12/05/2026", c), CA.gv_due("40098", "12/05/2026", c)] == [False, False, False, False])
check("1f the same said with the columns status / hospice_start: GV from that day", lambda: [G(5, "11/30/2026"), G(5, "12/01/2026")] == [False, True])
check("1g a chart id is the same chart written pat40001, 40001, PAT40001 or as a number - and nothing else is",
      lambda: all(CA.gv_due(x, "11/20/2026", c) is True for x in (C_(1), "40001", " PAT40001 ", 40001)) and not any(CA.gv_due(x, "11/20/2026", c) for x in ("pat40001x", "40001-1", "x40001", "", None, "pat", 4.5)))
check("1h a date of service is read as 11/20/2026, 2026-11-20, 20261120 or a date - a day that does not read as a day is never GV",
      lambda: all(CA.gv_due(C_(1), x, c) is True for x in ("11/20/2026", "2026-11-20", "20261120", "2026-11-20T08:00:00Z", D("2026-11-20"), datetime.datetime(2026, 11, 20, 9))) and not any(CA.gv_due(C_(1), x, c) for x in ("soon", "", None, "13/45/2026", 20261120.5, [], {})))
check("1i an end day on a hospice row closes it: GV up to that day, none after", lambda: (lambda c2: [CA.gv_due(C_(1), x, c2) for x in ("12/01/2026", "12/02/2026")] == [True, False])(read(rows(r1={"hospice_until": "2026-12-01"}))))
check("1j several rows for one chart: one row that says hospice on the day is enough",
      lambda: (lambda c2: (CA.gv_due(C_(4), "12/03/2026", c2), CA.gv_due(C_(4), "11/30/2026", c2), c2["total"]) == (True, False, 5))(read(rows() + [{"chart_id": C_(4), "hospice": True, "hospice_since": "2026-12-02"}])))
check("1k yes is true / 'true' / 't' / 'yes' / 1 - and nothing else (a row that says 'no', 0, 'false' or nothing is not on hospice)",
      lambda: [CA.yes(x) for x in (True, "true", "T", " yes ", "y", 1, "1")] == [True] * 7 and not any(CA.yes(x) for x in (False, "false", "no", 0, "0", None, "", "hospice?", 2, [], {})))
c = read(rows())

# ---- 2. the ONE line and the saved copy: counts only ------------------------------------------------------------------------------------
LINE = CA.line(c)
check("2a the line: counts, the source and the census's own day - and it ends with the words that nothing is held",
      lambda: LINE == "CENSUS: 5 chart(s) on the practice census, 3 on hospice (the practice database, census as of 2026-12-04) [1 on hospice with no start day on the census - GV from the first day the billing runs saw each on hospice] "
                      "[2 row(s) without a chart id passed over] - a visit entered for a chart on hospice carries GV; nothing is held for the census", LINE)
check("2b the line with what a run did: 'GV at entry: 2 visit(s) on 1 chart(s)'", lambda: " - GV at entry: 2 visit(s) on 1 chart(s) - a visit entered for a chart on hospice carries GV; nothing is held for the census" in CA.line(c, gv=(2, 1)))
check("2c the line names no chart, no person, no building and no hospice day", lambda: not re.search(r"4000\d|2026-11-20|2026-10|11/20|12/01", LINE) and NAME not in LINE and BUILDING not in LINE and "pat" not in LINE.replace("patient", ""))
SNAP1 = json.load(open(SNAP))
check("2d the saved copy is in the workspace's patient_db/ and holds only the charts with a hospice answer or period: chart ids, the answer, its two days and the first day seen",
      lambda: sorted(SNAP1) == ["as_of", "charts", "hospice", "read_on", "schema", "total", "view"] and SNAP1["read_on"] == "2026-12-05" and (SNAP1["total"], SNAP1["hospice"]) == (5, 3)
      and SNAP1["charts"] == {"40001": [[True, "2026-11-20", None, None]], "40002": [[True, None, None, "2026-12-05"]], "40003": [[False, "2026-10-01", "2026-10-31", None]], "40005": [[True, "2026-12-01", None, None]]}, SNAP1)
check("2e ... no name, no building and no other column of a census row is in the saved copy; nothing else was written in the workspace",
      lambda: NAME not in open(SNAP).read() and BUILDING not in open(SNAP).read() and "40004" not in open(SNAP).read() and sorted(os.listdir(WS)) == ["patient_db"] and os.listdir(os.path.join(WS, "patient_db")) == ["census_snapshot.json"])
check("2f patient_db/ is never in git (the saved copy cannot reach the repository)", lambda: subprocess.run(["git", "-C", ROOT, "check-ignore", "-q", "patient_db/census_snapshot.json"]).returncode == 0)

# ---- 3. the first day seen is carried from run to run -----------------------------------------------------------------------------------
DAY[0] = D("2026-12-09"); c = read(rows() + [{"chart_id": C_(6), "hospice": True}])
check("3a four days later: the chart with no start day keeps the day it was FIRST seen (12/5) - a visit of 12/6 now gets GV; a chart that appears today starts today",
      lambda: [G(2, "12/04/2026"), G(2, "12/05/2026"), G(2, "12/06/2026"), G(6, "12/08/2026"), G(6, "12/09/2026")] == [False, True, True, False, True] and c["nostart"] == 2)
DAY[0] = D("2026-12-12"); c = read(rows(r2={"hospice": False}))
check("3b the chart leaves hospice and the census names no days: no GV any more, for any day", lambda: [G(2, "12/06/2026"), G(2, "12/12/2026")] == [False, False] and "40002" not in json.load(open(SNAP))["charts"])
DAY[0] = D("2026-12-20"); c = read(rows())
check("3c ... and when it is on hospice again later, the first day seen is THAT day - never the old one", lambda: [G(2, "12/06/2026"), G(2, "12/19/2026"), G(2, "12/20/2026")] == [False, False, True])
DAY[0] = D("2026-12-21"); c = read(rows(r2={"hospice_since": "2026-12-03"}))
check("3d the census names the start day after all: its own day counts from then on", lambda: [G(2, "12/02/2026"), G(2, "12/03/2026")] == [False, True] and c["nostart"] == 0)
DAY[0] = D("2026-12-05"); os.remove(SNAP); c = read(rows())

# ---- 4. no census: every way the read can fail ends in 'as it is' -------------------------------------------------------------------------
DOWN = "the practice database could not be reached (TimeoutError)"
c2 = read(None, DOWN)
check("4a the database cannot be reached, a saved copy of today is there: the copy answers, with the same answers, and the line says which copy and why",
      lambda: c2["ok"] is True and c2["source"] == "the saved copy" and [CA.gv_due(C_(n), x, c2) for n, x in ((1, "11/20/2026"), (2, "12/04/2026"), (2, "12/05/2026"), (3, "10/15/2026"), (4, "12/05/2026"))] == [True, False, True, True, False]
      and CA.line(c2).startswith("CENSUS: 5 chart(s) on the practice census, 3 on hospice (the saved copy of 2026-12-05, census as of 2026-12-04) [1 on hospice with no start day") and ("[%s]" % DOWN) in CA.line(c2), lambda: CA.line(c2))
check("4b ... reading from the copy writes nothing: the copy keeps the day it was read", lambda: json.load(open(SNAP))["read_on"] == "2026-12-05")
DAY[0] = D("2026-12-19"); c2 = read(None, DOWN)
check("4c fourteen days later the copy still answers", lambda: c2["ok"] is True and c2["source"] == "the saved copy" and CA.gv_due(C_(1), "12/18/2026", c2) is True)
DAY[0] = D("2026-12-20"); c2 = read(None, DOWN)
NOT_READ = "CENSUS: not read (%s) - every charge goes exactly as without the census; nothing is held for the census"
check("4d on the fifteenth day it does not: no census - nothing gets GV - and the line says so in the fixed words",
      lambda: c2 == {"ok": False, "note": DOWN} and not any(CA.gv_due(C_(n), "12/19/2026", c2) for n in range(1, 7)) and CA.line(c2) == NOT_READ % DOWN, lambda: (c2, CA.line(c2)))
DAY[0] = D("2026-12-04"); c2 = read(None, DOWN)
check("4e a copy dated after today is not used either", lambda: c2["ok"] is False)
DAY[0] = D("2026-12-05")
for _label, _text in (("not JSON", "{ not json"), ("another shape", json.dumps({"schema": "something-else", "charts": {}})), ("charts that are no table", json.dumps({"schema": "census-snapshot/1", "read_on": "2026-12-05", "charts": [1, 2]})),
                      ("odd rows", json.dumps({"schema": "census-snapshot/1", "read_on": "2026-12-05", "total": "x", "charts": {"40001": "yes", "x": [[True]], "40002": [[True, None, None, "2026-12-01"], 7, [1, 2]]}}))):
    open(SNAP, "w").write(_text); c2 = read(None, DOWN)
    check("4f a saved copy that is %s never stops anything: what does not read is passed over and nothing raises" % _label,
          lambda: c2["ok"] in (True, False) and CA.gv_due(C_(1), "12/05/2026", c2) is False and CA.line(c2).startswith("CENSUS: ") and CA.line(c2).endswith("nothing is held for the census"), lambda: c2)
os.remove(SNAP)
for _label, _rws, _why, _want in (("an empty view", [], "", "the census view is empty"), ("rows that carry no chart id", [{"hospice": True}, {"chart_id": ""}, 7, None], "", "the census view answered 4 row(s) and none carries a chart id this helper can read"),
                                  ("no connection string", None, "no connection string for the practice database in this container", "no connection string for the practice database in this container"),
                                  ("the view not made yet", None, "the census view census.billing_status is not in the practice database yet", "the census view census.billing_status is not in the practice database yet")):
    c2 = read(_rws, _why)
    check("4g %s, no saved copy: no census - nothing gets GV, and the line gives the reason" % _label, lambda: c2 == {"ok": False, "note": _want} and CA.gv_due(C_(1), "12/05/2026", c2) is False and CA.line(c2) == NOT_READ % _want, lambda: (c2, CA.line(c2)))
check("4h with no saved copy nothing was written by a failed read", lambda: not os.path.exists(SNAP))
_t0 = time.time(); c2 = CA.census(force=True, fetcher=lambda: time.sleep(6) or (rows(), ""), ws=WS, limit=0.3); _took = time.time() - _t0
check("4i a read that never answers is left behind after the limit by the clock (0.3 s here; 30 s in a run): no census, in the fixed words, and the run goes on",
      lambda: _took < 3 and c2 == {"ok": False, "note": "the practice database did not answer within 0.3 seconds"}, lambda: (_took, c2))
c2 = CA.census(force=True, fetcher=lambda: 1 / 0, ws=WS)
check("4j a read that raises: no census, the kind of error only", lambda: c2 == {"ok": False, "note": "the practice database could not be reached (ZeroDivisionError)"}, lambda: c2)
c2 = CA.census(force=True, fetcher=lambda: "nonsense", ws=WS)
check("4k a read that answers something that is no answer at all: no census, and nothing raises", lambda: c2["ok"] is False and c2["note"].startswith("an error of the census helper's own ("), lambda: c2)
NOWS = os.path.join(TMP, "no_workspace_here"); c2 = read(rows(), ws=NOWS)
check("4l where there is no billing workspace the census still answers - and no folder is made for a copy", lambda: c2["ok"] is True and CA.gv_due(C_(1), "12/05/2026", c2) is True and not os.path.exists(NOWS))
check("4m nothing raises on odd values, and gv_due answers True or False only",
      lambda: all(CA.gv_due(a, b, cc) in (True, False) for a in (None, object(), b"x", [1], {"a": 1}, 10 ** 30, "pat1") for b in (None, object(), b"x", [1], 10 ** 30, "12/05/2026") for cc in ({}, {"ok": True}, {"ok": True, "charts": 5}, {"ok": True, "charts": {"1": "x"}}, {"ok": True, "charts": {"1": [[True]]}}, {"ok": "yes", "charts": None}, c))
      and [CA.chart_key(x) for x in (None, object(), b"12", [], "pat000", "pat007")] == ["", "", "", "", "0", "7"] and [CA.day(x) for x in (None, object(), [], "2026-02-30", "99/99/2026")] == [None] * 5
      and CA.shape(None)["total"] == 0 and CA.shape([None, 5, "x", {"chart_id": object()}])["unread"] == 4 and CA.line({}).startswith("CENSUS: not read (") and CA.line("x").startswith("CENSUS: not read (") and CA.line(c, gv="x").startswith("CENSUS: not read ("))

# ---- 5. the ONE read: a single read-only question, and no secret in any message --------------------------------------------------------
HOST = "ep-invented-" + "000" + ".example.invalid"; PW = "pw" + "-INVENTED-" + "secret"; URL = "postgres" + "ql://owner:" + PW + "@" + HOST + "/neondb?sslmode=require"
SERVER_TEXT = "relation does not exist for " + NAME
SEEN = []
class _Resp:
    def __init__(self, text): self.text = text
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.text.encode("utf-8")
def opener(answer):
    def _open(req, timeout=None):
        SEEN.append((req.full_url, req.get_method(), dict(req.header_items()), req.data.decode("utf-8"), timeout))
        if isinstance(answer, Exception): raise answer
        return _Resp(answer)
    return _open
def http_error(status, body): return urllib.error.HTTPError("https://%s/sql" % HOST, status, "x", {}, io.BytesIO(body.encode("utf-8")))
got, why = CA.fetch(URL, opener=opener(json.dumps({"rows": [[json.dumps(r)] for r in rows()[:3]] + [[{"chart_id": C_(4), "hospice": False}]]})))
check("5a the read: ONE POST to the database host's /sql route with the connection string in its header, the helper's 20 seconds on it - and the rows come back as they are",
      lambda: len(SEEN) == 1 and SEEN[0][0] == "https://%s/sql" % HOST and SEEN[0][1] == "POST" and {k.lower(): v for k, v in SEEN[0][2].items()}.get("neon-connection-string") == URL and SEEN[0][4] == 20 and why == "" and got == rows()[:3] + [{"chart_id": C_(4), "hospice": False}], lambda: (SEEN, got, why))
Q = json.loads(SEEN[0][3])["query"]
check("5b the question is ONE read-only statement - a SELECT of the census's billing view, with no second statement and no word that writes",
      lambda: Q == CA.QUERY == "select to_jsonb(v) from census.billing_status v" and json.loads(SEEN[0][3])["params"] == [] and ";" not in Q and not re.search(r"\b(insert|update|delete|drop|alter|create|truncate|grant|merge|call|copy)\b", Q, re.I), Q)
FAILS_READ = [("the view is not there (42P01)", http_error(400, json.dumps({"code": "42P01", "message": SERVER_TEXT + " " + URL})), "the census view census.billing_status is not in the practice database yet"),
              ("the schema is not there (3F000)", http_error(400, json.dumps({"code": "3F000", "message": SERVER_TEXT})), "the census view census.billing_status is not in the practice database yet"),
              ("a refused login (28P01)", http_error(400, json.dumps({"code": "28P01", "message": "password " + PW + " refused"})), "the practice database answered HTTP 400 (Postgres 28P01)"),
              ("a server error with a body that is no JSON", http_error(500, "<html>" + SERVER_TEXT + URL + "</html>"), "the practice database answered HTTP 500"),
              ("a time-out", TimeoutError("timed out talking to " + URL), "the practice database could not be reached (TimeoutError)"),
              ("an address that does not resolve", urllib.error.URLError("no such host " + HOST), "the practice database could not be reached (URLError)"),
              ("an answer that is not JSON", "<html>" + SERVER_TEXT + "</html>", "the practice database could not be reached (JSONDecodeError)")]
OUT5 = [(lab, CA.fetch(URL, opener=opener(ans)), want) for lab, ans, want in FAILS_READ]
check("5c every failed read answers (no rows, why) in fixed words that name the kind of failure only - seven kinds", lambda: [(g, w) for _l, (g, w), _x in OUT5] == [(None, x) for _l, _g, x in OUT5], lambda: [w for _l, (_g, w), _x in OUT5])
check("5d ... and neither the connection string, its password, the host nor the server's own text is in any of those words", lambda: not any(s in w for _l, (_g, w), _x in OUT5 for s in (URL, PW, HOST, SERVER_TEXT, NAME)))
check("5e no connection string in this container (none in the environment, none in a secrets file): the read is not even tried",
      lambda: (lambda n0: CA.fetch(opener=opener("{}")) == (None, "no connection string for the practice database in this container") and len(SEEN) == n0)(len(SEEN)) and CA._url() == "")
check("5f a connection string that is no URL, and an answer of more rows than a census can have: refused in fixed words",
      lambda: CA.fetch("postgres", opener=opener("{}")) == (None, "the practice database's connection string does not read as a URL")
      and (lambda r: r[0] is None and r[1] == "the census view answered more than %d rows - that is not a census" % CA.MAX_ROWS)(CA.fetch(URL, opener=opener(json.dumps({"rows": [[{"chart_id": "1"}]] * (CA.MAX_ROWS + 2)})))))
check("5g an answer with no rows, or rows that are no rows: an empty list, never an error", lambda: [CA.fetch(URL, opener=opener(x)) for x in ("{}", '{"rows": null}', '{"rows": [[], [5], ["not json"]]}'.replace('["not json"]', '[7]'), "[]")] == [([], "")] * 4)
os.makedirs(os.path.join(TMP, "no_repo", "secrets")); open(os.path.join(TMP, "no_repo", "secrets", "neon_database_url"), "w").write("  " + URL + "\n")
_buf5 = io.StringIO(); CA._MEM.clear()
with contextlib.redirect_stdout(_buf5): _rc5 = CA.main(["refresh"])      # the helper's OWN read, with that connection string: this test has closed the network, so the read fails where it would connect
check("5h the connection string is found where the practice-database tool finds it (the repository's secrets file here); the helper's own read then ends at the closed network - one line, exit 0, and nothing of the connection string in it",
      lambda: CA._url() == URL and _rc5 == 0 and _buf5.getvalue() == (NOT_READ % "the practice database could not be reached (RuntimeError)") + "\n" and not any(x in _buf5.getvalue() for x in (URL, PW, HOST)), lambda: (_rc5, _buf5.getvalue()))
CA._MEM.clear()
shutil.rmtree(os.path.join(TMP, "no_repo"))

# ---- 6. the two commands: one line, exit 0 - whatever happened ----------------------------------------------------------------------------
def run_main(argv, fetch=None):
    _f = CA.fetch; CA.fetch = fetch or (lambda *a, **k: (rows(), "")); CA._MEM.clear(); buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): rc = CA.main(list(argv))
    finally: CA.fetch = _f; CA._MEM.clear()
    return rc, buf.getvalue()
os.path.exists(SNAP) and os.remove(SNAP)
M6 = {k: run_main(a) for k, a in (("refresh", ["refresh"]), ("none", []), ("gv", ["check", C_(1), "11/20/2026"]), ("asis", ["check", "40001", "2026-11-19"]), ("other", ["check", C_(4), "12/05/2026"]),
                                   ("bad", ["check", "nobody", "someday"]), ("short", ["check", C_(1)]), ("unknown", ["hold", "everything"]))}
check("6a refresh (and no word at all) prints the ONE line and ends with exit 0", lambda: M6["refresh"][0] == 0 and M6["none"] == M6["refresh"] and M6["refresh"][1].count("\n") == 1 and M6["refresh"][1].startswith("CENSUS: 5 chart(s) on the practice census, 3 on hospice (the practice database"), M6["refresh"])
check("6b check answers one of two things - 'GV: ...' or 'AS IT IS: ...' - and always ends with exit 0",
      lambda: M6["gv"] == (0, "GV: the practice census shows chart pat40001 on hospice on that day - a line entered for it carries GV (mcode713); nothing is held for the census\n")
      and M6["asis"] == (0, "AS IT IS: the practice census does not show chart pat40001 on hospice on that day - the line goes as it is; nothing is held for the census\n") and M6["other"][1].startswith("AS IT IS: ") and M6["bad"][1].startswith("AS IT IS: that is not a chart id and a day this helper reads") and "nobody" not in M6["bad"][1] and "someday" not in M6["bad"][1]
      and all(v[0] == 0 and v[1].count("\n") == 1 and v[1].rstrip().endswith("nothing is held for the census") for v in M6.values()), M6)
check("6c a word the helper does not know (even 'hold everything') and a check with a word missing: it says what it can do and ends with exit 0 - there is no command that holds",
      lambda: M6["unknown"] == M6["short"] == (0, "census_advice: refresh | check <chart id> <date of service> - it only reads the census and prints; nothing is held for the census\n"), (M6["unknown"], M6["short"]))
os.path.exists(SNAP) and os.remove(SNAP)      # the reads above saved a copy; the next checks are about a run that has none
M6b = {k: run_main(a, fetch=f) for k, a, f in (("down", ["refresh"], lambda *a, **k: (None, DOWN)), ("check_down", ["check", C_(1), "11/20/2026"], lambda *a, **k: (None, DOWN)), ("raise", ["refresh"], lambda *a, **k: 1 / 0))}
check("6d with no census both commands still print one line and end with exit 0 - 'not read ... every charge goes exactly as without the census'",
      lambda: M6b["down"] == (0, (NOT_READ % DOWN) + "\n") and M6b["check_down"] == (0, "AS IT IS: no census was read (%s) - every charge goes exactly as without the census; nothing is held for the census\n" % DOWN)
      and M6b["raise"] == (0, (NOT_READ % "the practice database could not be reached (ZeroDivisionError)") + "\n"), M6b)
_c0 = CA.census; CA.census = lambda *a, **k: 1 / 0
try: M6c = run_main(["refresh"]), run_main(["check", C_(1), "11/20/2026"])
finally: CA.census = _c0
check("6e even an error of the helper's own ends in one 'CENSUS: not read' line and exit 0", lambda: all(rc == 0 and out == (NOT_READ % "ZeroDivisionError") + "\n" for rc, out in M6c), M6c)
os.path.exists(SNAP) and os.remove(SNAP)
_env = dict(os.environ); P6 = subprocess.run([sys.executable, HELPER, "refresh"], capture_output=True, text=True, env=_env, cwd=TMP, timeout=120)
P6b = subprocess.run([sys.executable, HELPER, "check", C_(1), "11/20/2026"], capture_output=True, text=True, env=_env, cwd=TMP, timeout=120)
check("6f started as a program, as a run starts it - here with no connection string: one line, nothing on the error stream, exit 0, and nothing written where it was started",
      lambda: (P6.returncode, P6.stderr, P6.stdout) == (0, "", (NOT_READ % "no connection string for the practice database in this container") + "\n") and P6b.returncode == 0 and P6b.stdout.startswith("AS IT IS: no census was read (") and P6b.stderr == ""
      and sorted(x for x in os.listdir(TMP) if x != "home") == ["ws"] and not os.path.exists(SNAP), lambda: (P6.returncode, P6.stdout, P6.stderr, os.listdir(TMP)))
SRC = _read(REL_HELPER); CODE = "\n".join(l for l in SRC.splitlines() if not l.lstrip().startswith("#"))
check("6g the helper's code: ONE way out (exit code 0), no module of the AdvancedMD helpers, ONE place that opens a connection, and no word of a hold among its answers",
      lambda: re.findall(r"sys\.exit\([^\n]*", CODE) == ["sys.exit(main(sys.argv[1:]))"] and re.findall(r"^\s+return (\d+)\s*$", CODE.split("def main(argv):", 1)[1], re.M) == ["0"] and "raise " not in CODE.replace("raise answer", "")
      and not re.search(r"^\s*(?:import|from)\s+[^\n]*\b(?:amd|resave|recode|txh|gv_rebill|freq1_visit|void_tx|subprocess|socket)\b", CODE, re.M) and CODE.count("urlopen") == 1
      and not re.search(r"\bHOLD|\bhold\b(?! up|s nothing)|do not bill|DO NOT BILL|\bvoid\w*\(", "\n".join(re.findall(r'"[^"\n]*"', CODE)).replace("nothing is held for the census", "")), lambda: re.findall(r"sys\.exit\([^\n]*", CODE))

# ---- 7. the feed import with the census: stand-ins for AdvancedMD (nothing here can reach it) -------------------------------------------
FEED = os.path.join(TMP, "feed"); os.makedirs(os.path.join(FEED, "hl7")); os.makedirs(os.path.join(FEED, "registers")); os.chdir(FEED)
os.environ.update(FEED_STAMP="SELFTEST", FEED_HL7_DIR=os.path.join(FEED, "hl7"), FEED_DX_CACHE=os.path.join(FEED, "dx.json"))
open(os.path.join(FEED, "deceased_cache_selftest.json"), "w").write("{}"); os.environ["DECEASED_CACHE"] = os.path.join(FEED, "deceased_cache_selftest.json")
NPI = "1225327380"; NURSING = "Aspire of Tallahassee"; NURSING2 = "BRYNWOOD OPERATIONS LLC"      # the practice's own rendering NPI and two of its buildings, as the import's own tables name them
def ft1(cpt, dos):
    f = ["FT1"] + [""] * 25; f[4] = dos; f[10] = "1"; f[19] = "I10"; f[25] = cpt + "^x"; return "|".join(f)
def hl7(fid, fac, lines):
    pv1 = ["PV1", "1", "I", "", "", "", "", NPI + "^x"] + [""] * 37
    return "MSH|^~\\&|feed|" + fac + "|x|x|20261202||DFT^P03|1|P|2.3\rPID|1||" + fid + "\r" + "|".join(pv1) + "\r" + "".join(ft1(c_, d_) + "\r" for c_, d_ in lines)
VIS = ("99309", "20261202"); VIS2 = ("99309", "20261203"); CCM = [("99487", "20261130"), ("99489", "20261130")]
RAW = [("n2", NURSING, [VIS]), ("h1", NURSING, [VIS]), ("h1", NURSING, [VIS2]), ("h2", NURSING2, CCM), ("p1", NURSING, [VIS]), ("h3", NURSING, [VIS])]
open(os.path.join(FEED, "hl7", "a.hl7"), "w").write("".join(hl7(*x) for x in RAW))
json.dump([], open("feed_parsed_SELFTEST.json", "w")); json.dump({}, open("feed_match_SELFTEST.json", "w")); json.dump({"I10": "dcode1", "E119": "dcode2"}, open("dx.json", "w"))
POSTS = []; SEQ = [500]; REFUSED = set(); CHART = {}
ECHO = {"refuse_gv": False, "refuse_all": False, "partial": False, "raise_second": False}; ECHO0 = dict(ECHO)
amd = types.ModuleType("amd")
amd.msg = lambda action, cls, attrs=None, children="": '<ppmdmsg action="%s" class="%s"%s>%s</ppmdmsg>' % (action, cls, "".join(' %s="%s"' % kv for kv in (attrs or {}).items()), children)
amd._msgtime = lambda: "t"; amd.login_cached = lambda: None
def _post(body, timeout=0):
    POSTS.append(body)
    if "getdemographic" in body: return '<r><patient respparty="resp9" insorder="1" deceased=""/><insplan id="ins1" carrier="car6085" begindate="01/01/2020" enddate="" x="" sequence="1"/></r>'
    if 'action="addvisit"' in body: SEQ[0] += 1; return '<r><visit id="vst%d"/></r>' % SEQ[0]
    if 'action="updvisitwithnewcharges"' in body:
        vid = re.search(r'<visit id="(vst\d+)"', body).group(1); gv = "mcode713" in body
        if ECHO["raise_second"] and vid in REFUSED: raise TimeoutError("read timed out")
        if ECHO["refuse_all"] or (ECHO["refuse_gv"] and gv):
            REFUSED.add(vid)
            if ECHO["partial"]: CHART.setdefault(re.search(r'patientid="pat(\d+)"', body).group(1), []).append(("99309", "12/02/2026"))      # the stand-in stores a line although it answers with a fault
            return "<r><Fault>the modifier is not accepted for " + NAME + "</Fault></r>"
        sent = re.findall(r'proccode="(pcode\d+)" cobcode="" pos="(\d+)"', body)
        return '<r><visit id="%s">%s</visit></r>' % (vid, "".join('<charge id="charge%d%d" fee="1.00" pos="%s"/>' % (int(vid[3:]), i, q) for i, (_pc, q) in enumerate(sent)))
    return "<r/>"
amd.post = _post
resave = types.ModuleType("resave"); resave.detail = lambda cid: '<r><visit episode="eps9" refplan=""/></r>'
txh = types.ModuleType("txh")
def _fetch(num):
    root = ET.Element("r")
    for i, row in enumerate(CHART.get(str(num), [])): ET.SubElement(root, "charge", {"id": "charge%d" % (i + 1), "proccode": row[0], "dos": row[1], "void": "0", "fee": "1.00"})
    return root
txh.fetch = _fetch
sys.modules.update({"amd": amd, "resave": resave, "txh": txh})
ci = load("claimocity_import_census_selftest", IMPORT)
ci.run_day = lambda: datetime.date(2026, 11, 20)
ci.time.sleep = lambda s: None

# the stand-in practice database of the import: the REAL helper, loaded from a stand-in "repository clone", with its ONE read answered from a file of this test
CLONE = os.path.join(TMP, "clone_helpers"); os.makedirs(CLONE); ROWS_FILE = os.path.join(TMP, "census_rows.json"); ci.CENSUS_REPO = CLONE
WRAP = ("import importlib.util, json, datetime\n_s = importlib.util.spec_from_file_location('census_advice_real', %r); m = importlib.util.module_from_spec(_s); _s.loader.exec_module(m)\n"
        "m.today = lambda: datetime.date(2026, 12, 5)\n"
        "def _rows(*a, **k):\n    j = json.load(open(%r))\n    if isinstance(j, dict) and j.get('raise'): raise RuntimeError('stand-in')\n    return (j, '') if isinstance(j, list) else (None, str(j.get('why')))\n"
        "m.fetch = _rows\ncensus, gv_due, line = m.census, m.gv_due, m.line\n") % (HELPER, ROWS_FILE)
def clone(text=WRAP):
    open(os.path.join(CLONE, "census_advice.py"), "w").write(text)
def census_rows(x): json.dump(x, open(ROWS_FILE, "w"))
HOSPICE = [{"chart_id": "pat9", "hospice": True, "hospice_since": "2026-11-01"}, {"chart_id": "pat5001", "hospice": True, "hospice_since": "2026-11-01"}, {"chart_id": "pat5002", "hospice": True, "hospice_since": "2026-11-01"},
           {"chart_id": "pat5003", "hospice": False}, {"chart_id": "pat5004", "hospice": True, "hospice_since": "2026-11-01"}]
def census_on(rws=HOSPICE):
    os.path.exists(SNAP) and os.remove(SNAP); clone(); census_rows(rws); ci.census_load()
def census_off(): ci.CENSUS[0] = None; ci.CENSUS[2] = ""
def ctx(pid="pat9", live=()): return {"live": set(live), "episode": "eps9", "resp": "resp9", "refplan": "", "insorder": "1", "pid": pid}
def msg(fid, lines): return {"pid": fid, "name": "x", "dob": "", "FT1": [{"cpt": c_, "dos": d_, "dx": "I10^E119", "units": "1"} for c_, d_ in lines]}
def build(lines, pid="pat9", fid="n2"):
    out, info = ci.build(msg(fid, lines), ctx(pid))
    return out, info
MODS = lambda body: re.findall(r'modcodes="([^"]*)"[^>]*proccode="(pcode\d+)"', body)

census_off(); B0, I0 = build([VIS]); C0, IC0 = build(CCM, fid="h2")
check("7a (the ground) with no census the visit line carries no modifier and the care-management add-on carries modifier 25 - and no row names the census",
      lambda: [m for m, _p in MODS(B0[1])] == [""] and [m for m, _p in MODS(C0[1])] == ["", "mcode7"] and "census_gv" not in I0 and "census_gv" not in IC0 and B0[1] == B0[2], lambda: (MODS(B0[1]), MODS(C0[1])))
census_on()
check("7b the import loads the helper from the repository clone and holds a census: its line is the helper's", lambda: ci.CENSUS[0] is not None and ci.CENSUS[2] == "" and ci.CENSUS[1].startswith("CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database)"), lambda: ci.CENSUS[1:])
B1, I1 = build([VIS]); C1, IC1 = build(CCM, fid="h2")
check("7c a visit of a chart on hospice: GV (mcode713) on its line, and the row names the code", lambda: [m for m, _p in MODS(B1[1])] == ["mcode713"] and I1["census_gv"] == ["99309"] and B1[1] == B1[2], lambda: (MODS(B1[1]), I1.get("census_gv")))
check("7d care management: GV on both lines - BEHIND modifier 25 on the add-on - and the row names both codes", lambda: [m for m, _p in MODS(C1[1])] == ["mcode713", "mcode7 mcode713"] and IC1["census_gv"] == ["99487", "99489"], lambda: (MODS(C1[1]), IC1.get("census_gv")))
check("7e GV is the ONLY difference: with it taken out again the requests are, byte for byte, the requests built with no census - and nothing else of the row differs",
      lambda: (ci.census_strip(B1[1]), ci.census_strip(B1[2]), B1[0]) == (B0[1], B0[2], B0[0]) and (ci.census_strip(C1[1]), ci.census_strip(C1[2]), C1[0]) == (C0[1], C0[2], C0[0])
      and {k: v for k, v in I1.items() if k != "census_gv"} == I0 and {k: v for k, v in IC1.items() if k != "census_gv"} == IC0 and ci.census_strip(B0[1]) == B0[1] and ci.census_strip(C0[1]) == C0[1])
B2, I2 = build([("99309", "20261031")])
check("7f a visit dated BEFORE the day hospice began goes in exactly as with no census", lambda: (lambda b0: B2[1] == b0[0][1] and "census_gv" not in I2 and "mcode713" not in B2[1])((census_off(), build([("99309", "20261031")]), census_on())[1]))
_two = [c_ for c_ in ("99498", "99306", "99308", "99232") if c_ in ci.PCODE][:1]
B3, I3 = build([(_two[0], "20261102"), ("99309", "20261031")]) if _two else (None, {})
check("7g a message with two dates: only the line whose own day the census covers gets GV", lambda: bool(_two) and [m for m, _p in MODS(B3[1])] == ["mcode713", ""] and I3["census_gv"] == [_two[0]], lambda: (_two, B3 and MODS(B3[1]), I3.get("census_gv")))
B4, I4 = build([VIS], pid="pat5003"); B5, I5 = build([VIS], pid="pat777")
check("7h a chart the census shows NOT on hospice, and a chart it does not list: exactly as with no census", lambda: B4[1].replace("pat5003", "pat9") == B0[1] and B5[1].replace("pat777", "pat9") == B0[1] and "census_gv" not in I4 and "census_gv" not in I5)
# the quality line (1123F) of a visit never carries a modifier - with the census as without (the same inputs the feed's own self-test uses to get that line)
def qbuild(on):
    ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh()); ci.QUALITY["verify"] = {"pat9": ("RELEASE", "FLO02")}
    (census_on if on else census_off)()
    c_ = ctx("pat9", [("99309", "10/03/2026")]); c_["plans"] = [("ins1", "car6085", "01/01/2020", "", "1")]
    m_ = msg("n2", [("99309", "20261102")]); m_["dob"] = "1940" + "0215"
    return ci.build(m_, c_)
Q0, QI0 = qbuild(False); Q1, QI1 = qbuild(True)
check("7i a visit that carries the quality line 1123F: GV on the visit line, NO modifier on the quality line - and without GV the requests are the no-census requests, byte for byte",
      lambda: QI1.get("quality_codes") == ["1123F"] and MODS(Q1[1]) == [("mcode713", ci.PCODE["99309"]), ("", ci.QUALITY_PCODE)] and MODS(Q1[2]) == [("mcode713", ci.PCODE["99309"])] and QI1["census_gv"] == ["99309"]
      and (ci.census_strip(Q1[1]), ci.census_strip(Q1[2])) == (Q0[1], Q0[2]) and MODS(Q0[1]) == [("", ci.PCODE["99309"]), ("", ci.QUALITY_PCODE)], lambda: (QI1.get("quality_codes"), MODS(Q1[1]), MODS(Q0[1])))
ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh()); census_on()
for _label, _helper in (("raises", types.SimpleNamespace(gv_due=lambda *a: 1 / 0)), ("answers 'yes' instead of True", types.SimpleNamespace(gv_due=lambda *a: "yes")), ("answers 1", types.SimpleNamespace(gv_due=lambda *a: 1)), ("has no such answer at all", object())):
    ci.CENSUS[0] = _helper; _b, _i = build([VIS])
    check("7j a helper that %s: the line is built exactly as with no census - build() never fails for the census" % _label, lambda: _b[1] == B0[1] and "census_gv" not in _i)
census_on(); ci.CENSUS[2] = "GV was refused earlier in this run"; _b, _i = build([VIS]); ci.CENSUS[2] = ""
check("7k once GV at entry has stopped in a run, no further line gets it", lambda: _b[1] == B0[1] and "census_gv" not in _i)

# ---- 8. loading the census: every way it can fail leaves the import as it was ----------------------------------------------------------
NONE_ = " - every charge goes exactly as without the census; nothing is held for the census"
def loaded(env=None, dirs=None, text=None, rws=HOSPICE, keep_copy=False):
    if not keep_copy and os.path.exists(SNAP): os.remove(SNAP)
    clone(WRAP if text is None else text); census_rows(rws); ci.CENSUS[0] = "stale"; ci.CENSUS[2] = "stale"
    _e = os.environ.get("CENSUS_ADVICE")
    if env is not None: os.environ["CENSUS_ADVICE"] = env
    try: ci.census_load(dirs) if dirs is not None else ci.census_load()
    finally:
        os.environ.pop("CENSUS_ADVICE", None)
        if _e is not None: os.environ["CENSUS_ADVICE"] = _e
    return ci.CENSUS[0], ci.CENSUS[1], ci.CENSUS[2]
L8 = {"off": loaded(env="off"), "OFF": loaded(env=" OFF "), "nowhere": loaded(dirs=[os.path.join(TMP, "empty1"), os.path.join(TMP, "empty2")]), "broken": loaded(text="def census(:\n"), "no_census_fn": loaded(text="x = 1\n"),
      "raises_at_load": loaded(text="raise RuntimeError('at load " + NAME + "')\n"), "census_raises": loaded(text="def census(): raise ValueError('" + NAME + "')\ndef line(c=None, gv=None): return 'x'\n"),
      "down": loaded(rws={"why": DOWN}), "read_raises": loaded(rws={"raise": 1}), "empty": loaded(rws=[]),
      "not_a_dict": loaded(text="def census(): return 'yes'\ndef line(c=None, gv=None): return 'CENSUS: x'\n")}
check("8a CENSUS_ADVICE=off: the census is not loaded at all, and the line says it was switched off", lambda: L8["off"] == L8["OFF"] == (None, "CENSUS: switched off for this run (CENSUS_ADVICE=off)" + NONE_, ""), L8["off"])
check("8b the helper is in neither place: no census, said in fixed words", lambda: L8["nowhere"] == (None, "CENSUS: not read (census_advice.py is neither in the repository clone nor beside the import)" + NONE_, ""), L8["nowhere"])
check("8c a helper that does not even load, has no census, or raises - at load or when asked: no census, the kind of error only (never its words)",
      lambda: [L8[k] for k in ("broken", "no_census_fn", "raises_at_load", "census_raises", "not_a_dict")] == [(None, "CENSUS: not read (%s)" % e + NONE_, "") for e in ("SyntaxError", "AttributeError", "RuntimeError", "ValueError", "AttributeError")] and NAME not in json.dumps(L8), lambda: [L8[k][1] for k in ("broken", "no_census_fn", "raises_at_load", "census_raises", "not_a_dict")])
check("8d the practice database down, a read that raises, an empty view - and no saved copy: no census, with the helper's own line",
      lambda: L8["down"] == (None, NOT_READ % DOWN, "") and L8["read_raises"] == (None, NOT_READ % "the practice database could not be reached (RuntimeError)", "") and L8["empty"] == (None, NOT_READ % "the census view is empty", ""), (L8["down"], L8["read_raises"], L8["empty"]))
for k in L8:
    ci.CENSUS[0], ci.CENSUS[1], ci.CENSUS[2] = L8[k]; _b, _i = build([VIS]); _cc, _ic = build(CCM, fid="h2")
    check("8e ... and after '%s' the import builds the visit and the care-management lines byte for byte as with no census" % k, lambda: (_b, _cc) == (B0, C0) and _i == I0 and _ic == IC0)
os.makedirs(os.path.join(TMP, "beside")); open(os.path.join(TMP, "beside", "census_advice.py"), "w").write("def census(): return {'ok': True}\ndef gv_due(a, b): return False\ndef line(c=None, gv=None): return 'CENSUS: the copy beside the import'\n")
check("8f the repository clone's copy comes first; the copy beside the import is used only when the clone has none",
      lambda: loaded(dirs=[CLONE, os.path.join(TMP, "beside")])[1].startswith("CENSUS: 5 chart(s)") and loaded(dirs=[os.path.join(TMP, "empty1"), os.path.join(TMP, "beside")])[1] == "CENSUS: the copy beside the import")
census_on(); _keep = loaded(rws={"why": DOWN}, keep_copy=True)
check("8g the practice database down but a saved copy of the last read in the workspace: the import still has its census (the copy), and says so",
      lambda: _keep[0] is not None and _keep[1].startswith("CENSUS: 5 chart(s) on the practice census, 4 on hospice (the saved copy of 2026-12-05)") and ("[%s]" % DOWN) in _keep[1] and build([VIS])[1].get("census_gv") == ["99309"], _keep[1:])
check("8h the import's own defaults: the clone at /home/claude/effinger-billing-backend/scripts/helpers first, then the folder the import itself is in - and census_load is called ONCE, by main(), before any visit is built",
      lambda: (lambda s: 'CENSUS_REPO = "/home/claude/effinger-billing-backend/scripts/helpers"' in s and "(CENSUS_REPO, _os.path.dirname(_os.path.abspath(__file__)))" in s and len(re.findall(r"^\s+census_load\(\)", s, re.M)) == 1
               and s.index("\n    census_load()") < s.index("\n    for msg in PARSED:") and "census_load" not in s.split("\ndef build(", 1)[1].split("\ndef main(", 1)[0])(_read(REL_IMPORT)))

# ---- 9. live runs of the import against the stand-in AdvancedMD --------------------------------------------------------------------------
NM = lambda k: "zz census " + k; DOBK = "1900" + "0101"
def P_(fid, k, lines): return {"pid": fid, "name": NM(k), "dob": DOBK, "file": "f", "FT1": [{"cpt": c_, "dos": d_, "dx": "I10", "units": "1"} for c_, d_ in lines]}
for k, pid in (("h1", "pat5001"), ("h2", "pat5002"), ("p1", "pat5003"), ("h3", "pat5004")): ci.MATCH[NM(k).upper().strip() + "|" + DOBK] = {"resolved": pid}
BATCH = [P_("h1", "h1", [VIS]), P_("p1", "p1", [VIS]), P_("h2", "h2", CCM), P_("h3", "h3", [VIS])]      # two hospice charts with a visit, one with care management, one chart not on hospice
REGP = os.path.join(FEED, "registers", "feed_import_SELFTEST.json")
def run(parsed=BATCH, argv=("--all",), census=HOSPICE, text=None, env=None, keep_copy=False, **echo):
    """one start of the import's main(): a fresh stand-in chart history, the census this start will read, the stand-in AdvancedMD's mood - and what came of it"""
    if not keep_copy and os.path.exists(SNAP): os.remove(SNAP)
    clone(WRAP if text is None else text); census_rows(census); CHART.clear(); CHART.update({"5001": [("99309", "10/03/2026")], "5002": [], "5003": [("99309", "10/03/2026")], "5004": [("99309", "10/03/2026")]})
    ci.PARSED[:] = parsed; POSTS.clear(); REFUSED.clear(); ECHO.update(ECHO0); ECHO.update(echo); ci._ctx.clear(); ci.BATCH_NF.clear(); ci.BATCH_NF_ERR[0] = ""; ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh())
    buf = io.StringIO(); _argv = sys.argv[:]; sys.argv = ["claimocity_import.py"] + list(argv); err = ""
    if env is not None: os.environ["CENSUS_ADVICE"] = env
    try:
        with contextlib.redirect_stdout(buf): ci.main()
    except BaseException as e: err = "%s: %s" % (type(e).__name__, e)
    finally: sys.argv = _argv; ECHO.update(ECHO0); os.environ.pop("CENSUS_ADVICE", None)
    reg = json.load(open(REGP)) if os.path.exists(REGP) else None
    if reg is not None: os.remove(REGP)
    return {"out": buf.getvalue(), "reg": reg, "err": err, "charges": [b for b in POSTS if 'action="updvisitwithnewcharges"' in b], "posts": list(POSTS), "stop": ci.CENSUS[2]}
def norm(bodies): return [re.sub(r"vst\d+", "vstN", b) for b in bodies]      # visit numbers never repeat between starts
def rows_of(r, key="created"): return {(x["pid"], tuple((x.get("info") or x)["cpts"])): x for x in (r["reg"] or {}).get(key, [])}
def cline(r): return [l for l in r["out"].splitlines() if l.startswith("CENSUS:")]
KEYS = [("pat5001", ("99309",)), ("pat5003", ("99309",)), ("pat5002", ("99487", "99489")), ("pat5004", ("99309",))]
NOKEYS = lambda x: {k: v for k, v in x.items() if not k.startswith("census_") and k not in ("at", "visit", "charges")}

R0 = run(env="off")
check("9a (the ground) the run with the census switched off: four visits entered, none failed, one request per visit, no modifier but the add-on's 25 - and the line says the census was switched off",
      lambda: R0["err"] == "" and sorted(rows_of(R0)) == sorted(KEYS) and R0["reg"]["failed"] == [] and len(R0["charges"]) == 4 and "mcode713" not in "".join(R0["posts"]) and cline(R0) == ["CENSUS: switched off for this run (CENSUS_ADVICE=off)" + NONE_]
      and R0["reg"]["census"] == {"line": cline(R0)[0], "gv_visits": 0, "gv_charts": 0}, lambda: (R0["err"], sorted(rows_of(R0)), cline(R0), R0["out"][-600:]))
R1 = run()
check("9b with the census: the same four visits entered, none failed, still ONE request per visit - the three visits of charts on hospice carry GV, the chart not on hospice does not",
      lambda: R1["err"] == "" and sorted(rows_of(R1)) == sorted(KEYS) and R1["reg"]["failed"] == [] and len(R1["charges"]) == 4 and [rows_of(R1)[k].get("census_gv") for k in KEYS] == [["99309"], None, ["99487", "99489"], ["99309"]]
      and [[m for m, _p in MODS(b)] for b in R1["charges"]] == [["mcode713"], [""], ["mcode713", "mcode7 mcode713"], ["mcode713"]], lambda: (R1["err"], [rows_of(R1).get(k, {}).get("census_gv") for k in KEYS], [[m for m, _p in MODS(b)] for b in R1["charges"]], R1["out"][-500:]))
check("9c GV is the only difference to the run without the census: every other request is the same byte for byte, the hospice requests are the same once GV is taken out, and every row is the same but for census_gv",
      lambda: norm([ci.census_strip(b) for b in R1["charges"]]) == norm(R0["charges"]) and norm([b for b in R1["posts"] if "updvisitwithnewcharges" not in b]) == norm([b for b in R0["posts"] if "updvisitwithnewcharges" not in b])
      and R1["charges"][1] != "" and norm([R1["charges"][1]]) == norm([R0["charges"][1]]) and [NOKEYS(rows_of(R1)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS])
L1 = cline(R1)
check("9d the run prints ONE line that starts 'CENSUS:' - counts only - above the two QUALITY lines; its register keeps it with the two counts, and the DONE line counts the visits",
      lambda: L1 == ["CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database) - GV at entry: 3 visit(s) on 3 chart(s) - a visit entered for a chart on hospice carries GV; nothing is held for the census"]
      and R1["reg"]["census"] == {"line": L1[0], "gv_visits": 3, "gv_charts": 3} and (lambda o: o.index(L1[0]) + 1 == next(i for i, l in enumerate(o) if l.startswith("QUALITY 1123F")) and o[-1].startswith("DONE ") and ("'%s': 3" % ci.CENSUS_COUNT) in o[-1])(R1["out"].strip().splitlines())
      and not re.search(r"500\d", L1[0]), lambda: (L1, R1["reg"].get("census"), R1["out"].strip().splitlines()[-6:]))
check("9e the saved copy of that read is in the workspace's patient_db/ - nothing of the census is in the import's register but the codes that got GV and the counts",
      lambda: os.path.exists(SNAP) and sorted(json.load(open(SNAP))["charts"]) == ["5001", "5002", "5004", "9"] and "hospice_since" not in json.dumps(R1["reg"]) and "2026-11-01" not in json.dumps(R1["reg"]))
R2 = run(refuse_gv=True)
check("9f AdvancedMD REFUSES every request that carries GV: all four visits are entered all the same, none failed - the first hospice visit went twice (with GV, then without), every later one once, without GV",
      lambda: R2["err"] == "" and sorted(rows_of(R2)) == sorted(KEYS) and R2["reg"]["failed"] == [] and [("mcode713" in b) for b in R2["charges"]] == [True, False, False, False, False] and len(R2["charges"]) == 5, lambda: (R2["err"], sorted(rows_of(R2)), [("mcode713" in b) for b in R2["charges"]], R2["reg"]["failed"], R2["out"][-700:]))
check("9g ... the request that went in is the no-census request, byte for byte - for the visit that was sent again and for every visit after it",
      lambda: norm(R2["charges"][1:]) == norm(R0["charges"]) and re.search(r'<visit id="(vst\d+)"', R2["charges"][0]).group(1) == re.search(r'<visit id="(vst\d+)"', R2["charges"][1]).group(1))
check("9h ... the rows say what happened: no census_gv anywhere; the visit sent again carries census_gv_tried (the codes) and census_gv_refused (AdvancedMD's words); the visits after it carry nothing of the census",
      lambda: not any("census_gv" in x for x in rows_of(R2).values()) and rows_of(R2)[KEYS[0]].get("census_gv_tried") == ["99309"] and rows_of(R2)[KEYS[0]].get("census_gv_refused", "").startswith("<r><Fault>the modifier is not accepted")
      and not any(k.startswith("census_") for kk in KEYS[1:] for k in rows_of(R2)[kk]) and [NOKEYS(rows_of(R2)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS])
L2 = cline(R2)
check("9i ... and the line says it, for William: GV at entry on 0 visits, STOPPED IN THIS RUN, one visit sent again - the DONE line counts the refusal; a hospice denial is answered by GV + rebill",
      lambda: len(L2) == 1 and L2[0].startswith("CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database) - GV at entry: 0 visit(s) on 0 chart(s) - a visit entered for a chart on hospice carries GV; nothing is held for the census - GV AT ENTRY STOPPED IN THIS RUN: AdvancedMD refused a visit that carried GV and took it without (1 visit(s) sent again or left without GV; a hospice denial is answered by GV + rebill, 9/20/2026) - for William")
      and R2["reg"]["census"]["gv_visits"] == 0 and ("'%s': 1" % ci.CENSUS_REFUSED) in R2["out"].strip().splitlines()[-1] and "CENSUS GV REFUSED pat5001 12/02/2026" in R2["out"] and R2["stop"] != "", lambda: (L2, R2["out"].strip().splitlines()[-1][:300]))
R3 = run(refuse_all=True); R3o = run(refuse_all=True, env="off")
check("9j AdvancedMD refuses EVERY request (GV is not the cause): each visit ends exactly as it ends with no census - the same failed rows with the same words, nothing entered - after ONE more try without GV for the hospice visits",
      lambda: R3["err"] == "" and R3["reg"]["created"] == [] and sorted(rows_of(R3, "failed")) == sorted(rows_of(R3o, "failed")) == sorted(KEYS) and [rows_of(R3, "failed")[k]["err"] for k in KEYS] == [rows_of(R3o, "failed")[k]["err"] for k in KEYS]
      and [("mcode713" in b) for b in R3["charges"]] == [True, False, False, True, False, True, False] and len(R3o["charges"]) == 4 and norm([b for b in R3["charges"] if "mcode713" not in b]) == norm(R3o["charges"]),
      lambda: (R3["err"], sorted(rows_of(R3, "failed")), [("mcode713" in b) for b in R3["charges"]], len(R3o["charges"])))
check("9k ... GV was not the cause, so the census stays on for the other visits (each is tried with GV first), the failed rows say GV was tried, and the DONE line counts three such visits",
      lambda: R3["stop"] == "" and "GV AT ENTRY STOPPED" not in cline(R3)[0] and [rows_of(R3, "failed")[k]["info"].get("census_gv_tried") for k in KEYS] == [["99309"], None, ["99487", "99489"], ["99309"]]
      and not any("census_gv" in rows_of(R3, "failed")[k]["info"] for k in KEYS) and ("'%s': 3" % ci.CENSUS_NOT_CAUSE) in R3["out"].strip().splitlines()[-1], lambda: (R3["stop"], cline(R3), R3["out"].strip().splitlines()[-1][:400]))
R4 = run(refuse_gv=True, partial=True)
check("9l refused with GV while the chart already SHOWS a line of the visit: it is NOT sent a second time (a second send could double it) - one request, a failed row as for any such visit - and no further line gets GV in the run",
      lambda: R4["err"] == "" and sorted(rows_of(R4, "failed")) == [KEYS[0]] and sorted(rows_of(R4)) == sorted(KEYS[1:]) and [("mcode713" in b) for b in R4["charges"]] == [True, False, False, False]
      and rows_of(R4, "failed")[KEYS[0]]["info"].get("census_gv_tried") == ["99309"] and ("'%s': 1" % ci.CENSUS_UNSHOWN) in R4["out"].strip().splitlines()[-1] and "GV AT ENTRY STOPPED IN THIS RUN: a visit that carried GV was refused and the chart could not be shown free of it" in cline(R4)[0],
      lambda: (R4["err"], sorted(rows_of(R4, "failed")), [("mcode713" in b) for b in R4["charges"]], cline(R4)))
R5 = run(refuse_gv=True, raise_second=True)
check("9m the second send (without GV) ends in a time-out: handled like an error of the first send - that visit is a failed row with the error, and the run goes on: every later visit is entered, without GV",
      lambda: R5["err"] == "" and sorted(rows_of(R5)) == sorted(KEYS[1:]) and len(R5["reg"]["failed"]) == 1 and R5["reg"]["failed"][0]["pid"] == "pat5001" and "read timed out" in R5["reg"]["failed"][0]["err"] and "ERR pat5001" in R5["out"]
      and [("mcode713" in b) for b in R5["charges"]] == [True, False, False, False, False] and norm(R5["charges"][2:]) == norm(R0["charges"][1:]), lambda: (R5["err"], sorted(rows_of(R5)), R5["reg"]["failed"], [("mcode713" in b) for b in R5["charges"]]))
check("9m ... and the line says that GV at entry stopped, with the reason and the one visit, for William; the DONE line counts it",
      lambda: cline(R5)[0].endswith(" - GV AT ENTRY STOPPED IN THIS RUN: a visit that carried GV was refused and ended in an error when it was sent again without GV (1 visit(s) sent again or left without GV; a hospice denial is answered by GV + rebill, 9/20/2026) - for William")
      and ("'%s': 1" % ci.CENSUS_SECOND_ERR) in R5["out"].strip().splitlines()[-1] and R5["stop"] != "", lambda: (cline(R5), R5["out"].strip().splitlines()[-1][:300]))
for _label, _kw, _want in (("the practice database cannot be reached and there is no saved copy", {"census": {"why": DOWN}}, NOT_READ % DOWN), ("the census view is empty", {"census": []}, NOT_READ % "the census view is empty"),
                           ("the helper does not load", {"text": "def census(:\n"}, "CENSUS: not read (SyntaxError)" + NONE_), ("the helper raises when asked", {"text": "def census(): raise KeyError('x')\n"}, "CENSUS: not read (KeyError)" + NONE_),
                           ("the census lists none of the batch's charts", {"census": [{"chart_id": "pat9", "hospice": True, "hospice_since": "2026-11-01"}]}, "CENSUS: 1 chart(s) on the practice census, 1 on hospice (the practice database) - GV at entry: 0 visit(s) on 0 chart(s) - a visit entered for a chart on hospice carries GV; nothing is held for the census"),
                           ("hospice began after every visit of the batch", {"census": [dict(x, hospice_since="2026-12-04") for x in HOSPICE]}, None)):
    _r = run(**_kw)
    check("9n %s: the run is the run without the census - the same requests byte for byte, the same four visits entered, none failed - and the line says why" % _label,
          lambda: _r["err"] == "" and norm(_r["posts"]) == norm(R0["posts"]) and sorted(rows_of(_r)) == sorted(KEYS) and _r["reg"]["failed"] == [] and [NOKEYS(rows_of(_r)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS]
          and not any(k.startswith("census_") for x in rows_of(_r).values() for k in x) and len(cline(_r)) == 1 and (_want is None or cline(_r)[0] == _want) and _r["reg"]["census"]["gv_visits"] == 0, lambda: (_r["err"], cline(_r), len(_r["posts"]), len(R0["posts"])))
R6 = run(); R7 = run(census={"why": DOWN}, keep_copy=True)
check("9o the practice database down in the NEXT start, the copy of the last read in the workspace: the visits of the hospice charts still go in with GV, and the line names the copy",
      lambda: R7["err"] == "" and [rows_of(R7)[k].get("census_gv") for k in KEYS] == [["99309"], None, ["99487", "99489"], ["99309"]] and cline(R7)[0].startswith("CENSUS: 5 chart(s) on the practice census, 4 on hospice (the saved copy of 2026-12-05) [%s] - GV at entry: 3 visit(s) on 3 chart(s)" % DOWN), lambda: (R7["err"], cline(R7)))
R8 = run(argv=("--dry",))
check("9p a dry run sends no visit and writes no register - and its line counts what a live run would enter with GV",
      lambda: R8["err"] == "" and R8["reg"] is None and not any("addvisit" in b or "updvisitwithnewcharges" in b for b in R8["posts"]) and R8["out"].count("\nDRY ") + R8["out"].startswith("DRY ") == 4 and cline(R8) == [L1[0]], lambda: (R8["err"], cline(R8), R8["out"][-400:]))
ALL9 = [R0, R1, R2, R3, R3o, R4, R5, R6, R7, R8]      # ten starts
check("9q in every one of these starts the import ended by itself (no start raised), printed exactly ONE census line, and that line ends in the words that nothing is held - or names why GV stopped, for William",
      lambda: all(r["err"] == "" and len(cline(r)) == 1 and ("nothing is held for the census" in cline(r)[0]) for r in ALL9) and all(cline(r)[0].endswith("nothing is held for the census") or cline(r)[0].endswith(" - for William") for r in ALL9))
check("9r the name the stand-in AdvancedMD put into its refusals is in no line a run printed for the census (the row keeps AdvancedMD's own words, as the rows of every refused line do)",
      lambda: not any(NAME in l for r in ALL9 for l in cline(r)) and not any(NAME in json.dumps((r["reg"] or {}).get("census")) for r in ALL9))

# ---- 10. the feed digest prints the import's line from its register -------------------------------------------------------------------------
RSRC = _read(REL_REPORT); _i = RSRC.index('try:\n    _cx = reg.get("census")'); BLOCK = RSRC[_i:RSRC.index("\n# place of service in the nursing buildings", _i)]
def digest(reg):
    body, top = [], []
    exec(compile(BLOCK, "census block of claimocity_report.py", "exec"), {"reg": reg, "re": re, "L": body.append, "_T": lambda s_: top.append(s_)})
    return body, top
check("10a the digest prints the register's census line as one body line, word for word - for every line the runs above made",
      lambda: all(digest(r["reg"]) [0] == ["- " + cline(r)[0]] for r in ALL9 if r["reg"]) and digest(R1["reg"]) == (["- " + L1[0]], []), lambda: [digest(r["reg"]) for r in ALL9 if r["reg"]][:2])
check("10b ... and when GV at entry stopped in the run, that part also stands at the TOP OF THE REPORT, for William - for each of the three ways it can stop",
      lambda: digest(R2["reg"])[1] == ["The practice census - " + L2[0][L2[0].index("GV AT ENTRY STOPPED IN THIS RUN"):]] and digest(R4["reg"])[1][0].startswith("The practice census - GV AT ENTRY STOPPED IN THIS RUN: a visit that carried GV was refused and the chart could not be shown free of it")
      and digest(R5["reg"])[1][0].startswith("The practice census - GV AT ENTRY STOPPED IN THIS RUN: a visit that carried GV was refused and ended in an error when it was sent again without GV")
      and [bool(digest(r["reg"])[1]) for r in (R0, R1, R3, R6, R7)] == [False] * 5)
check("10c a register from before 12/5/2026 (no census key), a key that is no table, a line that is no text: nothing is printed and nothing raises",
      lambda: [digest(x) for x in ({}, {"census": None}, {"census": "x"}, {"census": {}}, {"census": {"line": 5}}, {"census": {"line": None}}, {"census": []})] == [([], [])] * 7)
check("10d a line of another shape is not printed: one that does not start 'CENSUS: ', one with a line break, a tag, a quote or an address sign in it, one longer than the cut",
      lambda: [digest({"census": {"line": x}}) for x in ("census: x", "CENSUS:x", "X CENSUS: y", "CENSUS: a\nb", "CENSUS: <b>", 'CENSUS: "x"', "CENSUS: a@b", "CENSUS: a|b", "CENSUS: " + "x" * 900, "CENSUS: ")] == [([], [])] * 10)
check("10e with a register that is not a table the digest gets ONE fixed line and goes on - the line says that nothing is held", lambda: digest(None) == (["- CENSUS: the practice census's line could not be built - read census in the import register; nothing is held for the census."], []))

# ---- 11. the texts the scheduled runs read: the census is read, never waited for ------------------------------------------------------------
WORDS = ('"all billing runs should check in with this current practice census database when billing for example to know if they are on hospice they will need a gv modifier added, '
         'i dont want anything in this to hold up billing codes though"')
CMD = "`cd /home/claude/effinger-billing-backend && python3 scripts/helpers/census_advice.py refresh`"
T = {k: _read("nightly/live/%s.txt" % k) for k in ("columns", "billing_button", "cascade", "feed_daily")}; STEP = _read("nightly/claimocity_feed_step.md"); RULES = _read("practices/ehpa/rules.md")
def para(text, start="PRACTICE CENSUS - READ, NEVER WAITED FOR"): return next((l for l in text.split("\n") if l.startswith(start)), "")
check("11a the six-hourly run and the Billing Button carry the SAME paragraph, a line of its own between the FEED paragraph and 'WORK EVERY RUN' - William's words, the ONE read-only command, its line into the report",
      lambda: para(T["columns"]) != "" and para(T["columns"]) == para(T["billing_button"]) and all(T[k].count("PRACTICE CENSUS - READ, NEVER WAITED FOR") == 1 and ("\n\n" + para(T[k]) + "\n\nWORK EVERY RUN, in order - ") in T[k] for k in ("columns", "billing_button"))
      and WORDS in para(T["columns"]) and CMD in para(T["columns"]) and "Its ONE line (it starts 'CENSUS:') goes into the report and the digest word for word" in para(T["columns"]))
check("11b ... and it says in so many words that nothing is held: no charge held, skipped, delayed, voided, kept in Charge Review or put on a card; no waiting for a GV/GW decision; a helper that fails is one report line",
      lambda: all(s in para(T["columns"]) for s in ("WHAT IT NEVER DOES: no charge is held, skipped, delayed, voided, kept in Charge Review or put on a card because of the census, and nobody waits for a GV/GW decision",
              "every charge goes exactly as it would without the census", "a hospice denial is answered by GV + rebill as before", "The helper missing or failing = one report line ('CENSUS: not read this run - nothing is held for the census') and go on.")))
check("11c the nightly cascade carries its own paragraph before STEP 1 - the same words of William, the same command, 'It NEVER holds'",
      lambda: T["cascade"].count("PRACTICE CENSUS - READ, NEVER WAITED FOR") == 1 and ("\n\n" + para(T["cascade"]) + "\n\nSTEP 1 - Pre-claim check:") in T["cascade"] and WORDS in para(T["cascade"]) and CMD in para(T["cascade"])
      and "It NEVER holds: no claim is held, skipped, delayed, voided or put on a card because of the census, and nobody waits for a GV/GW decision" in para(T["cascade"]) and "= one report line and go on." in para(T["cascade"]))
check("11d the feed's daily text says it in STANDING FLAGS (its last line) and names the import's line among what the digest carries",
      lambda: (lambda last: last.startswith("STANDING FLAGS: ") and ("THE PRACTICE CENSUS IS READ, NEVER WAITED FOR (William 12/5/2026: " + WORDS + ")") in last and "Nothing is held, skipped, delayed or voided because of the census" in last
               and "`grep -h '^CENSUS' logs/claimocity_<stamp>_*.log`" in last)(T["feed_daily"].rstrip("\n").split("\n")[-1]) and "the import's 'CENSUS:' line word for word (the practice census, 12/5/2026 - STANDING FLAGS)" in T["feed_daily"])
check("11e the feed runbook says the same in its charge-entry sentence and in its report step",
      lambda: ("modifier GV on the lines of a visit whose chart the practice census shows on hospice on the date of service (William 12/5/2026: " + WORDS) in STEP and "holds nothing for it: no census, a chart it does not list, a refused GV = the visit goes in exactly as before; the register row says census_gv" in STEP
      and "A line that starts 'CENSUS:' in the import's log (12/5/2026, the practice census - `grep -h '^CENSUS' logs/claimocity_<stamp>_*.log`; the feed digest carries it too) goes into the report word for word" in STEP and "nothing is ever held for the census" in STEP)
check("11f the one-patient hospice hold that stood in the standing flags of two prompts is gone - no live text tells a run to hold a hospice patient for a GV/GW direction any more",
      lambda: not any(re.search(r"do not bill without William's GV/GW direction|is on hospice - do not bill", t) for t in list(T.values()) + [STEP])
      and all(("STANDING FLAGS: a patient on hospice is billed with modifier GV and is never held for a GV/GW decision (rules.md 9/20/2026 and 12/5/2026 - the PRACTICE CENSUS paragraph; the one-patient hospice hold that stood here is superseded); never send hospitalizationto;") in T[k] for k in ("columns", "billing_button")))
check("11g no live text names a verdict of the gate that was not merged (a HOLD for the census, 'never release or create')",
      lambda: not any(re.search(r"HOLD_CCM|HOLD_HOSPICE|HOLD_REMOVED|NO_CCM_HOSPICE|census_gate", t) for t in list(T.values()) + [STEP, _read(REL_IMPORT), SRC]))
LAST_RULE = RULES.rstrip("\n").split("\n")[-1]
check("11h the standing rule is the newest line of rules.md: William's words, GV at entry, never a hold, and what follows a denial as before",
      lambda: LAST_RULE.startswith("- (12/5/2026, William in chat, STANDING for every billing task, the charge feed and all billing operations) THE PRACTICE CENSUS IS READ, NEVER WAITED FOR: " + WORDS + ".")
      and all(s in LAST_RULE for s in ("goes in with modifier GV (mcode713)", "The census NEVER holds, skips, delays or voids a charge and never asks William for a GV/GW decision", "a hospice denial is then answered by GV + rebill (9/20/2026)", "written off (10/15/2026)", "scripts/helpers/census_advice.py")))
check("11i every text names the command the same way, the helper it names is in scripts/helpers, and the texts name no option the helper does not have",
      lambda: all(CMD in T[k] for k in ("columns", "billing_button", "cascade")) and os.path.isfile(HELPER) and not re.search(r"census_advice\.py[^`\n]{0,40}--", "".join(T.values()) + STEP))
MIR = _read("tools/mirror/mirror.py")
check("11j the mirror never lets an older workspace copy go back over the census versions: each of the three helpers has a sentence only its census version carries",
      lambda: all(('"%s": %s' % (n, json.dumps(m) if "'" in m else "'%s'" % m)) in MIR or ('"%s": "%s"' % (n, m)) in MIR for n, m in (("claimocity_report.py", "GV AT ENTRY STOPPED IN THIS RUN"),))
      and '"claimocity_import.py": \'CENSUS_HELPER = "census_advice.py"\'' in MIR and '"census_advice.py": \'CENSUS_ADVICE_VERSION = "%s"\'' % CA.CENSUS_ADVICE_VERSION in MIR
      and 'CENSUS_HELPER = "census_advice.py"' in _read(REL_IMPORT) and "GV AT ENTRY STOPPED IN THIS RUN" in RSRC and ('CENSUS_ADVICE_VERSION = "%s"' % CA.CENSUS_ADVICE_VERSION) in SRC)

# ---- 12. privacy and the checkout ------------------------------------------------------------------------------------------------------------
GATE = types.ModuleType("phi_gate_under_test"); GATE.__file__ = os.path.join(ROOT, "tools", "mirror", "phi_gate.py")
exec(compile(_read("tools/mirror/phi_gate.py"), GATE.__file__, "exec"), GATE.__dict__)      # the gate's text transform only: pure, no file, no network
for rel in (REL_HELPER, "tools/selftest/test_census_advice.py"):
    check("12a the privacy gate leaves %s exactly as it is (nothing in it reads as a patient's name, date or number)" % rel,
          lambda rel=rel: GATE.redact(_read(rel), {}, code=True) == _read(rel), lambda rel=rel: [(a, b) for a, b in zip(_read(rel).splitlines(), GATE.redact(_read(rel), {}, code=True).splitlines()) if a != b][:2])
PRINTED = [LINE, L1[0], L2[0], cline(R4)[0], cline(R7)[0], M6["gv"][1], M6["asis"][1], M6b["down"][1], json.dumps(SNAP1)] + [json.dumps(r["reg"]["census"]) for r in ALL9 if r["reg"]]
check("12b ... and every census line a run printed here, the saved copy and the register's census entry", lambda: [s[:120] for s in PRINTED if GATE.redact(s, {}, code=False) != s] == [], lambda: [s[:160] for s in PRINTED if GATE.redact(s, {}, code=False) != s][:3])
os.chdir(ROOT)
check("nothing was written in the checkout", lambda: _git() == BEFORE, lambda: (_git(), BEFORE))
print("test_census_advice: %d checks, %d failed%s" % (N[0], len(FAILS), (" - " + "; ".join(FAILS))[:600] if FAILS else ""))
sys.exit(1 if FAILS else 0)
