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
#       saved copy while that copy is no older than 14 days) to the day it ended, and never for a day after the day the census was
#       read; a chart no longer on hospice still gets GV for a visit inside the period the census gives; a placeholder day (1900) is
#       no day;
#     - the feed import puts mcode713 on the visit lines of such a visit and never on the quality lines; a visit with a
#       care-management code gets none (the 10/15/2026 rule would write such a claim off at its first denial), a visit with a reporting
#       line gets it only once GV at entry is PROVEN; the first visit entered with GV is read back, and AdvancedMD showing GV on its
#       charge is the proof the later runs read from the register's counts; the run prints ONE line that starts 'CENSUS: ' with counts
#       and days only, keeps it in its register with the batch's counts, and the feed digest prints it. NO register row names the census;
#   NOTHING IS HELD FOR IT
#     - every way the read can fail (no connection string, the view not made yet, an HTTP error, an answer that is not JSON, an empty
#       view, an answer too long, a time-out, a read that never answers, a helper that is missing or broken, the switch
#       CENSUS_ADVICE=off) ends in the same place: the import sends, byte for byte, the requests it sends with no census, enters every
#       visit, and the line says why; the helper never raises and every command ends with exit code 0 - also when its line cannot be
#       written; the connection string and the server's own text are in no message;
#     - the saved copy answers for 14 days when the database cannot be reached - for dates of service up to its own day - and not a
#       day longer;
#     - a visit AdvancedMD refuses WITH GV goes in WITHOUT it in the same run (the second request is the no-census request, byte for
#       byte) and no further visit gets GV in that run; a visit refused with and without GV ends exactly as a refused visit ends with no
#       census, and after two of them no further visit gets GV; AdvancedMD taking a visit but dropping the modifier stops GV at entry
#       too; while GV at entry is not proven, such a batch pauses it for 30 days;
#     - THE ONE CASE IN WHICH A VISIT IS NOT ENTERED BECAUSE GV WAS ON IT is said by the line itself: AdvancedMD refused it with GV and
#       the chart then shows part of it or cannot be read (six reads; an answer that is a Fault is NOT a read of the chart - it never
#       leads to a second send), or the second send ends in an error. The line then says NOT ENTERED and does NOT say that nothing is
#       held, and the digest puts it at the top;
#     - the helper has two answers only ('GV' and 'as it is'), talks to nobody but the practice database, and the texts the scheduled
#       runs read say what the code does - the one-patient hospice hold that stood in two prompts is gone.
# Run: python3 tools/selftest/test_census_advice.py   (exit 1 on any failure; the last line says how many checks ran and how many failed)
import os, sys, io, re, ast, glob, json, time, types, shutil, atexit, tempfile, datetime, contextlib, subprocess, importlib.util, urllib.error
import xml.etree.ElementTree as ET
sys.dont_write_bytecode = True; os.environ["PYTHONDONTWRITEBYTECODE"] = "1"      # loading the helpers from the checkout writes nothing into it (no __pycache__) - here and in the programs this test starts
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
GIT_ENV = dict(os.environ)      # git is asked with the environment this test was started with (the HOME set further down is a throwaway folder: git may refuse a checkout it does not know there)
def _git():
    r = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--ignored"], capture_output=True, text=True, env=GIT_ENV)      # --ignored: a file git ignores (a __pycache__) is a file written into the checkout too
    return r.stdout if r.returncode == 0 else "git status failed: %s" % r.stderr.strip()[:200]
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
check("1b hospice with a start day: no GV the day before, GV on the day and on every day up to the day the census was read - never for a day after it (nobody has looked at that day yet)",
      lambda: [G(1, x) for x in ("11/19/2026", "11/20/2026", "12/05/2026", "12/06/2026", "01/15/2027")] == [False, True, True, False, False])
check("1c hospice with NO start day on the census: GV only from the first day this helper saw the chart on hospice (today) - a visit dated before it goes as it is",
      lambda: [G(2, x) for x in ("11/01/2026", "12/04/2026", "12/05/2026", "12/06/2026")] == [False, False, True, False])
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
check("1l a placeholder day (1900-01-01) is NO day: as a start day the chart counts as on hospice with no start day (GV from the first day seen, not from 1900); as an end day it closes nothing; as the census's own day it is not printed",
      lambda: (lambda c2: (c2["nostart"], [CA.gv_due(C_(1), x, c2) for x in ("11/20/2026", "12/04/2026", "12/05/2026")], c2["as_of"], "1900" in CA.line(c2)) == (2, [False, False, True], None, False))(read(rows(r1={"hospice_since": "1900-01-01", "hospice_until": "01/01/1900", "as_of": "1900-01-01"})))
      and (lambda c3: CA.gv_due(C_(3), "10/15/2026", c3) is False and "40003" not in c3["charts"])(read(rows(r3={"hospice_since": "1900-01-01"}))))
os.remove(SNAP); c = read(rows())

# ---- 2. the ONE line and the saved copy: counts only ------------------------------------------------------------------------------------
LINE = CA.line(c)
check("2a the line: counts, the source and the census's own day - and it ends with the words that nothing is held",
      lambda: LINE == "CENSUS: 5 chart(s) on the practice census, 3 on hospice (the practice database, census as of 2026-12-04) [1 on hospice with no start day on the census: GV from the first day the billing runs saw each on hospice] "
                      "[2 row(s) without a chart id passed over] - nothing is held for the census", LINE)
check("2b the line with what the caller's run did, in the caller's words - and when the caller says a visit was NOT entered (held), the line does not end with the words that nothing is held",
      lambda: CA.line(c, did="GV at entry in this run: 2 visit(s)") == LINE[:-len(" - nothing is held for the census")] + " - GV at entry in this run: 2 visit(s) - nothing is held for the census"
      and CA.line(c, did="x", held=True) == LINE[:-len(" - nothing is held for the census")] + " - x" and "nothing is held" not in CA.line(c, held=True), lambda: (CA.line(c, did="x"), CA.line(c, did="x", held=True)))
check("2c the line names no chart, no person, no building and no hospice day", lambda: not re.search(r"4000\d|2026-11-20|2026-10|11/20|12/01", LINE) and NAME not in LINE and BUILDING not in LINE and "pat" not in LINE.replace("patient", ""))
SNAP1 = json.load(open(SNAP))
check("2d the saved copy is in the workspace's patient_db/ and holds only the charts with a hospice answer or period: chart ids, the answer, its two days and the first day seen",
      lambda: sorted(SNAP1) == ["as_of", "charts", "hospice", "read_on", "schema", "total", "view"] and SNAP1["read_on"] == "2026-12-05" and (SNAP1["total"], SNAP1["hospice"]) == (5, 3)
      and SNAP1["charts"] == {"40001": [[True, "2026-11-20", None, None]], "40002": [[True, None, None, "2026-12-05"]], "40003": [[False, "2026-10-01", "2026-10-31", None]], "40005": [[True, "2026-12-01", None, None]]}, SNAP1)
check("2e ... no name, no building and no other column of a census row is in the saved copy; nothing else was written in the workspace",
      lambda: NAME not in open(SNAP).read() and BUILDING not in open(SNAP).read() and "40004" not in open(SNAP).read() and sorted(os.listdir(WS)) == ["patient_db"] and os.listdir(os.path.join(WS, "patient_db")) == ["census_snapshot.json"])
check("2f patient_db/ is never in git (the saved copy cannot reach the repository)", lambda: subprocess.run(["git", "-C", ROOT, "check-ignore", "-q", "patient_db/census_snapshot.json"], env=GIT_ENV).returncode == 0)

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
DAY[0] = D("2026-12-19"); c = read(rows())
check("3e the first day seen is carried while the saved copy is no older than 14 days: a copy of exactly 14 days ago still carries it",
      lambda: [G(2, "12/04/2026"), G(2, "12/05/2026"), G(2, "12/19/2026")] == [False, True, True] and json.load(open(SNAP))["charts"]["40002"] == [[True, None, None, "2026-12-05"]])
DAY[0] = D("2026-12-05"); os.remove(SNAP); c = read(rows()); DAY[0] = D("2026-12-20"); c = read(rows())
check("3f ... a copy of 15 days ago carries nothing (nobody looked in between - a workspace brought back from an old state): the first day seen is today",
      lambda: [G(2, "12/05/2026"), G(2, "12/19/2026"), G(2, "12/20/2026")] == [False, False, True] and json.load(open(SNAP))["charts"]["40002"] == [[True, None, None, "2026-12-20"]])
DAY[0] = D("2026-12-05"); os.remove(SNAP); c = read(rows())

# ---- 4. no census: every way the read can fail ends in 'as it is' -------------------------------------------------------------------------
DOWN = "the practice database could not be reached (TimeoutError)"
c2 = read(None, DOWN)
check("4a the database cannot be reached, a saved copy of today is there: the copy answers, with the same answers, and the line says which copy and why",
      lambda: c2["ok"] is True and c2["source"] == "the saved copy" and [CA.gv_due(C_(n), x, c2) for n, x in ((1, "11/20/2026"), (2, "12/04/2026"), (2, "12/05/2026"), (3, "10/15/2026"), (4, "12/05/2026"))] == [True, False, True, True, False]
      and CA.line(c2).startswith("CENSUS: 5 chart(s) on the practice census, 3 on hospice (the saved copy of 2026-12-05, census as of 2026-12-04) [the copy answers for dates of service up to its own day] [1 on hospice with no start day") and ("[%s]" % DOWN) in CA.line(c2), lambda: CA.line(c2))
check("4b ... reading from the copy writes nothing: the copy keeps the day it was read", lambda: json.load(open(SNAP))["read_on"] == "2026-12-05")
DAY[0] = D("2026-12-19"); c2 = read(None, DOWN)
check("4c fourteen days later the copy still answers - for dates of service up to the day IT was read, never for a later day (nobody looked at the census on those days)",
      lambda: c2["ok"] is True and c2["source"] == "the saved copy" and [CA.gv_due(C_(1), x, c2) for x in ("11/20/2026", "12/05/2026", "12/06/2026", "12/18/2026", "12/19/2026")] == [True, True, False, False, False])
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
os.remove(SNAP); os.mkdir(SNAP); c2 = read(None, DOWN)
check("4f2 a FOLDER where the saved copy would be (or anything else that is no regular file): not opened, no census - and nothing raises", lambda: c2 == {"ok": False, "note": DOWN} and CA.seen_before(WS) == {} and CA.saved(WS) is None, lambda: c2)
os.rmdir(SNAP)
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
      and CA.shape(None)["total"] == 0 and CA.shape([None, 5, "x", {"chart_id": object()}])["unread"] == 4 and CA.line({}).startswith("CENSUS: not read (") and CA.line("x").startswith("CENSUS: not read (") and CA.line(c, did=object(), held=object()).startswith("CENSUS: 5 chart(s)") and CA.line(c, did=5).endswith(" - 5 - nothing is held for the census"))

# ---- 5. the ONE read: a single read-only question, and no secret in any message --------------------------------------------------------
HOST = "ep-invented-" + "000" + ".example.invalid"; PW = "pw" + "-INVENTED-" + "secret"; URL = "postgres" + "ql://owner:" + PW + "@" + HOST + "/neondb?sslmode=require"
SERVER_TEXT = "relation does not exist for " + NAME
SEEN = []; ASKED = []      # ASKED: how many bytes each read of an answer asked for
class _Resp:
    def __init__(self, text): self.text = text
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, n=-1):
        b = self.text.encode("utf-8"); ASKED.append(n); return b if n is None or n < 0 else b[:n]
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
_mb = CA.MAX_BYTES; CA.MAX_BYTES = 200; _long = CA.fetch(URL, opener=opener(json.dumps({"rows": [[json.dumps(r)] for r in rows()]}))); _short = CA.fetch(URL, opener=opener(json.dumps({"rows": [[{"chart_id": "1"}]]}))); CA.MAX_BYTES = _mb
check("5f2 an answer is read up to a limit and never to its end beyond it (16 MiB in a run; 200 bytes here): a longer answer is no census, said in fixed words - a short one reads as always",
      lambda: _mb == 16 * 1024 * 1024 and ASKED[-2:] == [201, 201] and _long == (None, "the census view answered more than 200 bytes - that is not a census") and _short == ([{"chart_id": "1"}], "") and ASKED[0] == _mb + 1, lambda: (ASKED[-2:], _long, _short))
check("5g an answer with no rows, or rows that are no rows (an empty row, a number, a cell that is no JSON): an empty list, never an error - and one such cell among good rows does not lose the read",
      lambda: [CA.fetch(URL, opener=opener(x)) for x in ("{}", '{"rows": null}', '{"rows": [[], [5], ["not json"], [7], [null], ["[1, 2]"]]}', "[]")] == [([], "")] * 4
      and CA.fetch(URL, opener=opener(json.dumps({"rows": [["{ not json"], [json.dumps({"chart_id": C_(1), "hospice": True})], [5], [json.dumps({"chart_id": C_(4), "hospice": False})]]}))) == ([{"chart_id": C_(1), "hospice": True}, {"chart_id": C_(4), "hospice": False}], ""))
os.makedirs(os.path.join(TMP, "no_repo", "secrets")); open(os.path.join(TMP, "no_repo", "secrets", "neon_database_url"), "w").write("  " + URL + "\n")
_buf5 = io.StringIO(); CA._MEM.clear()
with contextlib.redirect_stdout(_buf5): _rc5 = CA.main(["refresh"])      # the helper's OWN read, with that connection string: this test has closed the network, so the read fails where it would connect
check("5h the connection string is found where the practice-database tool finds it (the repository's secrets file here); the helper's own read then ends at the closed network - one line, exit 0, and nothing of the connection string in it",
      lambda: CA._url() == URL and _rc5 == 0 and _buf5.getvalue() == (NOT_READ % "the practice database could not be reached (RuntimeError)") + "\n" and not any(x in _buf5.getvalue() for x in (URL, PW, HOST)), lambda: (_rc5, _buf5.getvalue()))
open(os.path.join(TMP, "no_repo", "secrets", "neon_database_url"), "wb").write(b"\xff\xfe" + b"p")      # the repository's file now cannot be read (two-byte text cut in the middle of a letter) ...
os.makedirs(os.path.join(WS, "secrets")); open(os.path.join(WS, "secrets", "neon_database_url"), "w").write(URL + "\n")      # ... and the workspace holds a good one
check("5h2 a secrets file that cannot be read is passed over: the next place is still looked at (the workspace's file here) - and a folder where a file would be, or a file with other text, gives no connection string and no error",
      lambda: CA._url() == URL and (os.remove(os.path.join(WS, "secrets", "neon_database_url")), os.makedirs(os.path.join(WS, "secrets", "neon_database_url")), CA._url())[2] == ""
      and (open(os.path.join(TMP, "no_repo", "secrets", "neon_database_url"), "w").write("not a connection string"), CA._url())[1] == "")
shutil.rmtree(os.path.join(WS, "secrets"))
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
      lambda: M6["gv"] == (0, "GV: the practice census shows chart pat40001 on hospice on that day - GV (mcode713) is due on a visit line entered for it; nothing is held for the census\n")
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
def _to(path):
    """the helper started with its output pointed at `path` -> (exit code, what it wrote on the error stream)"""
    with open(path, "w") as f: p = subprocess.run([sys.executable, HELPER, "refresh"], stdout=f, stderr=subprocess.PIPE, text=True, env=_env, cwd=TMP, timeout=120)
    return p.returncode, p.stderr
def _closed():
    """the helper started with an output nobody reads any more (a closed pipe) -> (exit code, what it wrote on the error stream)"""
    r_, w_ = os.pipe(); os.close(r_)
    try: p = subprocess.run([sys.executable, HELPER, "refresh"], stdout=w_, stderr=subprocess.PIPE, text=True, env=_env, cwd=TMP, timeout=120)
    finally: os.close(w_)
    return p.returncode, p.stderr
check("6f2 a line that cannot be WRITTEN (the output is a closed pipe; a full disk) still ends with exit code 0 and nothing on the error stream - a run's `&&` chain never stops at the census",
      lambda: _closed() == (0, "") and (not os.path.exists("/dev/full") or _to("/dev/full") == (0, "")), lambda: (_closed(), os.path.exists("/dev/full") and _to("/dev/full")))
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
# THE STAND-IN ADVANCEDMD. POSTS: every request; REFUSED / REFUSED_PAT: the visits and the charts of the charge requests it refused in this start; CHART: chart ->
# its charge rows (code, DOS[, void[, amount]]); STORED: charge number -> the modifiers it keeps on a charge it took; DETAILS: every read of a charge's own detail;
# READS: every read of a chart's history (chart, whether that chart had a request refused before); SLEPT: every wait the import asked for (none is waited here).
POSTS = []; SEQ = [500]; REFUSED = set(); REFUSED_PAT = set(); CHART = {}; STORED = {}; DETAILS = []; READS = []; FLAKY = [0]; SLEPT = []
ECHO = {"refuse_gv": False,       # it refuses every charge request that carries GV
        "refuse_all": False,      # it refuses every charge request
        "partial": False,         # ... and keeps a line of the visit although it answers with a fault
        "raise_second": False,    # a request for a visit it refused before ends in a time-out
        "drop_gv": False,         # it takes the visit and keeps every modifier but GV
        "detail": "",             # a charge's own detail: "" as stored | "fault" | "none" (the charge is not in the answer) | "raise"
        "chart": ""}              # the history of a chart that had a request refused: "" as it is | "fault" | "raise" | "flaky" (two faults, then as it is)
ECHO0 = dict(ECHO)
MODS = lambda body: re.findall(r'modcodes="([^"]*)"[^>]*proccode="(pcode\d+)"', body)
FAULT_ANSWER = "<PPMDResults><Error><Fault><detail>the session ended for " + NAME + "</detail></Fault></Error></PPMDResults>"      # AdvancedMD's answer when it answers nothing: an ELEMENT named Fault
GOOD_ANSWER = "<PPMDResults><Results><patient><chargelist>%s</chargelist></patient></Results><Error /></PPMDResults>"                # ... and a good answer: its Error element is EMPTY
amd = types.ModuleType("amd")
amd.msg = lambda action, cls, attrs=None, children="": '<ppmdmsg action="%s" class="%s"%s>%s</ppmdmsg>' % (action, cls, "".join(' %s="%s"' % kv for kv in (attrs or {}).items()), children)
amd._msgtime = lambda: "t"; amd.login_cached = lambda: None
def _post(body, timeout=0):
    POSTS.append(body)
    if "getdemographic" in body: return '<r><patient respparty="resp9" insorder="1" deceased=""/><insplan id="ins1" carrier="car6085" begindate="01/01/2020" enddate="" x="" sequence="1"/></r>'
    if 'action="addvisit"' in body: SEQ[0] += 1; return '<r><visit id="vst%d"/></r>' % SEQ[0]
    if 'action="updvisitwithnewcharges"' in body:
        vid = re.search(r'<visit id="(vst\d+)"', body).group(1); gv = "mcode713" in body; pat = re.search(r'patientid="pat(\d+)"', body).group(1)
        if ECHO["raise_second"] and vid in REFUSED: raise TimeoutError("read timed out")
        if ECHO["refuse_all"] or (ECHO["refuse_gv"] and gv):
            REFUSED.add(vid); REFUSED_PAT.add(pat)
            if ECHO["partial"]: CHART.setdefault(pat, []).append(("99309", "12/02/2026"))      # the stand-in stores a line although it answers with a fault
            return "<r><Fault>the modifier is not accepted for " + NAME + "</Fault></r>"
        sent = re.findall(r'proccode="(pcode\d+)" cobcode="" pos="(\d+)"', body); mods = [m for m, _p in MODS(body)]
        for i in range(len(sent)): STORED["%d%d" % (int(vid[3:]), i)] = " ".join(t for t in (mods[i] if i < len(mods) else "").split() if not (ECHO["drop_gv"] and t == "mcode713"))
        return '<r><visit id="%s">%s</visit></r>' % (vid, "".join('<charge id="charge%d%d" fee="1.00" pos="%s"/>' % (int(vid[3:]), i, q) for i, (_pc, q) in enumerate(sent)))
    return "<r/>"
amd.post = _post
resave = types.ModuleType("resave")
def _detail(cid):
    cid = str(cid); DETAILS.append(cid)
    if ECHO["detail"] == "raise": raise TimeoutError("read timed out")
    if ECHO["detail"] == "fault": return FAULT_ANSWER
    if ECHO["detail"] == "none" or cid not in STORED: return '<r><visit episode="eps9" refplan=""/></r>'
    return '<r><visit episode="eps9" refplan=""/><charge id="charge%s" modcodes="%s" proccode="pcode1"/></r>' % (cid, STORED[cid])
resave.detail = _detail
txh = types.ModuleType("txh")
def _fetch(num):
    num = str(num); after = num in REFUSED_PAT; READS.append((num, after))
    if after and ECHO["chart"] == "raise": raise TimeoutError("read timed out")
    if after and (ECHO["chart"] == "fault" or (ECHO["chart"] == "flaky" and FLAKY[0] > 0)):
        FLAKY[0] -= 1; return ET.fromstring(FAULT_ANSWER)
    rows_ = "".join('<charge id="charge%d" proccode="%s" dos="%s" void="%s" fee="%s"/>' % (i + 1, row[0], row[1], row[2] if len(row) > 2 else "0", row[3] if len(row) > 3 else "1.00") for i, row in enumerate(CHART.get(num, [])))
    return ET.fromstring(GOOD_ANSWER % rows_)
txh.fetch = _fetch
sys.modules.update({"amd": amd, "resave": resave, "txh": txh})
ci = load("claimocity_import_census_selftest", IMPORT)
ci.run_day = lambda: datetime.date(2026, 11, 20)
class _Clock:      # the import's own 'time': every wait it asks for is kept and none is waited - the clock of this process stays what it is
    def __getattr__(self, k): return getattr(time, k)
    def sleep(self, s): SLEPT.append(s)
ci.time = _Clock()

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
def census_on(rws=HOSPICE, proven=False):
    os.path.exists(SNAP) and os.remove(SNAP); clone(); census_rows(rws); ci.census_load(); ci.CENSUS["proven"] = proven
def census_off(): ci.CENSUS.update(ci._census_new())
def last(): return dict(ci.CENSUS["last"]) if isinstance(ci.CENSUS.get("last"), dict) else ci.CENSUS.get("last")      # what build() decided about GV for the visit it built last
NOCENSUS = lambda info: not any(str(k).lower().startswith("census") for k in info)                                    # nothing in a row names the census
ASIS = {"codes": [], "why": ""}
def ctx(pid="pat9", live=()): return {"live": set(live), "episode": "eps9", "resp": "resp9", "refplan": "", "insorder": "1", "pid": pid}
def msg(fid, lines): return {"pid": fid, "name": "x", "dob": "", "FT1": [{"cpt": c_, "dos": d_, "dx": "I10^E119", "units": "1"} for c_, d_ in lines]}
def build(lines, pid="pat9", fid="n2"):
    out, info = ci.build(msg(fid, lines), ctx(pid))
    return out, info

census_off(); B0, I0 = build([VIS]); LB0 = last(); C0, IC0 = build(CCM, fid="h2")
check("7a (the ground) with no census the visit line carries no modifier and the care-management add-on carries modifier 25 - and nothing in a row names the census",
      lambda: [m for m, _p in MODS(B0[1])] == [""] and [m for m, _p in MODS(C0[1])] == ["", "mcode7"] and NOCENSUS(I0) and NOCENSUS(IC0) and B0[1] == B0[2] and LB0 == ASIS, lambda: (MODS(B0[1]), MODS(C0[1]), LB0))
census_on()
check("7b the import loads the helper from the repository clone and holds a census: its line is the helper's - GV at entry is on, and not proven yet",
      lambda: ci.CENSUS["m"] is not None and (ci.CENSUS["off"], ci.CENSUS["how"], ci.CENSUS["proven"]) == ("", "", False)
      and ci.CENSUS["line"] == "CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database) - nothing is held for the census", lambda: ci.CENSUS["line"])
B1, I1 = build([VIS]); LB1 = last(); C1, IC1 = build(CCM, fid="h2"); LC1 = last()
check("7c a visit of a chart on hospice: GV (mcode713) on its line - and its ROW is the row of a build with no census: nothing in a register row says that a chart is on hospice",
      lambda: [m for m, _p in MODS(B1[1])] == ["mcode713"] and B1[1] == B1[2] and I1 == I0 and NOCENSUS(I1) and LB1 == {"codes": ["99309"], "why": ""}, lambda: (MODS(B1[1]), LB1, sorted(set(I1) ^ set(I0))))
check("7d a visit with a CARE-MANAGEMENT code gets NO GV at entry - its requests and its row are, byte for byte, those of a build with no census (William's 10/15/2026 rule writes a care-management claim that carries GV off at its first denial of any kind) - and the import notes why, for its count",
      lambda: C1 == C0 and IC1 == IC0 and "mcode713" not in "".join(C1) and [m for m, _p in MODS(C1[1])] == ["", "mcode7"] and LC1 == {"codes": [], "why": "care"}, lambda: (MODS(C1[1]), LC1))
_cm = sorted(c_ for c_ in ci.CENSUS_NO_GV if c_ in ci.PCODE); _cmb = []
for c_ in _cm:
    try: _b, _i = build([VIS, (c_, "20261130")], fid="h2"); _cmb.append((c_, _b is None or "mcode713" not in "".join(_b), None if _b is None else last()))
    except Exception as e: _cmb.append((c_, True, type(e).__name__))
check("7d2 ... for EVERY care-management code the import can enter, also beside a visit line in the same message: no line of such a visit gets GV",
      lambda: len(_cm) >= 2 and all(ok for _c, ok, _l in _cmb) and all(l == {"codes": [], "why": "care"} for _c, _ok, l in _cmb if isinstance(l, dict)) and any(isinstance(l, dict) for _c, _ok, l in _cmb), lambda: _cmb)
check("7e GV is the ONLY difference: with it taken out again the requests are, byte for byte, the requests built with no census - and taking GV out touches no other modifier",
      lambda: (ci.census_strip(B1[1]), ci.census_strip(B1[2]), B1[0]) == (B0[1], B0[2], B0[0]) and ci.census_strip(B0[1]) == B0[1] and ci.census_strip(C0[1]) == C0[1]
      and ci.census_strip('a modcodes="mcode7 mcode713" b modcodes="mcode713" c modcodes="" d modcodes="mcode713 mcode7" e modcodes="mcode7130"') == 'a modcodes="mcode7" b modcodes="" c modcodes="" d modcodes="mcode7" e modcodes="mcode7130"')
B2, I2 = build([("99309", "20261031")]); LB2 = last()
check("7f a visit dated BEFORE the day hospice began goes in exactly as with no census", lambda: (lambda b0: B2[1] == b0[0][1] and I2 == b0[1] and "mcode713" not in B2[1] and LB2 == ASIS)((census_off(), build([("99309", "20261031")]), census_on())[1]))
_two = [c_ for c_ in ("99498", "99306", "99308", "99232") if c_ in ci.PCODE][:1]
B3, I3 = build([(_two[0], "20261102"), ("99309", "20261031")]) if _two else (None, {}); LB3 = last()
check("7g a message with two dates: only the line whose own day the census covers gets GV", lambda: bool(_two) and [m for m, _p in MODS(B3[1])] == ["mcode713", ""] and LB3 == {"codes": [_two[0]], "why": ""}, lambda: (_two, B3 and MODS(B3[1]), LB3))
B4, I4 = build([VIS], pid="pat5003"); LB4 = last(); B5, I5 = build([VIS], pid="pat777"); LB5 = last()
check("7h a chart the census shows NOT on hospice, and a chart it does not list: exactly as with no census", lambda: B4[1].replace("pat5003", "pat9") == B0[1] and B5[1].replace("pat777", "pat9") == B0[1] and LB4 == ASIS and LB5 == ASIS)
# a visit that carries the reporting line 1123F (the same inputs the feed's own self-test uses to get that line)
def qbuild(on, proven=False):
    ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh()); ci.QUALITY["verify"] = {"pat9": ("RELEASE", "FLO02")}
    census_on(proven=proven) if on else census_off()
    c_ = ctx("pat9", [("99309", "10/03/2026")]); c_["plans"] = [("ins1", "car6085", "01/01/2020", "", "1")]
    m_ = msg("n2", [("99309", "20261102")]); m_["dob"] = "1940" + "0215"
    out = ci.build(m_, c_); return out[0], out[1], last()
Q0, QI0, QL0 = qbuild(False); Q1, QI1, QL1 = qbuild(True); Q2, QI2, QL2 = qbuild(True, proven=True)
check("7i a visit that carries the reporting line 1123F, while GV at entry is NOT PROVEN: it goes in byte for byte as with no census (AdvancedMD refusing it could not be told from AdvancedMD refusing the reporting code) - and the import notes why, for its count",
      lambda: QI1.get("quality_codes") == ["1123F"] and Q1 == Q0 and QI1 == QI0 and "mcode713" not in "".join(Q1) and QL1 == {"codes": [], "why": "report"} and QL0 == ASIS
      and MODS(Q0[1]) == [("", ci.PCODE["99309"]), ("", ci.QUALITY_PCODE)], lambda: (QI1.get("quality_codes"), MODS(Q1[1]), QL1))
check("7i2 ... once GV at entry is PROVEN: GV on the visit line, NO modifier on the reporting line - and without GV the requests are the no-census requests, byte for byte; the row is the same row",
      lambda: QI2.get("quality_codes") == ["1123F"] and MODS(Q2[1]) == [("mcode713", ci.PCODE["99309"]), ("", ci.QUALITY_PCODE)] and MODS(Q2[2]) == [("mcode713", ci.PCODE["99309"])] and QI2 == QI0 and QL2 == {"codes": ["99309"], "why": ""}
      and (ci.census_strip(Q2[1]), ci.census_strip(Q2[2])) == (Q0[1], Q0[2]), lambda: (QI2.get("quality_codes"), MODS(Q2[1]), QL2))
ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh()); census_on()
for _label, _helper in (("raises", types.SimpleNamespace(gv_due=lambda *a: 1 / 0)), ("answers 'yes' instead of True", types.SimpleNamespace(gv_due=lambda *a: "yes")), ("answers 1", types.SimpleNamespace(gv_due=lambda *a: 1)), ("has no such answer at all", object())):
    ci.CENSUS["m"] = _helper; _b, _i = build([VIS]); _l = last()
    check("7j a helper that %s: the line is built exactly as with no census - build() never fails for the census" % _label, lambda: _b[1] == B0[1] and _i == I0 and _l == ASIS)
census_on(); ci.CENSUS["off"] = "GV was refused earlier in this run"; _b, _i = build([VIS]); _l = last(); _cb, _ci_ = build(CCM, fid="h2"); _lc = last(); ci.CENSUS["off"] = ""
check("7k once GV at entry has stopped in a run (or while it is paused), no further line gets it - the visit goes in as with no census, and the import notes why",
      lambda: _b[1] == B0[1] and _i == I0 and _l == {"codes": [], "why": "stop"} and _cb == C0 and _lc == {"codes": [], "why": "stop"})

# ---- 8. loading the census: every way it can fail leaves the import as it was ----------------------------------------------------------
NONE_ = " - every charge goes exactly as without the census; nothing is held for the census"
def loaded(env=None, dirs=None, text=None, rws=HOSPICE, keep_copy=False):
    if not keep_copy and os.path.exists(SNAP): os.remove(SNAP)
    clone(WRAP if text is None else text); census_rows(rws)
    ci.CENSUS.update(m="stale", line="stale", off="stale", how="stopped", proven=True, last={"codes": ["x"], "why": ""}); ci.CENSUS["n"]["gv"] = 7; ci.CENSUS["charts"].add("x")      # what a start before left behind
    _e = os.environ.get("CENSUS_ADVICE")
    if env is not None: os.environ["CENSUS_ADVICE"] = env
    try: ci.census_load(dirs) if dirs is not None else ci.census_load()
    finally:
        os.environ.pop("CENSUS_ADVICE", None)
        if _e is not None: os.environ["CENSUS_ADVICE"] = _e
    FRESH.append((ci.CENSUS["how"], ci.CENSUS["proven"], ci.CENSUS["last"], dict(ci.CENSUS["n"]), set(ci.CENSUS["charts"])))
    return ci.CENSUS["m"], ci.CENSUS["line"], ci.CENSUS["off"]
FRESH = []; _STUB = "def line(c=None, did='', held=False): return %r\n"
L8 = {"off": loaded(env="off"), "OFF": loaded(env=" OFF "), "nowhere": loaded(dirs=[os.path.join(TMP, "empty1"), os.path.join(TMP, "empty2")]), "broken": loaded(text="def census(:\n"), "no_census_fn": loaded(text="x = 1\n"),
      "raises_at_load": loaded(text="raise RuntimeError('at load " + NAME + "')\n"), "census_raises": loaded(text="def census(): raise ValueError('" + NAME + "')\n" + _STUB % "x"),
      "down": loaded(rws={"why": DOWN}), "read_raises": loaded(rws={"raise": 1}), "empty": loaded(rws=[]),
      "not_a_dict": loaded(text="def census(): return 'yes'\n" + _STUB % "CENSUS: x")}
check("8a CENSUS_ADVICE=off: the census is not loaded at all, and the line says it was switched off", lambda: L8["off"] == L8["OFF"] == (None, "CENSUS: switched off for this run (CENSUS_ADVICE=off)" + NONE_, ""), L8["off"])
check("8b the helper is in neither place: no census, said in fixed words", lambda: L8["nowhere"] == (None, "CENSUS: not read (census_advice.py is neither in the repository clone nor beside the import)" + NONE_, ""), L8["nowhere"])
check("8c a helper that does not even load, has no census, or raises - at load or when asked: no census, the kind of error only (never its words)",
      lambda: [L8[k] for k in ("broken", "no_census_fn", "raises_at_load", "census_raises", "not_a_dict")] == [(None, "CENSUS: not read (%s)" % e + NONE_, "") for e in ("SyntaxError", "AttributeError", "RuntimeError", "ValueError", "AttributeError")] and NAME not in json.dumps(L8), lambda: [L8[k][1] for k in ("broken", "no_census_fn", "raises_at_load", "census_raises", "not_a_dict")])
check("8d the practice database down, a read that raises, an empty view - and no saved copy: no census, with the helper's own line",
      lambda: L8["down"] == (None, NOT_READ % DOWN, "") and L8["read_raises"] == (None, NOT_READ % "the practice database could not be reached (RuntimeError)", "") and L8["empty"] == (None, NOT_READ % "the census view is empty", ""), (L8["down"], L8["read_raises"], L8["empty"]))
check("8d2 every load starts from nothing: what a start before left behind (GV stopped, proven, counts, the last visit) is gone - whatever the load ends in",
      lambda: len(FRESH) == len(L8) and all(x == ("", False, None, ci._census_new()["n"], set()) for x in FRESH), lambda: [x for x in FRESH if x != ("", False, None, ci._census_new()["n"], set())][:2])
for k in L8:
    census_off(); ci.CENSUS["m"], ci.CENSUS["line"], ci.CENSUS["off"] = L8[k]; _b, _i = build([VIS]); _l = last(); _cc, _ic = build(CCM, fid="h2")
    check("8e ... and after '%s' the import builds the visit and the care-management lines byte for byte as with no census" % k, lambda: (_b, _cc) == (B0, C0) and _i == I0 and _ic == IC0 and _l == ASIS)
os.makedirs(os.path.join(TMP, "beside")); open(os.path.join(TMP, "beside", "census_advice.py"), "w").write("def census(): return {'ok': True}\ndef gv_due(a, b): return False\n" + _STUB % "CENSUS: the copy beside the import")
check("8f the repository clone's copy comes first; the copy beside the import is used only when the clone has none",
      lambda: loaded(dirs=[CLONE, os.path.join(TMP, "beside")])[1].startswith("CENSUS: 5 chart(s)") and loaded(dirs=[os.path.join(TMP, "empty1"), os.path.join(TMP, "beside")])[1] == "CENSUS: the copy beside the import")
census_on(); _keep = loaded(rws={"why": DOWN}, keep_copy=True)
check("8g the practice database down but a saved copy of the last read in the workspace: the import still has its census (the copy), and says so",
      lambda: _keep[0] is not None and _keep[1].startswith("CENSUS: 5 chart(s) on the practice census, 4 on hospice (the saved copy of 2026-12-05) [the copy answers for dates of service up to its own day]") and ("[%s]" % DOWN) in _keep[1]
      and (build([VIS]), last())[1] == {"codes": ["99309"], "why": ""}, _keep[1:])
check("8h the import's own defaults: the clone at /home/claude/effinger-billing-backend/scripts/helpers first, then the folder the import itself is in - and census_load is called ONCE, by main(), before any visit is built",
      lambda: (lambda s: 'CENSUS_REPO = "/home/claude/effinger-billing-backend/scripts/helpers"' in s and "(CENSUS_REPO, _os.path.dirname(_os.path.abspath(__file__)))" in s and len(re.findall(r"^\s+census_load\(\)", s, re.M)) == 1
               and s.index("\n    census_load()") < s.index("\n    for msg in PARSED:") and "census_load" not in s.split("\ndef build(", 1)[1].split("\ndef main(", 1)[0])(_read(REL_IMPORT)))

# ---- 8x. the census's own steps in the import, one by one --------------------------------------------------------------------------------
F_ = lambda x: ci._census_fault(ET.fromstring(x))
check("8i what counts as NO ANSWER from AdvancedMD: an ELEMENT named Fault (wherever it stands, with or without a namespace) or success=0 - the empty Error element of a good answer and the letters 'Fault' in a value do not",
      lambda: [F_(x) for x in (GOOD_ANSWER % "", FAULT_ANSWER, "<PPMDResults><Fault>x</Fault></PPMDResults>", '<r xmlns:s="urn:x"><s:Fault/></r>', '<PPMDResults success="0"/>', '<r><x success="0"/></r>',
                               '<r><charge lineitemnote="Fault line" success="1"/></r>', GOOD_ANSWER % '<charge id="charge1" proccode="Fault"/>')] == [False, True, True, True, True, True, False, False])
CHART.clear(); CHART["77"] = [("99309", "12/02/2026"), ("99308", "12/01/2026", "1"), ("99307", "11/30/2026", "0", "-1.00"), ("1123F", "12/02/2026")]
def _chart(mode):
    ECHO["chart"] = mode; REFUSED_PAT.add("77"); FLAKY[0] = 9
    try: return ci.census_chart("pat77")
    except Exception as e: return "%s: %s" % (type(e).__name__, e)
    finally: ECHO["chart"] = ""; REFUSED_PAT.clear()
check("8j the census's read of a chart is STRICT: the live charges of a good answer (a void line and a reversal are not on the chart) - and an answer that is a Fault is NOT a read: it raises (it is never taken for a chart with no charge)",
      lambda: _chart("") == {("99309", "12/02/2026"), ("1123F", "12/02/2026")} and _chart("fault") == "RuntimeError: the chart's history answered a Fault" and _chart("raise") == "TimeoutError: read timed out"
      and NAME not in _chart("fault"), lambda: (_chart(""), _chart("fault"), _chart("raise")))
STORED.clear(); STORED.update({"71": "mcode713", "72": "", "73": "mcode7 mcode713", "74": "mcode7", "75": "mcode7130"})
def _shown(cids, mode=""):
    ECHO["detail"] = mode
    try: return ci.census_shown(cids)
    finally: ECHO["detail"] = ""
check("8k the read-back of a visit entered with GV: True as soon as ONE of its charges shows mcode713; False only when EVERY charge was read and none shows it; otherwise nothing is said (None) - and it never raises",
      lambda: [_shown(x) for x in (["charge71"], ["charge72"], ["charge72", "charge73"], ["charge72", "charge74"], ["charge75"], ["charge72", "charge999"], ["charge999", "charge71"], [], None, ["x"], [None], [object()])]
      == [True, False, True, False, False, None, True, None, None, None, None, None] and [_shown(["charge71"], m) for m in ("fault", "none", "raise")] == [None, None, None], lambda: [_shown(x) for x in (["charge71"], ["charge72"], ["charge72", "charge73"], ["charge72", "charge74"], ["charge75"], ["charge72", "charge999"], ["charge999", "charge71"])])
def hist(regs, day=None):
    census_off(); ci.census_history(regs, day) if day else ci.census_history(regs); return ci.CENSUS["proven"], ci.CENSUS["off"], ci.CENSUS["how"]
RG = lambda name, **c_: ("registers/feed_import_%s.json" % name, {"created": [], "census": dict(c_)})
PAUSED = "paused until %s (on %s AdvancedMD did not take a visit sent with GV, and GV at entry is not proven yet)"
check("8l GV at entry is PROVEN when an earlier batch's register counts a visit AdvancedMD showed GV on (gv_shown) - visits entered with GV that were never read back prove nothing",
      lambda: hist([]) == (False, "", "") and hist([RG("20261101T1200Z", gv_shown=1)]) == (True, "", "") and hist([RG("20261101T1200Z", gv_visits=9, gv_without=4, gv_not_cause=5)]) == (False, "", ""))
check("8m while it is not proven, a batch that counts a GV visit AdvancedMD did not take with it - entered without after a refusal, not entered, or taken without the modifier - PAUSES GV at entry for 30 days from that batch's day; the line says until when",
      lambda: all(hist([RG("20261110T1200Z", **{k: 1})]) == (False, PAUSED % ("12/10/2026", "11/10/2026"), "paused") for k in ("gv_refused", "gv_unsettled", "gv_not_kept")) and ci.CENSUS_PAUSE_DAYS == 30
      and hist([RG("20261110T1200Z", gv_refused=1)], D("2026-12-09"))[2] == "paused" and hist([RG("20261110T1200Z", gv_refused=1)], D("2026-12-10")) == (False, "", "")
      and hist([RG("20261101T1200Z", gv_refused=1), RG("2026-11-15T1200Z", gv_not_kept=2), RG("20261105T1200Z", gv_unsettled=1)])[1] == PAUSED % ("12/15/2026", "11/15/2026")
      and hist([RG("20261125T1200Z", gv_refused=1)])[1] == PAUSED % ("12/25/2026", "11/25/2026"), lambda: (hist([RG("20261110T1200Z", gv_refused=1)]), hist([RG("20261125T1200Z", gv_refused=1)])))
check("8n PROVEN comes first: once AdvancedMD has shown GV on a charge, a later refusal stops GV for its own run only - it pauses nothing",
      lambda: hist([RG("20261101T1200Z", gv_shown=1), RG("20261115T1200Z", gv_refused=3, gv_unsettled=1)]) == (True, "", "") and hist([RG("20261115T1200Z", gv_refused=3), RG("20261101T1200Z", gv_shown=1)]) == (True, "", ""))
check("8o a register that does not read this way says nothing and never raises: no register list, a register that is no table, counts that are no numbers, a name with no day",
      lambda: all(hist(x) == (False, "", "") for x in (None, [("x", None)], [("x", {"census": 5})], [("x", {"census": ["gv_shown"]})], [RG("20261110T1200Z", gv_refused="x", gv_shown=-3, gv_not_kept=None)],
                                                       [("registers/feed_import_SELFTEST.json", {"census": {"gv_refused": 1}})], [RG("20261341T1200Z", gv_refused=1)])) and hist([5]) == (False, "", "") and hist([RG("20261101T1200Z", gv_shown="2")]) == (True, "", ""))
def refused_direct(chart_rows, info, mode="", **echo):
    """census_refused() for one refused visit of chart pat77: -> (what it answers, the requests it sent, how it ended, the counts, why GV stopped, the reads of the chart, the waits)"""
    census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["last"] = {"codes": ["99309"], "why": ""}; CHART.clear(); CHART["77"] = list(chart_rows); REFUSED.clear(); REFUSED.add("vst9"); REFUSED_PAT.clear(); REFUSED_PAT.add("77"); READS[:] = []; SLEPT[:] = []
    ECHO.update(ECHO0); ECHO.update(echo); ECHO["chart"] = mode; FLAKY[0] = 2; n0 = len(POSTS)
    try: out = ci.census_refused("<r><Fault>first</Fault></r>", 'B modcodes="mcode713" <visit id="%VISIT%" patientid="pat77"/> action="updvisitwithnewcharges"', 'P modcodes="mcode7 mcode713"', info, "pat77", "vst9")
    except Exception as e: out = "%s: %s" % (type(e).__name__, e)
    finally: ECHO.update(ECHO0)
    return out, POSTS[n0:], ci.CENSUS["last"].get("end"), {k: v for k, v in ci.CENSUS["n"].items() if v}, ci.CENSUS["off"], len(READS), list(SLEPT)
INFO = {"cpts": ["99309"], "dos": "12/02/2026"}; QINFO = dict(INFO, quality_codes=["1123F"], quality_dos="12/02/2026"); SENT = 'B modcodes="" <visit id="vst9" patientid="pat77"/> action="updvisitwithnewcharges"'
RD = {"free": refused_direct([("99309", "10/03/2026")], INFO), "part": refused_direct([("99309", "12/02/2026")], INFO), "void": refused_direct([("99309", "12/02/2026", "1")], INFO),
      "fault": refused_direct([], INFO, "fault"), "raise": refused_direct([], INFO, "raise"), "flaky": refused_direct([], INFO, "flaky"),
      "quality": refused_direct([("1123F", "12/02/2026")], QINFO), "quality_plain": refused_direct([("1123F", "12/02/2026")], INFO)}
check("8p a visit refused with GV, the chart read and free of it: the SAME visit goes again WITHOUT GV - one read, no wait, one request - and from there every step works on the requests without GV",
      lambda: RD["free"][0][1:] == ('B modcodes="" <visit id="%VISIT%" patientid="pat77"/> action="updvisitwithnewcharges"', 'P modcodes="mcode7"') and RD["free"][1] == [SENT] and RD["free"][2] == "refused" and RD["free"][3] == {"refused": 1}
      and RD["free"][4] == "AdvancedMD refused a visit with GV and took it without (GV, or a passing fault)" and RD["free"][5:] == (1, []) and RD["void"][2] == "refused", lambda: RD["free"])
check("8q the chart SHOWS a line of the visit: NOT sent a second time (a second send could double it) - the refusal stands, nothing was sent, no further visit gets GV in the run",
      lambda: RD["part"][0][0] == "<r><Fault>first</Fault></r>" and RD["part"][1] == [] and RD["part"][2] == "unsettled" and RD["part"][3] == {"unsettled": 1} and RD["part"][4] == "AdvancedMD refused a visit with GV and the chart could not be shown free of it" and RD["part"][5:] == (1, []), lambda: RD["part"])
check("8r the chart CANNOT BE READ - every answer is a Fault, or every read ends in an error: six reads over 30 seconds (1, 2, 4, 8, 15), then NOT sent a second time. An answer that is a Fault never leads to a second send",
      lambda: all(RD[k][1] == [] and RD[k][2] == "unsettled" and RD[k][3] == {"unsettled": 1} and RD[k][5:] == (6, [1.0, 2.0, 4.0, 8.0, 15.0]) and RD[k][0][0] == "<r><Fault>first</Fault></r>" for k in ("fault", "raise"))
      and sum(ci.CENSUS_WAITS) == 30.0, lambda: (RD["fault"], RD["raise"]))
check("8s one failed read does not decide it: two answers that are a Fault, then a read that shows the chart free - the visit goes again without GV on the third read",
      lambda: RD["flaky"][1] == [SENT] and RD["flaky"][2] == "refused" and RD["flaky"][5:] == (3, [1.0, 2.0]), lambda: RD["flaky"])
check("8t a visit with a reporting line: its reporting line on the chart is PART OF THE VISIT - not sent a second time; the same line on the chart of a visit that carries none is no part of it",
      lambda: RD["quality"][1] == [] and RD["quality"][2] == "unsettled" and RD["quality_plain"][1] == [SENT] and RD["quality_plain"][2] == "refused", lambda: (RD["quality"], RD["quality_plain"]))
RD2 = {"both": refused_direct([], INFO, refuse_all=True), "error": refused_direct([], INFO, raise_second=True)}
check("8u refused WITHOUT GV as well: GV was not the cause - the second refusal is the answer that counts, GV stays on for the next visit (until two such visits); the second send ending in an ERROR: not known what AdvancedMD kept - the error goes to main(), no further visit gets GV",
      lambda: RD2["both"][0][0].startswith("<r><Fault>the modifier is not accepted") and RD2["both"][2] == "not_cause" and RD2["both"][3] == {"not_cause": 1} and RD2["both"][4] == "" and ci.CENSUS_TWICE == 2
      and RD2["error"][0] == "TimeoutError: read timed out" and RD2["error"][2] == "unsettled" and RD2["error"][3] == {"unsettled": 1} and RD2["error"][4] == "AdvancedMD refused a visit with GV and the second send, without GV, ended in an error", lambda: RD2)
def entered_direct(last_, cids, proven=False, n=None, **echo):
    census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["proven"] = proven; ci.CENSUS["last"] = last_; ci.CENSUS["n"].update(n or {}); DETAILS[:] = []; ECHO.update(ECHO0); ECHO.update(echo); buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): ci.census_entered("pat77", cids, "12/02/2026")
    finally: ECHO.update(ECHO0)
    return {k: v for k, v in ci.CENSUS["n"].items() if v}, ci.CENSUS["proven"], ci.CENSUS["off"], list(DETAILS), buf.getvalue()
GVL = lambda: {"codes": ["99309"], "why": ""}
ED = {"shown": entered_direct(GVL(), ["charge72", "charge71"]), "not_kept": entered_direct(GVL(), ["charge72", "charge74"]), "unread": entered_direct(GVL(), ["charge71"], detail="fault"),
      "proven": entered_direct(GVL(), ["charge72"], proven=True), "care": entered_direct({"codes": [], "why": "care"}, ["charge72"]), "asis": entered_direct(dict(ASIS), ["charge72"]), "none": entered_direct(None, ["charge72"]),
      "after_all": entered_direct(dict(GVL(), end="unsettled"), ["charge72"], n={"unsettled": 1}), "refused": entered_direct(dict(GVL(), end="refused"), ["charge72"], n={"refused": 1})}
check("8v a visit AdvancedMD took with GV, while GV at entry is not proven: its charges are read back. GV shown: counted, PROVEN from here on. No GV on any charge: AdvancedMD dropped the modifier - not counted as entered with GV, GV at entry stops. The detail cannot be read: counted, nothing concluded",
      lambda: ED["shown"][:4] == ({"gv": 1, "shown": 1}, True, "", ["72", "71"]) and "GV AT ENTRY PROVEN" in ED["shown"][4]
      and ED["not_kept"][:4] == ({"not_kept": 1}, False, "AdvancedMD took a visit sent with GV but its charge shows no GV", ["72", "74"]) and ED["not_kept"][4].startswith("GV AT ENTRY NOT KEPT pat77 12/02/2026")
      and ED["unread"][:4] == ({"gv": 1}, False, "", ["71"]), lambda: (ED["shown"], ED["not_kept"], ED["unread"]))
check("8w once GV at entry is proven nothing is read back; a hospice visit that went in without GV is counted with its reason; a visit the census says nothing about is not counted; and a refused visit a later step entered after all is counted as entered without GV, never as not entered",
      lambda: ED["proven"][:4] == ({"gv": 1}, True, "", []) and ED["care"][:4] == ({"without": {"care": 1}}, False, "", []) and ED["asis"][0] == {} and ED["none"][0] == {}
      and ED["after_all"][:4] == ({"refused": 1}, False, "", []) and ED["refused"][:4] == ({"refused": 1}, False, "", []), lambda: (ED["proven"], ED["care"], ED["after_all"], ED["refused"]))
def odd_entered():
    out = []; buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        for last_ in (GVL(), {"codes": 5, "why": 5}, {"codes": ["x"], "why": ["x"]}, "x", 5, None):
            for a in (None, 5, "pat1"):
                for b in (None, 5, ["x"], [None], object()):
                    for c_ in (None, 5, ""):
                        census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["last"] = last_; out.append(ci.census_entered(a, b, c_))
        census_off(); ci.CENSUS["n"] = None; out.append(ci.census_entered("pat1", ["charge71"], "")); out.append(ci.census_dry()); census_off()
    return out, buf.getvalue()
ODD = odd_entered()
check("8x every word the import prints about ONE visit starts 'GV AT ENTRY' - never 'CENSUS' (a run reads the census's ONE line by its start) - and none of these census steps ever raises on what it is handed",
      lambda: all(l.startswith("GV AT ENTRY") for k in ED for l in ED[k][4].splitlines()) and len(ODD[0]) == 272 and set(ODD[0]) == {None} and all(l.startswith("GV AT ENTRY") for l in ODD[1].splitlines())
      and ci.census_dry() is None and ci.census_due(None, None) is False and ci.census_due({}, "x") is False and ci.census_history(object()) is None and ci.census_shown(object()) is None
      and isinstance(ci.census_line(object(), object())[0], str), lambda: (len(ODD[0]), set(ODD[0]), ODD[1][:300]))

# ---- 9. live runs of the import against the stand-in AdvancedMD --------------------------------------------------------------------------
NM = lambda k: "zz census " + k; DOBK = "1900" + "0101"
def P_(fid, k, lines): return {"pid": fid, "name": NM(k), "dob": DOBK, "file": "f", "FT1": [{"cpt": c_, "dos": d_, "dx": "I10", "units": "1"} for c_, d_ in lines]}
for k, pid in (("h1", "pat5001"), ("h2", "pat5002"), ("p1", "pat5003"), ("h3", "pat5004")): ci.MATCH[NM(k).upper().strip() + "|" + DOBK] = {"resolved": pid}
BATCH = [P_("h1", "h1", [VIS]), P_("p1", "p1", [VIS]), P_("h2", "h2", CCM), P_("h3", "h3", [VIS])]      # two hospice charts with a visit, one with care management, one chart not on hospice
REGDIR = os.path.join(FEED, "registers"); REG0 = ci.REG; DATED = "feed_import_20261120T0900Z.json"
def run(parsed=BATCH, argv=("--all",), census=HOSPICE, text=None, env=None, keep_copy=False, keep_reg=False, keep_chart=False, prior=None, reg=None, **echo):
    """one start of the import's main(): the census this start will read, the stand-in AdvancedMD's mood, the registers of earlier batches (prior: file name -> register) - and what came of it"""
    if not keep_copy and os.path.exists(SNAP): os.remove(SNAP)
    clone(WRAP if text is None else text); census_rows(census)
    if not keep_chart: CHART.clear(); CHART.update({"5001": [("99309", "10/03/2026")], "5002": [], "5003": [("99309", "10/03/2026")], "5004": [("99309", "10/03/2026")]})
    ci.REG = ("registers/" + reg) if reg else REG0
    for f in glob.glob(os.path.join(REGDIR, "feed_import_*.json")):
        if not (keep_reg and os.path.basename(f) == os.path.basename(ci.REG)): os.remove(f)
    for name, body in (prior or {}).items(): json.dump(body, open(os.path.join(REGDIR, name), "w"))
    ci.PARSED[:] = parsed; POSTS.clear(); REFUSED.clear(); REFUSED_PAT.clear(); STORED.clear(); DETAILS[:] = []; READS[:] = []; SLEPT[:] = []; FLAKY[0] = 2
    ECHO.update(ECHO0); ECHO.update(echo); ci._ctx.clear(); ci.BATCH_NF.clear(); ci.BATCH_NF_ERR[0] = ""; ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh())
    buf = io.StringIO(); _argv = sys.argv[:]; sys.argv = ["claimocity_import.py"] + list(argv); err = ""
    if env is not None: os.environ["CENSUS_ADVICE"] = env
    try:
        with contextlib.redirect_stdout(buf): ci.main()
    except BaseException as e: err = "%s: %s" % (type(e).__name__, e)
    finally: sys.argv = _argv; ECHO.update(ECHO0); os.environ.pop("CENSUS_ADVICE", None)
    regp = os.path.join(FEED, ci.REG); ci.REG = REG0
    return {"out": buf.getvalue(), "reg": json.load(open(regp)) if os.path.exists(regp) else None, "err": err, "charges": [b for b in POSTS if 'action="updvisitwithnewcharges"' in b], "posts": list(POSTS),
            "off": ci.CENSUS["off"], "how": ci.CENSUS["how"], "proven": ci.CENSUS["proven"], "back": [d for d in DETAILS if d in STORED], "after": [n_ for n_, a_ in READS if a_], "waits": [x for x in SLEPT if x != 0.6]}
def norm(bodies): return [re.sub(r"vst\d+", "vstN", b) for b in bodies]      # visit numbers never repeat between starts
def rows_of(r, key="created"): return {(x["pid"], tuple((x.get("info") or x)["cpts"])): x for x in (r["reg"] or {}).get(key, [])}
def cline(r): return [l for l in r["out"].splitlines() if l.startswith("CENSUS: ")]
def done(r): return r["out"].strip().splitlines()[-1]
def counts(r, **want): return {k: v for k, v in r["reg"]["census"].items() if k != "line"} == dict(ZERO, **want)
def GVS(r): return [("mcode713" in b) for b in r["charges"]]
KEYS = [("pat5001", ("99309",)), ("pat5003", ("99309",)), ("pat5002", ("99487", "99489")), ("pat5004", ("99309",))]
NOKEYS = lambda x: {k: v for k, v in x.items() if k not in ("at", "visit", "charges")}
ZERO = {"gv_visits": 0, "gv_shown": 0, "gv_without": 0, "gv_refused": 0, "gv_not_cause": 0, "gv_unsettled": 0, "gv_not_kept": 0}
HEAD = "CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database)"; NOH = " - nothing is held for the census"; FORW = " - for William"
NOTYET = " (not proven yet: a visit entered with GV is read back)"; PROVED = " (PROVEN in this run: AdvancedMD shows GV on the charge)"
CARE1 = "; 1 visit(s) of a hospice chart entered without GV (care management 1)"; STOP2 = "; 2 visit(s) of a hospice chart entered without GV (GV at entry stopped or paused 2)"
STOPPED = " - GV AT ENTRY STOPPED IN THIS RUN: %s; a hospice denial is answered by GV + rebill (9/20/2026)"
NOT_ENTERED = " - 1 VISIT(S) OF A HOSPICE CHART NOT ENTERED: AdvancedMD refused each with GV, what it kept is not known, so none was sent again (see the failed rows of this batch)"
WHY_TOOK = "AdvancedMD refused a visit with GV and took it without (GV, or a passing fault)"; WHY_CHART = "AdvancedMD refused a visit with GV and the chart could not be shown free of it"
EARLIER = " - %d VISIT(S) OF A HOSPICE CHART NOT ENTERED by an earlier start of this batch (refused with GV and not sent again by that start - see the batch's failed rows; a later start may have entered them)"
WHY_ERROR = "AdvancedMD refused a visit with GV and the second send, without GV, ended in an error"; WHY_KEPT = "AdvancedMD took a visit sent with GV but its charge shows no GV"; WHY_TWICE = "2 visits were refused with and without GV"

R0 = run(env="off")
check("9a (the ground) the run with the census switched off: four visits entered, none failed, one request per visit, no modifier but the add-on's 25 - and the line says the census was switched off",
      lambda: R0["err"] == "" and sorted(rows_of(R0)) == sorted(KEYS) and R0["reg"]["failed"] == [] and len(R0["charges"]) == 4 and "mcode713" not in "".join(R0["posts"]) and cline(R0) == ["CENSUS: switched off for this run (CENSUS_ADVICE=off)" + NONE_]
      and R0["reg"]["census"]["line"] == cline(R0)[0] and counts(R0) and R0["back"] == [], lambda: (R0["err"], sorted(rows_of(R0)), cline(R0), R0["out"][-600:]))
R1 = run()
check("9b with the census, the FIRST run: the same four visits entered, none failed, still ONE request per visit - the two visits of charts on hospice carry GV, the care-management visit and the chart not on hospice go in exactly as before",
      lambda: R1["err"] == "" and sorted(rows_of(R1)) == sorted(KEYS) and R1["reg"]["failed"] == [] and len(R1["charges"]) == 4 and [[m for m, _p in MODS(b)] for b in R1["charges"]] == [["mcode713"], [""], ["", "mcode7"], ["mcode713"]],
      lambda: (R1["err"], [[m for m, _p in MODS(b)] for b in R1["charges"]], R1["out"][-500:]))
check("9c GV is the only difference to the run without the census: every other request is the same byte for byte, the hospice requests are the same once GV is taken out - and every register ROW is the same row: no row says that a chart is on hospice",
      lambda: norm([ci.census_strip(b) for b in R1["charges"]]) == norm(R0["charges"]) and norm([b for b in R1["posts"] if "updvisitwithnewcharges" not in b]) == norm([b for b in R0["posts"] if "updvisitwithnewcharges" not in b])
      and norm(R1["charges"][1:3]) == norm(R0["charges"][1:3]) and [NOKEYS(rows_of(R1)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS] and all(NOCENSUS(x) for x in rows_of(R1).values()))
L1 = cline(R1)
check("9d THE FIRST VISIT PROVES THE FORM: the first visit that went in with GV is read back (its charge's own detail, read-only) - AdvancedMD shows GV on it, so the second is not read back; the line says PROVEN and the register's counts keep it for every later run",
      lambda: len(R1["back"]) == 1 and R1["proven"] is True and "GV AT ENTRY PROVEN" in R1["out"] and L1 == [HEAD + " - GV at entry in this run: 2 visit(s)" + PROVED + CARE1 + NOH] and R1["reg"]["census"]["line"] == L1[0]
      and counts(R1, gv_visits=2, gv_shown=1, gv_without=1), lambda: (R1["back"], L1, R1["reg"].get("census")))
check("9d2 the run prints ONE line that starts 'CENSUS: ' - counts only - above the two QUALITY lines; the DONE line counts the visits with GV and the hospice visit without",
      lambda: (lambda o: o.index(L1[0]) + 1 == next(i for i, l in enumerate(o) if l.startswith("QUALITY 1123F")) and o[-1].startswith("DONE ") and ("'%s': 2" % ci.CENSUS_COUNT) in o[-1] and ("'%s': 1" % ci.CENSUS_WITHOUT) in o[-1])(R1["out"].strip().splitlines())
      and not re.search(r"500\d", L1[0]) and [l for l in R1["out"].splitlines() if l.startswith("GV AT ENTRY")] == ["GV AT ENTRY pat5001 12/02/2026 ['99309']", "GV AT ENTRY PROVEN - AdvancedMD shows GV on the charge of a visit entered with it", "GV AT ENTRY pat5004 12/02/2026 ['99309']"],
      lambda: (L1, R1["out"].strip().splitlines()[-6:]))
check("9e the saved copy of that read is in the workspace's patient_db/ - and NOTHING of the census is in the import's register but the line and the counts: no key in any row, no modifier, no hospice day",
      lambda: os.path.exists(SNAP) and sorted(json.load(open(SNAP))["charts"]) == ["5001", "5002", "5004", "9"] and "hospice_since" not in json.dumps(R1["reg"]) and "2026-11-01" not in json.dumps(R1["reg"]) and "mcode713" not in json.dumps(R1["reg"])
      and sorted(R1["reg"]["census"]) == sorted(list(ZERO) + ["line"]) and [k for k in R1["reg"] if "census" in k.lower()] == ["census"])
R2 = run(refuse_gv=True)
check("9f AdvancedMD REFUSES every request that carries GV: all four visits are entered all the same, none failed - the first hospice visit went twice (with GV, then without, after ONE read of its chart), every later one once, without GV",
      lambda: R2["err"] == "" and sorted(rows_of(R2)) == sorted(KEYS) and R2["reg"]["failed"] == [] and GVS(R2) == [True, False, False, False, False] and R2["after"] == ["5001"] and R2["waits"] == [], lambda: (R2["err"], sorted(rows_of(R2)), GVS(R2), R2["reg"]["failed"], R2["out"][-700:]))
check("9g ... the request that went in is the no-census request, byte for byte - for the visit that was sent again and for every visit after it - and the rows are the rows of the run without the census: AdvancedMD's words about the refused GV are in no row",
      lambda: norm(R2["charges"][1:]) == norm(R0["charges"]) and re.search(r'<visit id="(vst\d+)"', R2["charges"][0]).group(1) == re.search(r'<visit id="(vst\d+)"', R2["charges"][1]).group(1)
      and [NOKEYS(rows_of(R2)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS] and "not accepted" not in json.dumps(R2["reg"]) and NAME not in json.dumps(R2["reg"]))
L2 = cline(R2)
check("9h ... and the line says it, for William: no visit with GV, two hospice visits entered without, GV AT ENTRY STOPPED IN THIS RUN with the reason - nothing is held; the counts keep the refusal (the next 30 days' runs read it there)",
      lambda: L2 == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOH + STOPPED % WHY_TOOK + FORW] and counts(R2, gv_without=2, gv_refused=1) and ("'%s': 1" % ci.CENSUS_REFUSED) in done(R2)
      and "GV AT ENTRY: refused with GV, entered without pat5001 12/02/2026" in R2["out"] and (R2["off"], R2["how"]) == (WHY_TOOK, "stopped"), lambda: (L2, done(R2)[:300], R2["reg"].get("census")))
R3 = run(refuse_all=True); R3o = run(refuse_all=True, env="off")
check("9i AdvancedMD refuses EVERY request (GV is not the cause): each visit ends exactly as it ends with no census - the same failed rows with the same words, nothing entered - after ONE more try without GV for each of the two visits that carried it",
      lambda: R3["err"] == "" and R3["reg"]["created"] == [] and sorted(rows_of(R3, "failed")) == sorted(rows_of(R3o, "failed")) == sorted(KEYS) and [rows_of(R3, "failed")[k]["err"] for k in KEYS] == [rows_of(R3o, "failed")[k]["err"] for k in KEYS]
      and GVS(R3) == [True, False, False, False, True, False] and len(R3o["charges"]) == 4 and norm([b for b in R3["charges"] if "mcode713" not in b]) == norm(R3o["charges"]) and all(NOCENSUS(x) and NOCENSUS(x["info"]) for x in rows_of(R3, "failed").values()),
      lambda: (R3["err"], sorted(rows_of(R3, "failed")), GVS(R3), len(R3o["charges"])))
check("9j ... the line says GV was not the cause; after TWO such visits no further visit gets GV in the run (the reason stands in the line, for William); nothing is held, and such a batch pauses nothing",
      lambda: cline(R3) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + "; 2 visit(s) refused with GV and without it as well (GV was not the cause)" + NOH + STOPPED % WHY_TWICE + FORW]
      and counts(R3, gv_not_cause=2) and ("'%s': 2" % ci.CENSUS_NOT_CAUSE) in done(R3) and hist([(DATED, R3["reg"])]) == (False, "", ""), lambda: (cline(R3), done(R3)[:400]))
R4 = run(refuse_gv=True, partial=True)
check("9k THE ONE CASE - refused with GV while the chart already SHOWS a line of the visit: it is NOT sent a second time (a second send could double it) - one request, a failed row that names the visit AdvancedMD made, as for any such visit - and no further visit gets GV in the run",
      lambda: R4["err"] == "" and sorted(rows_of(R4, "failed")) == [KEYS[0]] and sorted(rows_of(R4)) == sorted(KEYS[1:]) and GVS(R4) == [True, False, False, False] and str(rows_of(R4, "failed")[KEYS[0]].get("empty_visit") or "").startswith("vst")
      and NOCENSUS(rows_of(R4, "failed")[KEYS[0]]) and NOCENSUS(rows_of(R4, "failed")[KEYS[0]]["info"]) and norm(R4["charges"][1:]) == norm(R0["charges"][1:]), lambda: (R4["err"], sorted(rows_of(R4, "failed")), GVS(R4)))
L4 = cline(R4)
check("9l ... and the line says so in plain words: the visit was NOT ENTERED - the line does NOT say that nothing is held - GV AT ENTRY STOPPED, for William; the counts keep it and the DONE line counts it",
      lambda: L4 == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOT_ENTERED + STOPPED % WHY_CHART + FORW] and "nothing is held" not in L4[0] and counts(R4, gv_without=2, gv_unsettled=1)
      and ("'%s': 1" % ci.CENSUS_UNSHOWN) in done(R4) and "GV AT ENTRY: refused with GV and NOT sent again without it pat5001 12/02/2026 - the chart shows part of it" in R4["out"], lambda: (L4, done(R4)[:300]))
R4b = run(refuse_gv=True, chart="fault"); R4c = run(refuse_gv=True, chart="raise")
check("9m ... the same when the chart CANNOT BE READ after the refusal - every answer a Fault, or every read an error: six reads over 30 seconds, then NOT sent a second time (an answer that is a Fault is never taken for an empty chart); the other visits go in",
      lambda: all(r["err"] == "" and sorted(rows_of(r, "failed")) == [KEYS[0]] and sorted(rows_of(r)) == sorted(KEYS[1:]) and GVS(r) == [True, False, False, False] and r["after"] == ["5001"] * 6 and r["waits"] == [1.0, 2.0, 4.0, 8.0, 15.0]
                  and cline(r) == L4 and "- the chart could not be read" in r["out"] and counts(r, gv_without=2, gv_unsettled=1) for r in (R4b, R4c)), lambda: [(r["err"], GVS(r), r["after"], r["waits"], cline(r)) for r in (R4b, R4c)])
R4d = run(refuse_gv=True, chart="flaky")
check("9n ... but one failed read does not leave a visit un-entered: two Fault answers, then the chart reads free - the visit goes in without GV, and the run is the run of 9f",
      lambda: R4d["err"] == "" and sorted(rows_of(R4d)) == sorted(KEYS) and R4d["reg"]["failed"] == [] and GVS(R4d) == [True, False, False, False, False] and R4d["after"] == ["5001"] * 3 and R4d["waits"] == [1.0, 2.0] and cline(R4d) == L2, lambda: (R4d["err"], GVS(R4d), R4d["after"], cline(R4d)))
R5 = run(refuse_gv=True, raise_second=True)
check("9o the second send (without GV) ends in a time-out: handled like an error of the first send - that visit is a failed row with the error, and the run goes on: every later visit is entered, without GV",
      lambda: R5["err"] == "" and sorted(rows_of(R5)) == sorted(KEYS[1:]) and len(R5["reg"]["failed"]) == 1 and R5["reg"]["failed"][0]["pid"] == "pat5001" and "read timed out" in R5["reg"]["failed"][0]["err"] and "ERR pat5001" in R5["out"]
      and GVS(R5) == [True, False, False, False, False] and norm(R5["charges"][2:]) == norm(R0["charges"][1:]) and NOCENSUS(R5["reg"]["failed"][0]), lambda: (R5["err"], sorted(rows_of(R5)), R5["reg"]["failed"], GVS(R5)))
check("9p ... nobody knows what AdvancedMD kept of it: the line says NOT ENTERED, not that nothing is held, and why GV at entry stopped, for William; the DONE line counts it",
      lambda: cline(R5) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOT_ENTERED + STOPPED % WHY_ERROR + FORW] and counts(R5, gv_without=2, gv_unsettled=1) and ("'%s': 1" % ci.CENSUS_UNSHOWN) in done(R5), lambda: (cline(R5), done(R5)[:300]))
RK = run(drop_gv=True)
check("9q AdvancedMD TAKES the visit but keeps no GV on its charge (the read-back shows it): the visit is in - it is not counted as entered with GV - GV at entry stops, and the line says it for William; nothing is held",
      lambda: RK["err"] == "" and sorted(rows_of(RK)) == sorted(KEYS) and RK["reg"]["failed"] == [] and GVS(RK) == [True, False, False, False] and len(RK["back"]) == 1
      and cline(RK) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOH + STOPPED % WHY_KEPT + FORW] and counts(RK, gv_without=2, gv_not_kept=1) and ("'%s': 1" % ci.CENSUS_NOT_KEPT) in done(RK)
      and "GV AT ENTRY NOT KEPT pat5001 12/02/2026" in RK["out"], lambda: (RK["err"], GVS(RK), RK["back"], cline(RK)))
RU = run(detail="fault"); RU2 = run(detail="none")
check("9r the read-back cannot be read (a Fault, or an answer without the charge): nothing is concluded - both visits go in with GV and are counted, GV at entry stays unproven, and the next visit with GV is read back again",
      lambda: all(r["err"] == "" and GVS(r) == [True, False, False, True] and len(r["back"]) == 2 and r["proven"] is False and cline(r) == [HEAD + " - GV at entry in this run: 2 visit(s)" + NOTYET + CARE1 + NOH] and counts(r, gv_visits=2, gv_without=1) for r in (RU, RU2)),
      lambda: [(r["err"], GVS(r), r["back"], cline(r)) for r in (RU, RU2)])
PRIOR_REFUSED = {"feed_import_20261110T1200Z.json": {"created": [], "skipped": [], "failed": [], "census": {"line": "CENSUS: x", "gv_refused": 1}}}
PRIOR_SHOWN = {"feed_import_20261101T1200Z.json": {"created": [], "skipped": [], "failed": [], "census": {"line": "CENSUS: x", "gv_visits": 3, "gv_shown": 1}}}
PRIOR_OLD = {"feed_import_20261015T1200Z.json": {"created": [], "skipped": [], "failed": [], "census": {"line": "CENSUS: x", "gv_unsettled": 1}}}
R9 = run(prior=PRIOR_REFUSED)
check("9s PAUSED: ten days after a batch in which AdvancedMD did not take a visit with GV (and GV at entry not proven) the run does not repeat the form - it is the run without the census, byte for byte - and the line says until when; this is no stop of this run, so nothing goes to the top",
      lambda: R9["err"] == "" and norm(R9["posts"]) == norm(R0["posts"]) and sorted(rows_of(R9)) == sorted(KEYS) and R9["how"] == "paused" and R9["back"] == []
      and cline(R9) == [HEAD + " - GV at entry " + PAUSED % ("12/10/2026", "11/10/2026") + "; 3 visit(s) of a hospice chart entered without GV (GV at entry stopped or paused 3)" + NOH] and counts(R9, gv_without=3), lambda: (R9["err"], cline(R9)))
R10 = run(prior=PRIOR_SHOWN); R11 = run(prior=dict(PRIOR_SHOWN, **PRIOR_REFUSED)); R12 = run(prior=PRIOR_OLD)
check("9t PROVEN by an earlier batch's register: GV goes in and nothing is read back - also when a later batch counted a refusal (proven comes first); and a pause is over after 30 days: the form is tried again, and read back",
      lambda: all(r["err"] == "" and GVS(r) == [True, False, False, True] and r["back"] == [] and cline(r) == [HEAD + " - GV at entry in this run: 2 visit(s)" + CARE1 + NOH] and counts(r, gv_visits=2, gv_without=1) for r in (R10, R11))
      and GVS(R12) == [True, False, False, True] and len(R12["back"]) == 1 and cline(R12) == L1, lambda: [(r["err"], GVS(r), r["back"], cline(r)) for r in (R10, R11, R12)])
S1 = run(argv=("--limit", "1"), reg=DATED); S2 = run(keep_reg=True, keep_copy=True, reg=DATED)
check("9u a SECOND START of the same batch adds to the batch's counts and says what the first start did: the first entered one visit with GV (proven), the second the rest - with GV, not read back again",
      lambda: S1["err"] == S2["err"] == "" and sorted(rows_of(S1)) == [KEYS[0]] and sorted(rows_of(S2)) == sorted(KEYS) and GVS(S1) == [True] and GVS(S2) == [False, False, True] and len(S1["back"]) == 1 and S2["back"] == []
      and cline(S1) == [HEAD + " - GV at entry in this run: 1 visit(s)" + PROVED + NOH] and counts(S1, gv_visits=1, gv_shown=1)
      and cline(S2) == [HEAD + " - GV at entry in this run: 1 visit(s)" + CARE1 + "; earlier start(s) of this batch: 1 visit(s) entered with GV" + NOH] and counts(S2, gv_visits=2, gv_shown=1, gv_without=1), lambda: (S1["err"], S2["err"], cline(S1), cline(S2), S2["reg"].get("census")))
T1 = run(refuse_gv=True, partial=True, reg=DATED); T2 = run(keep_reg=True, keep_chart=True, reg=DATED)
check("9v a second start after a start that left a visit NOT ENTERED: GV at entry is paused (this batch's own counts), and the second start's line still does not say that nothing is held - it names the visit of the earlier start, for William; the counts stay",
      lambda: T1["err"] == T2["err"] == "" and cline(T1) == L4 and T2["charges"] == [] and T2["how"] == "paused"
      and cline(T2) == [HEAD + " - GV at entry " + PAUSED % ("12/20/2026", "11/20/2026") + EARLIER % 1 + FORW]
      and "nothing is held" not in cline(T2)[0] and counts(T2, gv_without=2, gv_unsettled=1), lambda: (T1["err"], T2["err"], cline(T2), T2["reg"].get("census")))
for _label, _kw, _want in (("the practice database cannot be reached and there is no saved copy", {"census": {"why": DOWN}}, NOT_READ % DOWN), ("the census view is empty", {"census": []}, NOT_READ % "the census view is empty"),
                           ("the helper does not load", {"text": "def census(:\n"}, "CENSUS: not read (SyntaxError)" + NONE_), ("the helper raises when asked", {"text": "def census(): raise KeyError('x')\n"}, "CENSUS: not read (KeyError)" + NONE_),
                           ("the census lists none of the batch's charts", {"census": [{"chart_id": "pat9", "hospice": True, "hospice_since": "2026-11-01"}]}, "CENSUS: 1 chart(s) on the practice census, 1 on hospice (the practice database) - GV at entry in this run: 0 visit(s)" + NOTYET + NOH),
                           ("hospice began after every visit of the batch", {"census": [dict(x, hospice_since="2026-12-04") for x in HOSPICE]}, HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + NOH)):
    _r = run(**_kw)
    check("9w %s: the run is the run without the census - the same requests byte for byte, the same four visits entered, none failed, nothing read back - and the line says why" % _label,
          lambda: _r["err"] == "" and norm(_r["posts"]) == norm(R0["posts"]) and sorted(rows_of(_r)) == sorted(KEYS) and _r["reg"]["failed"] == [] and [NOKEYS(rows_of(_r)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS]
          and cline(_r) == [_want] and counts(_r) and _r["back"] == [], lambda: (_r["err"], cline(_r), len(_r["posts"]), len(R0["posts"])))
R6 = run(); R7 = run(census={"why": DOWN}, keep_copy=True)
check("9x the practice database down in the NEXT start, the copy of the last read in the workspace: the visits of the hospice charts still go in with GV (their dates of service are not after the copy's day), and the line names the copy",
      lambda: R7["err"] == "" and GVS(R7) == [True, False, False, True] and cline(R7) == ["CENSUS: 5 chart(s) on the practice census, 4 on hospice (the saved copy of 2026-12-05) [the copy answers for dates of service up to its own day] [%s] - GV at entry in this run: 2 visit(s)" % DOWN + PROVED + CARE1 + NOH], lambda: (R7["err"], cline(R7)))
R8 = run(argv=("--dry",))
check("9y a dry run sends no visit, reads nothing back and writes no register - and its line says what a live run WOULD do: two visits with GV, one hospice visit without; the DONE line counts them as a dry run's",
      lambda: R8["err"] == "" and R8["reg"] is None and not any("addvisit" in b or "updvisitwithnewcharges" in b for b in R8["posts"]) and R8["out"].count("\nDRY ") + R8["out"].startswith("DRY ") == 4 and R8["back"] == []
      and cline(R8) == [HEAD + " - a live run would enter 2 visit(s) with GV; 1 visit(s) of a hospice chart would go in without GV (care management 1)" + NOH]
      and ("'%s': 2" % ci.CENSUS_DRY) in done(R8) and ("'%s': 1" % ci.CENSUS_DRY_WITHOUT) in done(R8) and ci.CENSUS_COUNT not in done(R8) and ci.CENSUS_WITHOUT not in done(R8), lambda: (R8["err"], cline(R8), done(R8)[:400]))
ALL9 = [R0, R1, R2, R3, R3o, R4, R4b, R4c, R4d, R5, RK, RU, RU2, R9, R10, R11, R12, S1, S2, T1, T2, R6, R7, R8]      # twenty-four starts
HELD9 = [R4, R4b, R4c, R5, T1, T2]                                                                                # ... six of them with a visit that was not entered
check("9z1 in every one of these starts the import ended by itself (no start raised) and printed exactly ONE line that starts 'CENSUS' - no word about a single visit starts that way",
      lambda: all(r["err"] == "" and len(cline(r)) == 1 and len([l for l in r["out"].splitlines() if l.startswith("CENSUS")]) == 1 for r in ALL9))
check("9z2 the line says that nothing is held in every start but the six that left a visit un-entered - there it says NOT ENTERED instead, never both; and a line that is for William ends with those words",
      lambda: all(("nothing is held for the census" in cline(r)[0]) != ("NOT ENTERED" in cline(r)[0]) for r in ALL9) and [r for r in ALL9 if "NOT ENTERED" in cline(r)[0]] == HELD9
      and all(cline(r)[0].endswith("nothing is held for the census") or cline(r)[0].endswith(FORW) for r in ALL9) and all(cline(r)[0].endswith(FORW) for r in HELD9))
check("9z3 nothing AdvancedMD said in a refusal is in a line the census printed, and no register row of any start carries a census key: the register keeps the ONE line and the counts",
      lambda: not any(NAME in l or "not accepted" in l for r in ALL9 for l in r["out"].splitlines() if l.startswith(("CENSUS", "GV AT ENTRY"))) and not any(NAME in json.dumps((r["reg"] or {}).get("census")) for r in ALL9)
      and all(NOCENSUS(x) and NOCENSUS(x.get("info") or {}) for r in ALL9 if r["reg"] for k in ("created", "failed", "skipped") for x in r["reg"].get(k, [])) and all("mcode713" not in json.dumps(r["reg"]) for r in ALL9 if r["reg"]))
# the longest line the import can make: every count large, every note there, a second start, a visit not entered then and now, GV stopped
class _Long:
    def line(self, c=None, did="", held=False):
        return CA.line({"ok": True, "source": "the saved copy", "read_on": "2026-12-05", "as_of": "2026-12-04", "total": 20000, "hospice": 20000, "nostart": 20000, "note": "the census view answered more than %d bytes - that is not a census" % CA.MAX_BYTES}, did=did, held=held)
def long_line(why, how="stopped", m=None):
    census_off(); ci.CENSUS["m"] = m or _Long(); ci.CENSUS["n"].update(gv=9999, shown=1, refused=9999, not_cause=9999, unsettled=9999, not_kept=9999, without={"care": 9999, "report": 9999, "stop": 9999}); ci.CENSUS["off"] = why; ci.CENSUS["how"] = how
    return ci.census_line(False, {"gv_visits": 9999, "gv_refused": 9999, "gv_not_kept": 9999, "gv_unsettled": 9999})
ALLWHYS = sorted(set(re.findall(r'_census_stop\("([^"]*)"', _read(REL_IMPORT)))); WHYS = [w for w in ALLWHYS if not w.startswith("paused until ")]      # every reason the import can give for GV at entry stopping in a run - read from its own text
LONG = {w: long_line(w.replace("%d", "2"))[0] for w in WHYS}; SHAPE = r"CENSUS: [A-Za-z0-9 _,.;:()\[\]'+=/-]{1,890}"
TAIL = (" - 9999 VISIT(S) OF A HOSPICE CHART NOT ENTERED: AdvancedMD refused each with GV, what it kept is not known, so none was sent again (see the failed rows of this batch)"
        + EARLIER % 9999 + STOPPED + FORW)
check("9z4 THE LINE IS NEVER CUT AT ITS END: the longest line the import can make - for every reason GV at entry can stop - is no longer than the digest prints (890 characters), is of the shape the digest prints, and keeps what is for William whole at its end; what is too long loses words in its MIDDLE",
      lambda: len(WHYS) == 5 and len(ALLWHYS) == 6 and ci.CENSUS_LINE_MAX == 890 and all(len(l) <= 890 and re.fullmatch(SHAPE, l) and l.endswith(TAIL % w.replace("%d", "2")) and " ... - 9999 VISIT(S)" in l and "nothing is held" not in l for w, l in LONG.items())
      and WHYS == sorted(x.replace("2 visits", "%d visits") for x in (WHY_TOOK, WHY_CHART, WHY_ERROR, WHY_KEPT, WHY_TWICE)), lambda: (WHYS, [(len(l), l[-330:]) for l in LONG.values()][:1]))
check("9z5 ... the paused line fits too, a short line is not touched, and what the import keeps of the line (900 characters at most) never bites",
      lambda: (lambda l: len(l) <= 890 and re.fullmatch(SHAPE, l) and l.endswith(TAIL.replace(STOPPED, "")))(long_line(PAUSED % ("12/10/2026", "11/10/2026"), "paused")[0]) and all(len(cline(r)[0]) < 890 and " ..." not in cline(r)[0] and re.fullmatch(SHAPE, cline(r)[0]) for r in ALL9)
      and "str(_cl)[:900]" in _read(REL_IMPORT))
_bad = types.SimpleNamespace(line=lambda **k: 1 / 0); _f1 = long_line("x", m=_bad); census_off(); ci.CENSUS["m"] = _bad; _f0 = ci.census_line(False, None)
_f2 = ci.census_line(False, {"line": "x", "gv_shown": 1, "gv_refused": 2, "gv_unsettled": 3, "gv_visits": True, "gv_not_kept": "4", "other": 5, "gv_without": -1})
check("9z6 a line that cannot be built at all (the helper's line raises): the import still has a line - it never says that nothing is held when this batch left a visit un-entered - and the counts an earlier start left are kept (the proof and the pause are read from them)",
      lambda: _f1 == ("CENSUS: the line could not be built - 19998 VISIT(S) OF A HOSPICE CHART NOT ENTERED - for William", {"gv_visits": 9999, "gv_refused": 9999, "gv_not_kept": 9999, "gv_unsettled": 19998})
      and _f0 == ("CENSUS: the line could not be built", {}) and _f2 == ("CENSUS: the line could not be built - 3 VISIT(S) OF A HOSPICE CHART NOT ENTERED - for William", {"gv_shown": 1, "gv_refused": 2, "gv_unsettled": 3})
      and all(re.fullmatch(SHAPE, x[0]) for x in (_f1, _f0, _f2)), lambda: (_f1, _f0, _f2))
census_off()

# ---- 10. the feed digest prints the import's line from its register -------------------------------------------------------------------------
RSRC = _read(REL_REPORT); _i = RSRC.index('try:\n    _cx0 = reg.get("census")'); BLOCK = RSRC[_i:RSRC.index("\n# place of service in the nursing buildings", _i)]
def digest(reg):
    body, top = [], []
    exec(compile(BLOCK, "census block of claimocity_report.py", "exec"), {"reg": reg, "re": re, "L": body.append, "_T": lambda s_: top.append(s_)})
    return body, top
TOP = lambda r: digest(r["reg"])[1]; PC = "The practice census"
check("10a the digest prints the register's census line as one body line, word for word - for every line the runs above made", lambda: all(digest(r["reg"])[0] == ["- " + cline(r)[0]] for r in ALL9 if r["reg"]) and digest(R1["reg"]) == (["- " + L1[0]], []), lambda: [digest(r["reg"]) for r in ALL9 if r["reg"]][:2])
check("10b GV AT ENTRY STOPPED IN THIS RUN also stands at the TOP OF THE REPORT, for William - for each way it can stop without a visit left un-entered",
      lambda: TOP(R2) == [PC + STOPPED % WHY_TOOK + FORW] and TOP(R3) == [PC + STOPPED % WHY_TWICE + FORW] and TOP(RK) == [PC + STOPPED % WHY_KEPT + FORW] and TOP(R4d) == TOP(R2), lambda: (TOP(R2), TOP(R3), TOP(RK)))
check("10c a visit NOT ENTERED stands at the top with everything behind it - also the second start's line, which names the visit an earlier start left",
      lambda: TOP(R4) == TOP(R4b) == TOP(R4c) == TOP(T1) == [PC + NOT_ENTERED + STOPPED % WHY_CHART + FORW] and TOP(R5) == [PC + NOT_ENTERED + STOPPED % WHY_ERROR + FORW]
      and TOP(T2) == [PC + EARLIER % 1 + FORW]
      and digest({"census": {"line": LONG[WHY_ERROR]}})[1] == [PC + TAIL % WHY_ERROR] and digest({"census": {"line": _f1[0]}})[1] == [PC + " - 19998 VISIT(S) OF A HOSPICE CHART NOT ENTERED - for William"], lambda: (TOP(R4), TOP(R5), TOP(T2)))
check("10d a run with nothing for William puts nothing at the top: the census off, GV entered, GV proven, GV paused, a second start, a dry run's line",
      lambda: [TOP(r) for r in (R0, R1, RU, R9, R10, R11, R12, S1, S2, R6, R7)] == [[]] * 11 and digest({"census": {"line": cline(R8)[0]}}) == (["- " + cline(R8)[0]], []))
SHAPELESS = "- CENSUS: the import's census line is not of a shape this digest prints - read census in the import register."
check("10e a register from before 12/5/2026 (no census key): nothing is printed. A census entry with no line this digest prints - no table, no text, a line break, a tag, a quote, an address sign, too long: ONE fixed line says so, the line itself is never printed, and nothing raises",
      lambda: digest({}) == ([], []) and [digest(x) for x in ({"census": None}, {"census": "x"}, {"census": {}}, {"census": {"line": 5}}, {"census": {"line": None}}, {"census": []})] == [([SHAPELESS], [])] * 6
      and [digest({"census": {"line": x}}) for x in ("census: x", "CENSUS:x", "X CENSUS: y", "CENSUS: a\nb", "CENSUS: <b>", 'CENSUS: "x"', "CENSUS: a@b", "CENSUS: a|b", "CENSUS: " + "x" * 891, "CENSUS: ")] == [([SHAPELESS], [])] * 10)
check("10f ... and the batch's COUNTS still put what is for William at the top when the line cannot be printed: a visit not entered, a refusal, a modifier that was not kept",
      lambda: digest({"census": {"line": "bad\nline", "gv_unsettled": 2, "gv_refused": 1, "gv_not_kept": "x"}}) == ([SHAPELESS], [PC + " - the register of this batch counts 2 visit(s) of a hospice chart NOT ENTERED after AdvancedMD refused them with GV, 1 entered without GV after such a refusal and 0 taken without the modifier; its line could not be printed - read census in the import register - for William"])
      and digest({"census": {"gv_not_kept": 3}})[1][0].startswith(PC + " - the register of this batch counts 0 visit(s)") and digest({"census": {"line": "x", "gv_visits": 9, "gv_shown": 1, "gv_without": 4, "gv_not_cause": 2}}) == ([SHAPELESS], []))
check("10g with a register that is not a table the digest gets ONE fixed line and goes on - a line that claims nothing about what was held", lambda: digest(None) == (["- CENSUS: the practice census's line could not be built - read census in the import register."], []))

# ---- 11. the texts the scheduled runs read: the census is read, never waited for ------------------------------------------------------------
WORDS = ('"all billing runs should check in with this current practice census database when billing for example to know if they are on hospice they will need a gv modifier added, '
         'i dont want anything in this to hold up billing codes though"')
CMD = "`cd /home/claude/effinger-billing-backend && python3 scripts/helpers/census_advice.py refresh`"
GREP = "`grep -h '^CENSUS: ' logs/claimocity_<stamp>_*.log`"
T = {k: _read("nightly/live/%s.txt" % k) for k in ("columns", "billing_button", "cascade", "feed_daily")}; STEP = _read("nightly/claimocity_feed_step.md"); RULES = _read("practices/ehpa/rules.md"); LIVE_README = _read("nightly/live/README.md")
def para(text, start="PRACTICE CENSUS - READ, NEVER WAITED FOR"): return next((l for l in text.split("\n") if l.startswith(start)), "")
PARA = para(T["columns"]); FLAGS = T["feed_daily"].rstrip("\n").split("\n")[-1]
check("11a the six-hourly run and the Billing Button carry the SAME paragraph, a line of its own between the FEED paragraph and 'WORK EVERY RUN' - William's words, the ONE read-only command, its line into the report",
      lambda: PARA != "" and PARA == para(T["billing_button"]) and all(T[k].count("PRACTICE CENSUS - READ, NEVER WAITED FOR") == 1 and ("\n\n" + para(T[k]) + "\n\nWORK EVERY RUN, in order - ") in T[k] for k in ("columns", "billing_button"))
      and WORDS in PARA and CMD in PARA and "Its ONE line (it starts 'CENSUS:') goes into the report and the digest word for word" in PARA)
check("11a2 ... and it says what the import really does with the census: GV on the visit lines of a hospice chart's visit - NOT on a visit with a care-management code, NOT on a visit with a reporting line until GV at entry is proven, on none after GV at entry stopped or while it is paused",
      lambda: all(s in PARA for s in ("ENTERS a visit of a chart the census shows on hospice on the date of service with modifier GV on its visit lines", "NOT a visit with a care-management code (William's 10/15/2026 rule writes a care-management claim that carries GV off at its first denial, so GV is not put on one at entry)",
              "NOT a visit with a reporting line (1123F / M0004) until GV at entry is proven (the first visit entered with GV is read back)", "and none after GV at entry stopped or while it is paused: those visits go in exactly as before 12/5/2026, and the import's line counts them")))
check("11b ... that nothing is held: no charge held, skipped, delayed, voided, kept in Charge Review or put on a card; no waiting for a GV/GW decision; a refused GV = the same visit again without it; a helper that fails is one report line",
      lambda: all(s in PARA for s in ("WHAT IT NEVER DOES: no charge is held, skipped, delayed, voided, kept in Charge Review or put on a card because of the census, and nobody waits for a GV/GW decision",
              "every charge goes exactly as it would without the census", "AdvancedMD refuses a visit with GV = the import sends the same visit again without GV in the same run", "a hospice denial is answered by GV + rebill as before",
              "The helper missing or failing = one report line ('CENSUS: not read this run - nothing is held for the census') and go on.")))
check("11b2 ... and, in plain words, THE ONE CASE in which a visit does not go in because GV was on it: the import's line then says NOT ENTERED instead of 'nothing is held' - and both that and a stop of GV at entry go to the top of the report",
      lambda: all(s in PARA for s in ("THE ONE CASE IN WHICH A VISIT DOES NOT GO IN BECAUSE GV WAS ON IT - the import's line then says 'NOT ENTERED' instead of 'nothing is held': AdvancedMD refused the visit with GV and the chart could not be shown free of it (or the second send ended in an error), so the import did NOT send it a second time",
              "it stands among the visits whose entry did NOT FINISH at the top of the feed digest, for William to look at in AdvancedMD", "'NOT ENTERED' and 'GV AT ENTRY STOPPED IN THIS RUN' in the import's line go to the TOP OF THE REPORT.")))
check("11c the nightly cascade carries its own paragraph before STEP 1 - the same words of William, the same command, 'It NEVER holds' - and says that a care-management claim gets no GV at entry",
      lambda: T["cascade"].count("PRACTICE CENSUS - READ, NEVER WAITED FOR") == 1 and ("\n\n" + para(T["cascade"]) + "\n\nSTEP 1 - Pre-claim check:") in T["cascade"] and WORDS in para(T["cascade"]) and CMD in para(T["cascade"])
      and "It NEVER holds: no claim is held, skipped, delayed, voided or put on a card because of the census, and nobody waits for a GV/GW decision" in para(T["cascade"]) and "= one report line and go on." in para(T["cascade"])
      and "never on a visit with a care-management code: a care-management claim gets GV only the way it did before 12/5/2026, after a hospice denial" in para(T["cascade"]))
check("11d the feed's daily text says it in STANDING FLAGS (its last line): what goes in with GV and what does not, that nothing is held, how the run finds the import's ONE line - and the one case, which goes to the top",
      lambda: FLAGS.startswith("STANDING FLAGS: ") and ("THE PRACTICE CENSUS IS READ, NEVER WAITED FOR (William 12/5/2026: " + WORDS + ")") in FLAGS and "Nothing is held, skipped, delayed or voided because of the census" in FLAGS
      and all(s in FLAGS for s in ("NOT a visit with a care-management code", "NOT a visit with a reporting line (1123F / M0004) until GV at entry is proven", "The import's ONE line that starts 'CENSUS: ' (" + GREP + "; the feed digest carries it too)",
              "'GV AT ENTRY STOPPED IN THIS RUN' in it goes to the top, and so does 'NOT ENTERED' - the ONE case in which a visit does not go in because GV was on it", "the line then does not say that nothing is held",
              "the visit is among the visits whose entry did NOT FINISH - for William to look at in AdvancedMD"))
      and "the import's 'CENSUS:' line word for word (the practice census, 12/5/2026 - STANDING FLAGS)" in T["feed_daily"])
check("11e the feed runbook says the same in its charge-entry sentence and in its report step - the census sentence stands before the DEATH CHECK sentence, and the sentences behind it are whole",
      lambda: ("modifier GV on the visit lines of a visit whose chart the practice census shows on hospice on the date of service (William 12/5/2026: " + WORDS) in STEP
      and "a visit AdvancedMD refuses with GV is sent again without it; a visit with a care-management code never gets GV at entry, a visit with a reporting line only once GV at entry is proven; no register row names the census - the run's line and counts stand under census in the import register; the one case in which a refused visit is not sent again is in (f))" in STEP
      and ("H holds (facesheets), D already in AMD'. A line that starts 'CENSUS: ' in the import's log (12/5/2026, the practice census - " + GREP + "; the feed digest carries it too) goes into the report word for word") in STEP
      and "The census asks for no hold; 'GV AT ENTRY STOPPED IN THIS RUN' in the line goes to the top, and so does 'NOT ENTERED' - the one case in which a visit did not go in because GV was on it" in STEP
      and "so it was not sent a second time and the line does not say that nothing is held; that visit is one of the visits whose entry did NOT FINISH (below). A line 'DEATH CHECK: " in STEP
      and STEP.count("has the line below). A line 'DEATH DAY UNKNOWN: ...'") == 1 and STEP.count("A line that starts 'CENSUS: '") == 1)
check("11f the one-patient hospice hold that stood in the standing flags of two prompts is gone - no live text tells a run to hold a hospice patient for a GV/GW direction any more",
      lambda: not any(re.search(r"do not bill without William's GV/GW direction|is on hospice - do not bill", t) for t in list(T.values()) + [STEP])
      and all(("STANDING FLAGS: a patient on hospice is billed with modifier GV and is never held for a GV/GW decision (rules.md 9/20/2026 and 12/5/2026 - the PRACTICE CENSUS paragraph; the one-patient hospice hold that stood here is superseded); never send hospitalizationto;") in T[k] for k in ("columns", "billing_button")))
check("11g no live text names a verdict of the gate that was not merged (a HOLD for the census, 'never release or create'), and none names a register key the import does not write (census_gv, gv_charts) or greps the log for less than the line's own start",
      lambda: not any(re.search(r"HOLD_CCM|HOLD_HOSPICE|HOLD_REMOVED|NO_CCM_HOSPICE|census_gate|census_gv|gv_charts|grep -h '\^CENSUS'", t) for t in list(T.values()) + [STEP, LIVE_README, RULES, _read(REL_IMPORT), RSRC, SRC]))
LAST_RULE = RULES.rstrip("\n").split("\n")[-1]
check("11h the standing rule is the newest line of rules.md: William's words, GV at entry, the three kinds of hospice visit that go in without it, never a hold, what follows a denial as before - and the one case, said plainly",
      lambda: LAST_RULE.startswith("- (12/5/2026, William in chat, STANDING for every billing task, the charge feed and all billing operations) THE PRACTICE CENSUS IS READ, NEVER WAITED FOR: " + WORDS + ".")
      and all(s in LAST_RULE for s in ("goes in with modifier GV (mcode713) on its visit lines", "and never for a day after the day the census was read", "THREE KINDS OF HOSPICE VISIT GO IN WITHOUT GV, exactly as before 12/5/2026, and the run's line counts them",
              "(1) a visit with a CARE-MANAGEMENT code", "until he says so they get none", "(2) a visit with a reporting line (1123F / M0004) until GV at entry is PROVEN", "(3) every visit after GV at entry stopped in a run, and every visit while it is paused (30 days after a batch in which AdvancedMD did not take a visit with GV, as long as GV at entry is not proven)",
              "The census NEVER holds, skips, delays or voids a charge and never asks William for a GV/GW decision", "the run's line that starts 'CENSUS: ' says so", "a visit AdvancedMD refuses with GV is sent again without it in the same run",
              "a hospice denial is then answered by GV + rebill (9/20/2026)", "written off (10/15/2026)", "THE ONE CASE in which a visit does not go in because GV was on it: AdvancedMD refuses it with GV AND the chart then shows part of it or cannot be read for 30 seconds, or the second send ends in an error",
              "the run's line says NOT ENTERED instead of 'nothing is held'", "No register row says that a chart is on hospice: the import register keeps the run's one line and its counts only.", "scripts/helpers/census_advice.py", "tools/selftest/test_census_advice.py")))
check("11i every text names the command the same way, the helper it names is in scripts/helpers, and the texts name no option the helper does not have",
      lambda: all(CMD in T[k] for k in ("columns", "billing_button", "cascade")) and os.path.isfile(HELPER) and not re.search(r"census_advice\.py[^`\n]{0,40}--", "".join(T.values()) + STEP))
MIR = _read("tools/mirror/mirror.py")
check("11j the mirror never lets an older workspace copy go back over the census versions: each of the three helpers has a sentence only its census version carries",
      lambda: all(('"%s": %s' % (n, json.dumps(m) if "'" in m else "'%s'" % m)) in MIR or ('"%s": "%s"' % (n, m)) in MIR for n, m in (("claimocity_report.py", "GV AT ENTRY STOPPED IN THIS RUN"),))
      and '"claimocity_import.py": \'CENSUS_HELPER = "census_advice.py"\'' in MIR and '"census_advice.py": \'CENSUS_ADVICE_VERSION = "%s"\'' % CA.CENSUS_ADVICE_VERSION in MIR
      and 'CENSUS_HELPER = "census_advice.py"' in _read(REL_IMPORT) and "GV AT ENTRY STOPPED IN THIS RUN" in RSRC and ('CENSUS_ADVICE_VERSION = "%s"' % CA.CENSUS_ADVICE_VERSION) in SRC)
def codes_of(rel, name):
    """the set a helper's source gives a name at its top level - read from the text, nothing is loaded or run"""
    for node in ast.parse(_read(rel)).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets): return set(ast.literal_eval(node.value))
    return None
check("11k 'care management' is ONE list: the codes that get no GV at entry are exactly the codes the denial engine writes off with GV (working_denials.CCM_CODES) and the aging pages call care management (aging_refresh.CCM, both copies) - a code added in one place and not the other fails here",
      lambda: set(ci.CENSUS_NO_GV) == codes_of("scripts/helpers/working_denials.py", "CCM_CODES") == codes_of("scripts/helpers/aging_refresh.py", "CCM") == codes_of("tools/button/aging_refresh.py", "CCM") and len(ci.CENSUS_NO_GV) == 12 and set(ci.CCM) <= set(ci.CENSUS_NO_GV),
      lambda: (sorted(ci.CENSUS_NO_GV), codes_of("scripts/helpers/working_denials.py", "CCM_CODES"), codes_of("scripts/helpers/aging_refresh.py", "CCM"), codes_of("tools/button/aging_refresh.py", "CCM")))
check("11l the numbers the texts name are the numbers of the code: the helper's 30 seconds by the clock (20 for its one read), the 30 seconds of chart reads after a refusal, the 30 days of a pause, the 14 days a saved copy answers, two visits refused both ways, the 890 characters of the line",
      lambda: (CA.HARD_LIMIT, CA.TIMEOUT, CA.KEEP_DAYS) == (30, 20, 14) and sum(ci.CENSUS_WAITS) == 30.0 and len(ci.CENSUS_WAITS) == 5 and (ci.CENSUS_PAUSE_DAYS, ci.CENSUS_TWICE, ci.CENSUS_LINE_MAX) == (30, 2, 890)
      and "it waits no longer than 30 seconds and always ends with exit 0" in PARA and "it waits no longer than 30 seconds and always ends with exit 0" in para(T["cascade"]) and "cannot be read for 30 seconds" in LAST_RULE and "{1,890}" in RSRC
      and ci.CENSUS_NO_HOLD == CA.NO_HOLD == "nothing is held for the census")

# ---- 12. privacy and the checkout ------------------------------------------------------------------------------------------------------------
GATE = types.ModuleType("phi_gate_under_test"); GATE.__file__ = os.path.join(ROOT, "tools", "mirror", "phi_gate.py")
exec(compile(_read("tools/mirror/phi_gate.py"), GATE.__file__, "exec"), GATE.__dict__)      # the gate's text transform only: pure, no file, no network
for rel in (REL_HELPER, "tools/selftest/test_census_advice.py"):
    check("12a the privacy gate leaves %s exactly as it is (nothing in it reads as a patient's name, date or number)" % rel,
          lambda rel=rel: GATE.redact(_read(rel), {}, code=True) == _read(rel), lambda rel=rel: [(a, b) for a, b in zip(_read(rel).splitlines(), GATE.redact(_read(rel), {}, code=True).splitlines()) if a != b][:2])
PRINTED = ([LINE, M6["gv"][1], M6["asis"][1], M6b["down"][1], json.dumps(SNAP1)] + [cline(r)[0] for r in ALL9] + [json.dumps(r["reg"]["census"]) for r in ALL9 if r["reg"]] + list(LONG.values())
           + [l for r in ALL9 for l in r["out"].splitlines() if l.startswith("GV AT ENTRY")] + [x for r in ALL9 if r["reg"] for x in digest(r["reg"])[0] + digest(r["reg"])[1]])
check("12b ... and every census line a run printed here, every word about a single visit, the saved copy, the register's census entry and what the digest makes of it",
      lambda: len(PRINTED) > 80 and [s[:120] for s in PRINTED if GATE.redact(s, {}, code=False) != s] == [], lambda: (len(PRINTED), [s[:160] for s in PRINTED if GATE.redact(s, {}, code=False) != s][:3]))
os.chdir(ROOT)
check("nothing was written in the checkout", lambda: _git() == BEFORE, lambda: (_git(), BEFORE))
print("test_census_advice: %d checks, %d failed%s" % (N[0], len(FAILS), (" - " + "; ".join(FAILS))[:600] if FAILS else ""))
sys.exit(1 if FAILS else 0)
