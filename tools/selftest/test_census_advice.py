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
#       and reads of a row only chart_id, hospice, hospice_since, hospice_until and as_of, under exactly those names - a name, a
#       building or any other column a row carries reaches no printed line and no saved file; a number in another column is never
#       taken for a chart id, and a chart id the view writes as a bare number is not read (it may be the front desk's chart number:
#       only AdvancedMD's own spelling, pat12345, is a chart id);
#     - a view that cannot be believed is no census: one that names no day it was last brought up to date, and one that shows more
#       than half of 20 or more charts on hospice;
#     - GV is due on a date of service only when the census positively shows the chart on hospice that day: from the day hospice began
#       (the census's own day; when it names none, the first day this helper saw the chart on hospice - carried from run to run in the
#       saved copy while that copy is no older than 14 days) to the day it ended, never for a day after the day the census was read,
#       and - when the census was last brought up to date more than 14 days before it was read - never for a day after that day; a
#       chart no longer on hospice still gets GV for a visit inside the period the census gives, once that period has ended; a
#       placeholder day (1900) is no day;
#     - the feed import puts mcode713 on the visit lines of such a visit and never on the quality lines; a visit with a
#       care-management code gets it too (William's answer of 12/5/2026, given with the narrowing of the 10/15/2026 write-off to the
#       hospice denial, CO-B9 - the denial engine is checked here as well), a visit with a reporting line gets it only once GV at
#       entry is PROVEN; the first visit entered with GV is read back, and AdvancedMD showing GV on its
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
#     - THE TWO WAYS A VISIT THAT CARRIED GV IS NOT ENTERED, OR NOBODY KNOWS WHETHER IT IS, are said by the line itself: (a) AdvancedMD
#       refused it with GV and the chart then shows part of it or is not read free of it TWICE within a minute (up to five reads of the
#       WHOLE chart - every page of its history and the visit's own; an answer that is a Fault is NOT a read of the chart - it never
#       leads to a second send - and NO step of the import sends such a visit again, the reporting lines' own steps included), or the
#       second send ends in an error; (b) the send that carried GV ends in an error, or its answer names no charge. The line then
#       says NOT ENTERED (or MAY BE NOT ENTERED) and does NOT say that nothing is held, the digest puts it at the top, and GV at entry
#       rests for 30 days - also when it was proven before;
#     - the helper has two answers only ('GV' and 'as it is'), talks to nobody but the practice database, and the texts the scheduled
#       runs read say what the code does - the one-patient hospice hold that stood in two prompts is gone.
# Run: python3 tools/selftest/test_census_advice.py   (exit 1 on any failure; the last line says how many checks ran and how many failed)
import os, sys, io, re, ast, glob, json, time, types, shutil, atexit, inspect, tempfile, datetime, threading, contextlib, subprocess, importlib.util, urllib.error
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
    """what git sees changed in the checkout, the ignored and the untracked files too, each with its size and the time it was last written - a second change to a file that was
    already changed, or a file written into a folder git ignores, shows as well"""
    r = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--ignored", "--untracked-files=all"], capture_output=True, text=True, env=GIT_ENV)
    if r.returncode != 0: return "git status failed: %s" % r.stderr.strip()[:200]
    out = []
    for l in r.stdout.splitlines():
        p = l[3:].split(" -> ")[-1].strip().strip('"')
        try: st = os.stat(os.path.join(ROOT, p)); out.append("%s | %d %d" % (l, st.st_size, st.st_mtime_ns))
        except OSError: out.append(l + " | -")
    return "\n".join(out)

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
    r = [{"chart_id": C_(1), "hospice": True, "hospice_since": "2026-11-20", "hospice_until": None, "facility": BUILDING, "patient_name": NAME, "as_of": (DAY[0] - datetime.timedelta(days=1)).isoformat() + "T10:00:00Z"},      # the census was brought up to date the day before it is read
         {"chart_id": " Pat40002 ", "hospice": "t", "hospice_since": None, "hospice_until": None, "patient_name": NAME},          # on hospice, no start day on the census
         {"chart_id": C_(3).upper(), "hospice": False, "hospice_since": "2026-10-01", "hospice_until": "2026-10-31", "as_of": "2026-12-01"},      # was on hospice in October
         {"chart_id": C_(4), "hospice": False, "facility": BUILDING, "status": "On Hospice", "hospice_status": "hospice", "hospice_start": "2026-11-01", "hospice_election_date": "2026-11-01", "hospice_end": None, "updated_at": "2026-12-05"},      # never on hospice - whatever a column of another name says
         {"chart_id": C_(5), "hospice": "yes", "hospice_since": "12/01/2026"},                                                     # on hospice since 12/1, said with other spellings of yes and of a day
         {"chart_id": None, "hospice": True, "patient_id": "40099", "mrn": "40098"},                                               # no chart id: passed over
         {"chart_id": "MRN-" + "77", "hospice": True},                                                                             # not a chart id
         {"chart_id": str(40009), "hospice": True, "hospice_since": "2026-11-01"}]                                                 # a BARE NUMBER: it may be the front desk's chart number - not read
    for k, v in change.items(): r[int(k[1:]) - 1].update(v)
    return r
MANY = lambda n, h: [{"chart_id": "pat%d" % (41000 + i), "hospice": i < h, "hospice_since": "2026-11-01", "as_of": "2026-12-04"} for i in range(n)]      # a census of n charts, h of them on hospice
NOWS = os.path.join(TMP, "no_workspace_here")                                   # a billing workspace that is not there: nothing is saved, no copy answers
def read(rws=None, why="", ws=WS, **kw):
    return CA.census(force=True, fetcher=(lambda: (rws, why)), ws=ws, **kw)

# ---- 1. what the helper reads of a census row, and the day rule ----------------------------------------------------------------------
c = read(rows())
check("1a a census of 5 charts: 3 on hospice today, one of them with no start day on the census, 3 rows without a chart id written pat12345 passed over - the census is usable, and it keeps the day it was read",
      lambda: c["ok"] is True and c["source"] == "the practice database" and (c["total"], c["hospice"], c["nostart"], c["unread"]) == (5, 3, 1, 3) and c["as_of"] == "2026-12-04" and c["read_on"] == "2026-12-05", lambda: {k: v for k, v in c.items() if k != "charts"})
G = lambda n, d, cc=None: CA.gv_due(C_(n), d, cc if cc is not None else c)
check("1b hospice with a start day: no GV the day before, GV on the day and on every day up to the day the census was read - never for a day after it (nobody has looked at that day yet)",
      lambda: [G(1, x) for x in ("11/19/2026", "11/20/2026", "12/05/2026", "12/06/2026", "01/15/2027")] == [False, True, True, False, False])
check("1c hospice with NO start day on the census: GV only from the first day this helper saw the chart on hospice (today) - a visit dated before it goes as it is",
      lambda: [G(2, x) for x in ("11/01/2026", "12/04/2026", "12/05/2026", "12/06/2026")] == [False, False, True, False])
check("1d no longer on hospice, but the census gives both days: GV for a visit inside the period, none before or after it",
      lambda: [G(3, x) for x in ("09/30/2026", "10/01/2026", "10/31/2026", "11/01/2026", "12/05/2026")] == [False, True, True, False, False])
check("1e a chart not on hospice, a chart the census does not list, the number of ANOTHER column of a row with no chart id, and a chart id the view wrote as a BARE NUMBER (it may be the front desk's chart number - another patient's id in AdvancedMD): never GV",
      lambda: [G(4, "12/05/2026"), G(77, "12/05/2026"), CA.gv_due("pat40099", "12/05/2026", c), CA.gv_due("40098", "12/05/2026", c), CA.gv_due("pat40009", "12/05/2026", c), CA.gv_due("40009", "12/05/2026", c)] == [False] * 6 and "40009" not in c["charts"])
check("1f no other name for a column is guessed: a row that says hospice false stays not on hospice whatever its other columns say (status, hospice_status, hospice_start, hospice_election_date, hospice_end, updated_at); a row with NO hospice column is on the census and not on hospice",
      lambda: G(4, "12/05/2026") is False and "40004" not in c["charts"]
      and (lambda c2: (c2["total"], c2["hospice"], CA.gv_due(C_(8), "12/05/2026", c2), "40008" in c2["charts"]) == (6, 3, False, False))(read(rows() + [{"chart_id": C_(8), "status": "On Hospice", "hospice_status": True, "hospice_start": "2026-11-01", "hospice_election_date": "2026-11-01"}])))
check("1g the CALLER may ask about a chart as pat40001, 40001, PAT40001 or a number; the VIEW must write it as AdvancedMD does (pat40001 - capitals or not, blanks around it) - a bare number, a number with a point, more than 12 digits or anything else is no chart id",
      lambda: all(CA.gv_due(x, "11/20/2026", c) is True for x in (C_(1), "40001", " PAT40001 ", 40001)) and not any(CA.gv_due(x, "11/20/2026", c) for x in ("pat40001x", "40001-1", "x40001", "", None, "pat", 4.5, "pat40001.0", "40001.0"))
      and [CA.view_key(x) for x in ("pat40001", " PAT40001 ", "Pat0040001", "pat0", "40001", 40001, "pat", "pat40001.0", "pat" + "1" * 13, "patx1", "mrn40001", None, [], b"pat1")] == ["40001", "40001", "40001", "0"] + [""] * 10
      and [CA.chart_key(x) for x in ("pat" + "1" * 12, "1" * 12, "pat" + "1" * 13, "1" * 13, "40001.0", "pat 40001")] == ["1" * 12, "1" * 12, "", "", "", ""],
      lambda: ([CA.view_key(x) for x in ("pat40001", " PAT40001 ", "Pat0040001", "pat0", "40001", 40001, "pat", "pat40001.0", "pat" + "1" * 13, "patx1", "mrn40001", None, [], b"pat1")], [CA.chart_key(x) for x in ("pat" + "1" * 12, "1" * 12, "pat" + "1" * 13, "1" * 13, "40001.0", "pat 40001")]))
check("1h a date of service is read as 11/20/2026, 2026-11-20, 20261120 or a date - a day that does not read as a day (also one with a letter or a digit too many behind it) is never GV",
      lambda: all(CA.gv_due(C_(1), x, c) is True for x in ("11/20/2026", "2026-11-20", "20261120", "2026-11-20T08:00:00Z", D("2026-11-20"), datetime.datetime(2026, 11, 20, 9)))
      and not any(CA.gv_due(C_(1), x, c) for x in ("soon", "", None, "13/45/2026", 20261120.5, [], {}, "2026-11-205", "2026-11-20x", "11/20/20261", "202611201")))
check("1i an end day on a hospice row closes it: GV up to that day, none after - and the chart no longer counts as on hospice today. An END day written with a time of day is read as the day BEFORE (a time kept in UTC can lie one day late for an evening here): GV ends a day early, never a day late",
      lambda: (lambda c2: ([CA.gv_due(C_(1), x, c2) for x in ("12/01/2026", "12/02/2026")], c2["hospice"]) == ([True, False], 2))(read(rows(r1={"hospice_until": "2026-12-01"})))
      and (lambda c3: [CA.gv_due(C_(1), x, c3) for x in ("11/30/2026", "12/01/2026")] == [True, False])(read(rows(r1={"hospice_until": "2026-12-01T03:00:00Z"})))
      and [CA._end(x) for x in ("2026-12-01", "2026-12-01T03:00:00Z", "2026-12-01 03:00:00", datetime.datetime(2026, 12, 1, 3), D("2026-12-01"), "12/01/2026", "1900-01-01", None, "x")] == ["2026-12-01", "2026-11-30", "2026-11-30", "2026-11-30", "2026-12-01", "2026-12-01", None, None, None])
NOW3 = {"chart_id": C_(3), "hospice": True, "hospice_since": "2026-12-02"}      # the chart of the October stay is on hospice again
check("1j several rows for one chart: ONE row that says hospice on the day is enough - an ended stay in one row and a current stay in another are BOTH kept, whichever row comes first",
      lambda: all((lambda c2: ([CA.gv_due(C_(3), x, c2) for x in ("10/15/2026", "11/15/2026", "12/03/2026")], len(c2["charts"]["40003"]), c2["total"], c2["hospice"]) == ([True, False, True], 2, 5, 4))(read(x)) for x in (rows() + [NOW3], [NOW3] + rows())))
check("1k yes is true / 'true' / 't' / 'yes' / 1 - and nothing else (a row that says 'no', 0, 'false', nothing - or 'on', 'hospice', 'active', 'On Hospice' - is not on hospice)",
      lambda: [CA.yes(x) for x in (True, "true", "T", " yes ", "y", 1, "1")] == [True] * 7 and not any(CA.yes(x) for x in (False, "false", "no", 0, "0", None, "", "hospice?", 2, [], {}, "on", "hospice", "active", "On Hospice")))
check("1l a placeholder day (1900-01-01) is NO day: as a start day the chart counts as on hospice with no start day (GV from the first day seen, not from 1900); as an end day it closes nothing; as a row's own day it is not the census's day - and the year 2000 is a real year",
      lambda: (lambda c2: (c2["nostart"], [CA.gv_due(C_(1), x, c2) for x in ("11/20/2026", "12/04/2026", "12/05/2026")], c2["as_of"], "1900" in CA.line(c2)) == (2, [False, False, True], "2026-12-01", False))(read(rows(r1={"hospice_since": "1900-01-01", "hospice_until": "01/01/1900", "as_of": "1900-01-01"})))
      and (lambda c3: CA.gv_due(C_(3), "10/15/2026", c3) is False and "40003" not in c3["charts"])(read(rows(r3={"hospice_since": "1900-01-01"})))
      and (CA.REAL_YEAR, CA._iso("1999-12-31"), CA._iso("2000-01-01"), CA._iso("2019-06-30")) == (2000, None, "2000-01-01", "2019-06-30"))
check("1m the census's own day is the NEWEST as_of any row names - whichever row comes first; a day under another name (updated_at) is not read",
      lambda: c["as_of"] == "2026-12-04" and read(rows(r1={"as_of": "2026-11-30"}))["as_of"] == "2026-12-01" and read(rows(r1={"as_of": None}, r4={"as_of": "2026-11-29"}))["as_of"] == "2026-12-01")
ENDED = lambda until: read(rows(r3={"hospice_until": until}))
check("1n a row that no longer says hospice gives GV only for a stay that HAS ENDED: an end day after the day the census was read is a planned day, not the day the patient left - no GV for any day, and the chart does not count as on hospice; an end day ON the read day counts",
      lambda: (lambda c2: ([CA.gv_due(C_(3), x, c2) for x in ("10/15/2026", "12/05/2026")], c2["hospice"]) == ([False, False], 3))(ENDED("2026-12-06"))
      and (lambda c3: ([CA.gv_due(C_(3), x, c3) for x in ("10/15/2026", "12/05/2026", "12/06/2026")], c3["hospice"]) == ([True, True, False], 4))(ENDED("2026-12-05")))
STALE = read(rows(r1={"as_of": "2026-11-20"}, r3={"as_of": "2026-11-10"}))
check("1o a census nobody has brought up to date for MORE THAN 14 DAYS gives GV only for dates of service up to its own day - a patient who left hospice in between must not get GV on a new visit - and the line says so; at exactly 14 days, and with an own day after the read day, nothing changes",
      lambda: STALE["ok"] is True and STALE["as_of"] == "2026-11-20" and [CA.gv_due(C_(1), x, STALE) for x in ("11/20/2026", "11/21/2026", "12/05/2026")] == [True, False, False] and CA.gv_due(C_(3), "10/15/2026", STALE) is True
      and "(the practice database, census as of 2026-11-20) [the census was last brought up to date more than 14 days before it was read: GV only for dates of service up to that day]" in CA.line(STALE)
      and (lambda c2: CA.gv_due(C_(1), "12/05/2026", c2) is True and "brought up to date" not in CA.line(c2))(read(rows(r1={"as_of": "2026-11-21"}, r3={"as_of": None})))
      and (lambda c3: CA.gv_due(C_(1), "12/05/2026", c3) is True and CA.gv_due(C_(1), "12/06/2026", c3) is False and "brought up to date" not in CA.line(c3))(read(rows(r1={"as_of": "2026-12-20"}))), lambda: CA.line(STALE))
check("1p a census that does not say which day it was read, or names no own day, answers for NO day (the careful side)",
      lambda: [CA.gv_due(C_(1), "11/20/2026", dict(c, **x)) for x in ({}, {"read_on": None}, {"as_of": None}, {"read_on": "x"}, {"as_of": "soon"})] == [True, False, False, False, False])
check("1q the helper's own day is the clock's day (this test fixes the day everywhere else)", lambda: (lambda m, a: m.today() in (a, datetime.date.today()))(load("census_advice_clock", HELPER), datetime.date.today()))
check("1r a hospice answer with NO day to start from - no start day on the census and none carried from an earlier run - is NOT on hospice on any day: nobody knows since when",
      lambda: [CA._on([True, None, None, None], D(x)) for x in ("2026-11-01", "2026-12-05")] == [False, False] and CA._on([True, None, "2026-12-31", None], D("2026-12-05")) is False
      and CA._on([True, None, None], D("2026-12-05")) is False and CA._on([True, None, None, "2026-12-01"], D("2026-12-05")) is True)
BADEND1 = ("11/20/26", "Nov 20, 2026", "2026/11/20", "11/20/2026 4:30 PM", "20 Nov 2026", "2026-11-5", "soon")
check("1s a hospice row whose END day is written in a form this helper does not read (11/20/26, Nov 20, 2026, 2026/11/20, 11/20/2026 4:30 PM, ...) is never taken for a stay with no end: that row gives NO GV on any day, the chart does not count as on hospice and the line says how many such rows there were; an EMPTY end day, a placeholder end day (1900) and an end day that reads still work as before",
      lambda: all((lambda c2: [CA.gv_due(C_(1), x, c2) for x in ("11/20/2026", "11/25/2026", "12/05/2026")] == [False, False, False] and c2["badend"] == 1 and c2["hospice"] == 2
                   and "(the practice database, census as of 2026-12-04) [1 row(s) on hospice with an end day that does not read as a day: no GV for them; 3 row(s) without a chart id written pat12345 passed over]" not in CA.line(c2)
                   and "[3 row(s) without a chart id written pat12345 passed over; 1 row(s) on hospice with an end day that does not read as a day: no GV for them]" in CA.line(c2) and "11/20" not in CA.line(c2) and "Nov" not in CA.line(c2))(read(rows(r1={"hospice_until": u}))) for u in BADEND1)
      and (lambda c3: ([CA.gv_due(C_(1), x, c3) for x in ("11/20/2026", "12/05/2026")], c3["badend"], c3["hospice"], "end day" in CA.line(c3)) == ([True, True], 0, 3, False))(read(rows(r1={"hospice_until": "  "})))
      and (lambda c4: ([CA.gv_due(C_(1), x, c4) for x in ("11/20/2026", "12/05/2026")], c4["badend"]) == ([True, True], 0))(read(rows(r1={"hospice_until": "01/01/1900"})))
      and (lambda c5: ([CA.gv_due(C_(1), x, c5) for x in ("11/20/2026", "11/21/2026")], c5["badend"]) == ([True, False], 0))(read(rows(r1={"hospice_until": "11/20/2026"})))
      and (lambda c6: (CA.gv_due(C_(3), "10/15/2026", c6), c6["badend"], "40003" in c6["charts"]) == (False, 0, False))(read(rows(r3={"hospice_until": "Oct 31, 2026"}))),
      lambda: [(u, CA.line(read(rows(r1={"hospice_until": u})))) for u in BADEND1[:2]])
os.remove(SNAP); c = read(rows())
os.remove(SNAP); c = read(rows())

# ---- 2. the ONE line and the saved copy: counts only ------------------------------------------------------------------------------------
LINE = CA.line(c)
check("2a the line: counts, the source and the census's own day - and it ends with the words that nothing is held",
      lambda: LINE == "CENSUS: 5 chart(s) on the practice census, 3 on hospice (the practice database, census as of 2026-12-04) [1 on hospice with no start day on the census: GV from the first day the billing runs saw each on hospice] "
                      "[3 row(s) without a chart id written pat12345 passed over] - nothing is held for the census", LINE)
check("2b the line with what the caller's run did, in the caller's words - and when the caller says a visit was NOT entered (held), the line does not end with the words that nothing is held; the line of a run with no census carries the caller's words too",
      lambda: CA.line(c, did="GV at entry in this run: 2 visit(s)") == LINE[:-len(" - nothing is held for the census")] + " - GV at entry in this run: 2 visit(s) - nothing is held for the census"
      and CA.line(c, did="x", held=True) == LINE[:-len(" - nothing is held for the census")] + " - x" and "nothing is held" not in CA.line(c, held=True)
      and CA.line({"ok": False, "note": "x"}, did="y") == "CENSUS: not read (x) - every charge goes exactly as without the census; nothing is held for the census - y"
      and CA.line({"ok": False, "note": "x"}, did="y", held=True) == "CENSUS: not read (x) - every charge goes exactly as without the census - y", lambda: (CA.line(c, did="x"), CA.line(c, did="x", held=True), CA.line({"ok": False, "note": "x"}, did="y")))
check("2c the line names no chart, no person, no building and no hospice day", lambda: not re.search(r"4000\d|2026-11-20|2026-10|11/20|12/01", LINE) and NAME not in LINE and BUILDING not in LINE and "pat" not in LINE.replace("pat12345", ""))
SNAP1 = json.load(open(SNAP))
check("2d the saved copy is in the workspace's patient_db/ and holds only the charts with a hospice answer or period: chart ids, the answer, its two days and the first day seen",
      lambda: sorted(SNAP1) == ["as_of", "charts", "hospice", "read_on", "schema", "total", "view"] and (SNAP1["read_on"], SNAP1["as_of"]) == ("2026-12-05", "2026-12-04") and (SNAP1["total"], SNAP1["hospice"]) == (5, 3)
      and SNAP1["charts"] == {"40001": [[True, "2026-11-20", None, None]], "40002": [[True, None, None, "2026-12-05"]], "40003": [[False, "2026-10-01", "2026-10-31", None]], "40005": [[True, "2026-12-01", None, None]]}, SNAP1)
check("2e ... no name, no building and no other column of a census row is in the saved copy; nothing else was written in the workspace",
      lambda: NAME not in open(SNAP).read() and BUILDING not in open(SNAP).read() and "40004" not in open(SNAP).read() and "40009" not in open(SNAP).read() and "40099" not in open(SNAP).read() and sorted(os.listdir(WS)) == ["patient_db"] and os.listdir(os.path.join(WS, "patient_db")) == ["census_snapshot.json"])
check("2f patient_db/ is never in git (the saved copy cannot reach the repository)", lambda: subprocess.run(["git", "-C", ROOT, "check-ignore", "-q", "patient_db/census_snapshot.json"], env=GIT_ENV).returncode == 0)
PDB = os.path.join(WS, "patient_db"); _names = []; _rep = os.replace
def _spy(a, b): _names.append((a, b)); return _rep(a, b)
os.replace = _spy
try: read(rows()); read(rows())
finally: os.replace = _rep
check("2g the copy is written under a name of that save's OWN and then put in place in one step: two saves never write into one file, and none writes into the copy itself",
      lambda: len(_names) == 2 and _names[0][0] != _names[1][0] and all(b == SNAP and a.startswith(SNAP + ".%d." % os.getpid()) and a.endswith(".part") for a, b in _names) and os.listdir(PDB) == ["census_snapshot.json"], lambda: _names)
_old = os.path.join(PDB, "census_snapshot.json.111.aaaa.part"); _young = os.path.join(PDB, "census_snapshot.json.222.bbbb.part"); _other = os.path.join(PDB, "notes.part")
for _p in (_old, _young, _other): open(_p, "w").write("{}")
os.utime(_old, (time.time() - CA.PART_AGE - 60,) * 2)
def _fail(a, b): raise OSError("stand-in: the copy cannot be put in place")
os.replace = _fail
try: _c2h = read(rows())
finally: os.replace = _rep
check("2h a copy that cannot be put in place is taken away again - and the census is used all the same; a half-written copy an ended run left behind (older than an hour) is removed by the next save, a young one (another run's save in progress) and every other file stay",
      lambda: _c2h["ok"] is True and _c2h["source"] == "the practice database" and sorted(os.listdir(PDB)) == sorted(["census_snapshot.json", os.path.basename(_young), os.path.basename(_other)]) and CA.PART_AGE == 3600, lambda: (_c2h.get("ok"), sorted(os.listdir(PDB))))
for _p in (_young, _other): os.remove(_p)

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

_s3 = json.load(open(SNAP)); _s3["charts"]["40002"] = [[True, None, None, "2026-12-03"], [True, None, None, "2026-12-01"]]; json.dump(_s3, open(SNAP, "w"))
check("3g a chart the copy holds twice keeps the EARLIEST day it was first seen", lambda: CA.seen_before(WS) == {"40002": "2026-12-01"} and (lambda c2: [CA.gv_due(C_(2), x, c2) for x in ("11/30/2026", "12/01/2026")] == [False, True])(read(rows())))
_s3["read_on"] = "2026-12-06"; json.dump(_s3, open(SNAP, "w"))
check("3h a copy dated AFTER today carries nothing (a clock that was wrong once): the first day seen is today", lambda: CA.seen_before(WS) == {} and (lambda c2: [CA.gv_due(C_(2), x, c2) for x in ("12/04/2026", "12/05/2026")] == [False, True])(read(rows())))
os.remove(SNAP); c = read(rows())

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
def GOODCOPY(**change):
    s = {"schema": "census-snapshot/1", "view": "census.billing_status", "read_on": "2026-12-05", "as_of": "2026-12-04", "total": 5, "hospice": 1, "charts": {"40001": [[True, "2026-11-20", None, None]]}}
    s.update(change); return s
def with_copy(x):
    with open(SNAP, "w") as f: f.write(x if isinstance(x, str) else json.dumps(x))
    return read(None, DOWN)
A4 = lambda c2: (c2.get("ok"), c2.get("source"), CA.gv_due(C_(1), "12/05/2026", c2))
_HOSP = [[True, "2026-11-20", None, None]]; _NO = (False, None, False); _ASIS = (True, "the saved copy", False)
check("4f (the ground) a copy as this helper writes it answers when the database is down - also an older copy whose chart ids are written pat40001",
      lambda: A4(with_copy(GOODCOPY())) == (True, "the saved copy", True) and A4(with_copy(GOODCOPY(charts={"pat40001": _HOSP}))) == (True, "the saved copy", True))
for _label, _copy, _want in (("that is not JSON", "{ not json", _NO), ("of another kind (its schema)", GOODCOPY(schema="something-else"), _NO), ("without the day it was read", GOODCOPY(read_on=None), _NO),
                             ("without the census's own day", GOODCOPY(as_of=None), _NO), ("whose own day is a sentence", GOODCOPY(as_of="the day " + NAME + " said so"), _NO),
                             ("whose charts are no table", GOODCOPY(charts=[1, 2]), _NO), ("whose total is no number", GOODCOPY(total="x"), _NO),
                             ("whose hospice answer is the text 'true' or the number 1 (only the true this helper writes counts)", GOODCOPY(charts={"40001": [["true", "2026-11-20", None, None], [1, "2026-11-20", None, None]]}), _ASIS),
                             ("whose rows are no rows", GOODCOPY(charts={"40001": "yes", "x": [[True, "2026-11-20", None]], "40002": [7, [1, 2], None]}), _ASIS),
                             ("whose chart ids are none", GOODCOPY(charts={"pat40001x": _HOSP, "MRN-1": _HOSP, "": _HOSP}), _ASIS)):
    c2 = with_copy(_copy)
    check("4f a saved copy %s never stops anything and never gives GV: what does not read is passed over, nothing of the file's own text is printed, and nothing raises" % _label,
          lambda: A4(c2) == _want and c2.get("note") == DOWN and CA.line(c2).startswith("CENSUS: ") and CA.line(c2).endswith("nothing is held for the census") and NAME not in CA.line(c2), lambda: (A4(c2), c2))
_mc = CA.MAX_COPY; CA.MAX_COPY = 50
try: c2 = with_copy(GOODCOPY())
finally: CA.MAX_COPY = _mc
check("4f a file longer than a copy can be (4 MiB in a run; 50 bytes here) is not this helper's copy and is not opened", lambda: _mc == 4 * 1024 * 1024 and c2 == {"ok": False, "note": DOWN}, lambda: c2)
os.remove(SNAP); os.mkdir(SNAP); c2 = read(None, DOWN)
check("4f2 a FOLDER where the saved copy would be (or anything else that is no regular file): not opened, no census - and nothing raises", lambda: c2 == {"ok": False, "note": DOWN} and CA.seen_before(WS) == {} and CA.saved(WS) is None, lambda: c2)
c2 = read(rows())
check("4f2 ... and with the database answering, a copy that cannot be kept there does not lose the census: it is used, and nothing is left behind beside the folder",
      lambda: c2["ok"] is True and c2["source"] == "the practice database" and CA.gv_due(C_(1), "12/05/2026", c2) is True and os.path.isdir(SNAP) and os.listdir(PDB) == ["census_snapshot.json"], lambda: (c2.get("ok"), c2.get("note"), os.listdir(PDB)))
os.rmdir(SNAP)
def _quick(fn, seconds=8):
    """fn() in a thread of its own: its answer - or the words that it was still waiting"""
    box = []; t = threading.Thread(target=lambda: box.append(fn()), daemon=True); t.start(); t.join(seconds)
    return box[0] if box else "still waiting after %d seconds" % seconds
_p1 = _p2 = None
if hasattr(os, "mkfifo"):
    os.mkfifo(SNAP); _p1 = _quick(lambda: read(None, DOWN)); _p2 = _quick(lambda: read(rows()))
    os.path.lexists(SNAP) and os.remove(SNAP)
check("4f3 a PIPE where the saved copy would be is never opened (it would be waited for without end - the copy is read outside the 30 seconds): with the database down there is no census, at once; with the database answering the census is used",
      lambda: not hasattr(os, "mkfifo") or (_p1 == {"ok": False, "note": DOWN} and isinstance(_p2, dict) and _p2.get("ok") is True and _p2.get("source") == "the practice database"), lambda: (_p1, _p2 if not isinstance(_p2, dict) else (_p2.get("ok"), _p2.get("note"))))
os.path.lexists(SNAP) and os.remove(SNAP)
_NOID = "the census view answered %d row(s) and none carries a chart id written as AdvancedMD writes it (pat12345)"; _NODAY = "the census view names no day it was last brought up to date (as_of)"
_HALF = "the census view shows %d of its %d chart(s) on hospice - more than half is not a census"
for _label, _rws, _why, _want in (("an empty view", [], "", "the census view is empty"), ("rows that carry no chart id", [{"hospice": True}, {"chart_id": ""}, 7, None], "", _NOID % 4),
                                  ("a view whose chart ids are BARE NUMBERS (they may be the front desk's chart numbers - GV would go on another patient's visit)", [{"chart_id": "40001", "hospice": True, "hospice_since": "2026-11-20", "as_of": "2026-12-04"}, {"chart_id": 40002, "hospice": False, "as_of": "2026-12-04"}], "", _NOID % 2),
                                  ("a view that names NO DAY it was last brought up to date (nobody can tell how old it is) - a day under another name is not read", [dict(x, as_of=None, updated_at="2026-12-04") for x in rows()], "", _NODAY),
                                  ("a view whose only own day is a placeholder (1900)", [dict(x, as_of="1900-01-01") for x in rows()], "", _NODAY),
                                  ("a view that shows 11 of its 20 charts on hospice (more than half is a mistake of the view, not a census)", MANY(20, 11), "", _HALF % (11, 20)), ("a view that says hospice for EVERYBODY", MANY(300, 300), "", _HALF % (300, 300)),
                                  ("no connection string", None, "no connection string for the practice database in this container", "no connection string for the practice database in this container"),
                                  ("the view not made yet", None, "the census view census.billing_status is not in the practice database yet", "the census view census.billing_status is not in the practice database yet")):
    c2 = read(_rws, _why)
    check("4g %s, no saved copy: no census - nothing gets GV, and the line gives the reason" % _label, lambda: c2 == {"ok": False, "note": _want} and CA.gv_due(C_(1), "12/05/2026", c2) is False and CA.gv_due("pat41000", "12/05/2026", c2) is False and CA.line(c2) == NOT_READ % _want, lambda: (c2, CA.line(c2)))
check("4g2 ... a small census (under construction: 19 of 19 on hospice) is believed whatever its share, and so is half of a larger one (10 of 20, 10 of 21)",
      lambda: [(lambda c2: (c2["ok"], c2.get("total"), c2.get("hospice"), CA.gv_due("pat41000", "12/05/2026", c2)))(read(MANY(n, h), ws=NOWS)) for n, h in ((19, 19), (20, 10), (21, 10))] == [(True, 19, 19, True), (True, 20, 10, True), (True, 21, 10, True)]
      and (CA.SHARE_FROM, CA.KEEP_DAYS) == (20, 14))
check("4h with no saved copy nothing was written by a failed read", lambda: not os.path.exists(SNAP))
read(rows())      # a copy of today's good read ...
_c4 = [read(x, "") for x in ([], [{"chart_id": "40001", "hospice": True}], MANY(20, 20), [dict(x, as_of=None) for x in rows()])]      # ... and then a view that is empty or cannot be believed
check("4h2 with a saved copy of the last good read, a view that is empty or cannot be believed does not lose the census: the COPY answers - and the line says why; the copy itself is not written over",
      lambda: all(x["ok"] is True and x["source"] == "the saved copy" and CA.gv_due(C_(1), "12/05/2026", x) is True for x in _c4) and [x["note"] for x in _c4] == ["the census view is empty", _NOID % 1, _HALF % (20, 20), _NODAY]
      and (json.load(open(SNAP))["read_on"], json.load(open(SNAP))["total"]) == ("2026-12-05", 5) and ("[%s]" % _NODAY) in CA.line(_c4[3]), lambda: [(x.get("ok"), x.get("source"), x.get("note")) for x in _c4])
os.remove(SNAP)
_t0 = time.time(); c2 = CA.census(force=True, fetcher=lambda: time.sleep(6) or (rows(), ""), ws=WS, limit=0.3); _took = time.time() - _t0
check("4i a read that never answers is left behind after the limit by the clock (0.3 s here; 30 s in a run - the limit a caller gets who names none): no census, in the fixed words, and the run goes on",
      lambda: _took < 3 and c2 == {"ok": False, "note": "the practice database did not answer within 0.3 seconds"}
      and inspect.signature(CA.census).parameters["limit"].default == inspect.signature(CA.bounded).parameters["seconds"].default == CA.HARD_LIMIT == 30 and CA.TIMEOUT == 20, lambda: (_took, c2))
check("4i2 ... and the read that was left behind never keeps a run alive: every thread but this one is a daemon thread", lambda: len(threading.enumerate()) > 1 and all(t.daemon for t in threading.enumerate() if t is not threading.main_thread()), lambda: [(t.name, t.daemon) for t in threading.enumerate()])
c2 = CA.census(force=True, fetcher=lambda: 1 / 0, ws=WS)
check("4j a read that raises: no census, the kind of error only", lambda: c2 == {"ok": False, "note": "the practice database could not be reached (ZeroDivisionError)"}, lambda: c2)
c2 = CA.census(force=True, fetcher=lambda: "nonsense", ws=WS)
check("4k a read that answers something that is no answer at all: no census, and nothing raises", lambda: c2["ok"] is False and c2["note"].startswith("an error of the census helper's own ("), lambda: c2)
c2 = read(rows(), ws=NOWS)
check("4l where there is no billing workspace the census still answers - and no folder is made for a copy", lambda: c2["ok"] is True and CA.gv_due(C_(1), "12/05/2026", c2) is True and not os.path.exists(NOWS))
check("4m nothing raises on odd values, and gv_due answers True or False only",
      lambda: all(CA.gv_due(a, b, cc) in (True, False) for a in (None, object(), b"x", [1], {"a": 1}, 10 ** 30, "pat1") for b in (None, object(), b"x", [1], 10 ** 30, "12/05/2026") for cc in ({}, {"ok": True}, {"ok": True, "charts": 5}, {"ok": True, "charts": {"1": "x"}}, {"ok": True, "charts": {"1": [[True]]}}, {"ok": "yes", "charts": None}, c))
      and [CA.chart_key(x) for x in (None, object(), b"12", [], "pat000", "pat007")] == ["", "", "", "", "0", "7"] and [CA.day(x) for x in (None, object(), [], "2026-02-30", "99/99/2026")] == [None] * 5
      and CA.shape(None)["total"] == 0 and CA.shape([None, 5, "x", {"chart_id": object()}])["unread"] == 4 and CA.line({}).startswith("CENSUS: not read (") and CA.line("x").startswith("CENSUS: not read (") and CA.line(c, did=object(), held=object()).startswith("CENSUS: 5 chart(s)") and CA.line(c, did=5).endswith(" - 5 - nothing is held for the census"))

_cnt = [0]; _f0 = CA.fetch
def _counting(*a, **k): _cnt[0] += 1; return rows(), ""
CA.fetch = _counting; CA._MEM.clear()
try: _once = (CA.census(ws=NOWS)["ok"], [CA.gv_due(C_(1), "11/20/2026") for _ in range(3)], CA.line(), CA.census(ws=NOWS)["ok"], _cnt[0], CA.census(force=True, ws=NOWS)["ok"], _cnt[0])
finally: CA.fetch = _f0; CA._MEM.clear()
check("4n the census is read ONCE per process: one read for the census, three questions about a line, the line and a second asking - it is read again only when that is asked for by name",
      lambda: _once[0] is True and _once[1] == [True] * 3 and _once[2].startswith("CENSUS: 5 chart(s)") and _once[3:] == (True, 1, True, 2), lambda: _once[3:])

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
check("5a the read: ONE POST to the database host's /sql route - the connection string in its header, the two headers that decide the form of the answer, the helper's 20 seconds on it - and the rows come back as they are",
      lambda: len(SEEN) == 1 and SEEN[0][0] == "https://%s/sql" % HOST and SEEN[0][1] == "POST" and {k.lower(): v for k, v in SEEN[0][2].items()} == {"neon-connection-string": URL, "content-type": "application/json", "neon-array-mode": "true", "neon-raw-text-output": "true"}
      and SEEN[0][4] == 20 and why == "" and got == rows()[:3] + [{"chart_id": C_(4), "hospice": False}], lambda: (SEEN, got, why))
_tab = CA.census(force=True, fetcher=lambda: CA.fetch(URL, opener=opener(json.dumps({"rows": [{"to_jsonb": r} for r in rows()[:2]]}))), ws=NOWS)
check("5a2 an answer whose rows come as tables (the form the database gives when those headers are not honoured) is not guessed into a census: no census, and the line says so", lambda: _tab == {"ok": False, "note": _NOID % 2}, lambda: _tab)
Q = json.loads(SEEN[0][3])["query"]
check("5b the question is ONE read-only statement - a SELECT of the census's billing view, with no second statement and no word that writes",
      lambda: Q == CA.QUERY == "select to_jsonb(v) from census.billing_status v" and json.loads(SEEN[0][3])["params"] == [] and ";" not in Q and not re.search(r"\b(insert|update|delete|drop|alter|create|truncate|grant|merge|call|copy)\b", Q, re.I), Q)
FAILS_READ = [("the view is not there (42P01)", http_error(400, json.dumps({"code": "42P01", "message": SERVER_TEXT + " " + URL})), "the census view census.billing_status is not in the practice database yet"),
              ("the schema is not there (3F000)", http_error(400, json.dumps({"code": "3F000", "message": SERVER_TEXT})), "the census view census.billing_status is not in the practice database yet"),
              ("a refused login (28P01)", http_error(400, json.dumps({"code": "28P01", "message": "password " + PW + " refused"})), "the practice database answered HTTP 400 (Postgres 28P01)"),
              ("an error whose code field holds a sentence of the server", http_error(400, json.dumps({"code": SERVER_TEXT + " " + PW, "message": "x"})), "the practice database answered HTTP 400"),
              ("an error whose status is no number", http_error("abc", "{}"), "the practice database answered HTTP 0"),
              ("a server error with a body that is no JSON", http_error(500, "<html>" + SERVER_TEXT + URL + "</html>"), "the practice database answered HTTP 500"),
              ("a time-out", TimeoutError("timed out talking to " + URL), "the practice database could not be reached (TimeoutError)"),
              ("an address that does not resolve", urllib.error.URLError("no such host " + HOST), "the practice database could not be reached (URLError)"),
              ("an answer that is not JSON", "<html>" + SERVER_TEXT + "</html>", "the practice database could not be reached (JSONDecodeError)")]
OUT5 = [(lab, CA.fetch(URL, opener=opener(ans)), want) for lab, ans, want in FAILS_READ]
check("5c every failed read answers (no rows, why) in fixed words that name the kind of failure only - nine kinds", lambda: [(g, w) for _l, (g, w), _x in OUT5] == [(None, x) for _l, _g, x in OUT5], lambda: [w for _l, (_g, w), _x in OUT5])
check("5d ... and neither the connection string, its password, the host nor the server's own text is in any of those words", lambda: not any(s in w for _l, (_g, w), _x in OUT5 for s in (URL, PW, HOST, SERVER_TEXT, NAME)))
EASKED = []
class _Body(io.BytesIO):
    def read(self, n=-1): EASKED.append(n); return super().read(n)
_eb = CA.fetch(URL, opener=opener(urllib.error.HTTPError("https://%s/sql" % HOST, 500, "x", {}, _Body(b"x" * 64))))
check("5d2 the body of an error answer is read up to the same limit as a good answer, never to its end beyond it", lambda: _eb == (None, "the practice database answered HTTP 500") and EASKED == [CA.MAX_BYTES], lambda: (_eb, EASKED))
def _with_env(k, v):
    os.environ[k] = v
    try: return CA._url()
    finally: os.environ.pop(k, None)
check("5d3 the connection string is taken from the environment first, under either of the two names the practice-database tool uses - blanks and line ends around it are no part of it; a value that is no connection string is passed over",
      lambda: _with_env("NEON_DATABASE_URL", " " + URL + "\n") == URL and _with_env("DATABASE_URL", URL) == URL and _with_env("NEON_DATABASE_URL", "not a connection string") == "" and CA._url() == "")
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
os.makedirs(os.path.join(TMP, "home", ".config", "ehpa")); open(os.path.join(TMP, "home", ".config", "ehpa", "neon_database_url"), "wb").write(("\ufeff" + URL + "\r\n").encode("utf-16-le"))
check("5h3 the third place (the user's own .config/ehpa) is looked at too, and a file saved as two-byte text reads as what it says", lambda: CA._url() == URL)
shutil.rmtree(os.path.join(TMP, "home", ".config"))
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
_env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUNBUFFERED", "PYTHONWARNINGS", "PYTHONIOENCODING")}      # the helper is started as a run's shell starts it - without what THIS shell may export for Python (unbuffered output hides a line that cannot be written)
P6 = subprocess.run([sys.executable, HELPER, "refresh"], capture_output=True, text=True, env=_env, cwd=TMP, timeout=120)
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
# THE STAND-IN ADVANCEDMD. POSTS: every request; TIMEOUTS: (the request's action, the seconds the import gave it); REFUSED / REFUSED_PAT: the visits and the charts of the
# charge requests it refused in this start; CHART: chart -> its charge rows (code, DOS[, void[, amount[, visit[, "only"]]]]) - a row with a visit number stands on that
# visit ("visitid:vst9": the row names it under visitid; "only": the chart's own pages do not show the row, the visit's own history does); STORED: charge number -> the
# modifiers it keeps on a charge it took; DETAILS: every read of a charge's own detail; READS: every read of a chart's history the import makes ITSELF (the read the reporting
# lines' own steps make - until 12/5/2026 txh.fetch, the lenient one; since then chart_history, strict - see _history_page below: chart, whether that chart had a request refused before); STRICT: every request of the census's own STRICT read (chart, page, visit - "0" = the
# chart's own pages) and STARTED: the clock at which each of them started; SLEPT: every wait the import asked for. None is waited: the stand-in clock NOW moves instead -
# by every wait, and by COST seconds for every request of a strict read. CUT = (kind of request, n): the stand-in ENDS THE START - an interrupt, as when the run's
# process is stopped - when it gets the n-th request of that kind (an action of AdvancedMD's, or "detail" for the read-back of a charge this start entered).
POSTS = []; TIMEOUTS = []; SEQ = [500]; REFUSED = set(); REFUSED_PAT = set(); CHART = {}; STORED = {}; DETAILS = []; READS = []; STRICT = []; STARTED = []; SLEPT = []; NOW = [1000.0]; COST = [0.0]; CUT = [None]
ECHO = {"refuse_gv": False,       # it refuses every charge request that carries GV
        "refuse_all": False,      # it refuses every charge request
        "s0": False,              # ... and words a refusal success="0", without the word Fault
        "partial": False,         # ... and keeps a line of the visit although it refuses it: True = the chart's own pages show the line | "visit" = only the visit's own history shows it
        "raise_second": False,    # a request for a visit it refused before ends in a time-out
        "raise_gv": False,        # a charge request that carries GV ends in a time-out
        "no_charge": False,       # its answer to a charge request that carries GV names the visit and no charge
        "drop_gv": False,         # it takes the visit and keeps every modifier but GV
        "detail": "",             # a charge's own detail: "" as stored | "fault" | "none" (the charge is not in the answer) | "raise" | "bare" (the charge names no modifier at all) | "two" (another charge, with GV, stands before it in the answer)
        "chart": "",              # the STRICT read of a chart that had a request refused: "" as it is | "fault" | "raise" | "flaky" (its first two reads are a Fault) | "once" (read once, a Fault from then on)
        "visit": "",              # the visit's own history: "" as it is | "fault" | "raise"
        "repeat": False}          # a page past the end of a chart's history: False = an empty page | True = the last page again
ECHO0 = dict(ECHO)
MODS = lambda body: re.findall(r'modcodes="([^"]*)"[^>]*proccode="(pcode\d+)"', body)
FAULT_ANSWER = "<PPMDResults><Error><Fault><detail>the session ended for " + NAME + "</detail></Fault></Error></PPMDResults>"      # AdvancedMD's answer when it answers nothing: an ELEMENT named Fault
GOOD_ANSWER = "<PPMDResults><Results><patient><chargelist>%s</chargelist></patient></Results><Error /></PPMDResults>"                # ... and a good answer: its Error element is EMPTY
def _row(i, row):
    v = row[4] if len(row) > 4 else ""
    on = (' visitid="%s"' % v.split(":", 1)[1]) if v.startswith("visitid:") else (' visit="%s"' % v) if v else ""
    return '<charge id="charge%d" proccode="%s" dos="%s" void="%s" fee="%s"%s/>' % (i + 1, row[0], row[1], row[2] if len(row) > 2 else "0", row[3] if len(row) > 3 else "1.00", on)
def _history(body):
    """one request of the census's STRICT read: a page of a chart's history (100 charge rows a page), or a visit's own history"""
    num = re.search(r' patientid="(\d+)"', body).group(1); page = int(re.search(r' pagenumber="(\d+)"', body).group(1)); visit = re.search(r' visitid="(\d*)"', body).group(1)
    STRICT.append((num, page, visit)); STARTED.append(NOW[0]); NOW[0] += COST[0]; all_ = list(enumerate(CHART.get(num, [])))
    if visit != "0":
        if ECHO["visit"] == "raise": raise TimeoutError("read timed out")
        if ECHO["visit"] == "fault": return FAULT_ANSWER
        return GOOD_ANSWER % "".join(_row(i, r_) for i, r_ in all_ if len(r_) > 4 and re.sub(r"\D", "", r_[4]) == visit)
    if num in REFUSED_PAT:
        k = len([s_ for s_ in STRICT if s_[0] == num and s_[1] == 1 and s_[2] == "0"])      # which read of this chart it is (every read begins with page 1)
        if ECHO["chart"] == "raise": raise TimeoutError("read timed out")
        if ECHO["chart"] == "fault" or (ECHO["chart"] == "flaky" and k <= 2) or (ECHO["chart"] == "once" and k >= 2): return FAULT_ANSWER
    shown = [(i, r_) for i, r_ in all_ if "only" not in r_[5:]]; rows_ = shown[(page - 1) * 100:page * 100]
    if not rows_ and ECHO["repeat"] and shown: rows_ = shown[(len(shown) - 1) // 100 * 100:]      # an AdvancedMD that answers a page past the end with the last page again
    return GOOD_ANSWER % "".join(_row(i, r_) for i, r_ in rows_)
def _cut(kind):
    if CUT[0] and CUT[0][0] == kind:
        CUT[0] = (kind, CUT[0][1] - 1)
        if CUT[0][1] <= 0: CUT[0] = None; raise KeyboardInterrupt("the start was cut off")
def _refusal(): return ('<PPMDResults success="0"><Error>the modifier is not accepted for ' + NAME + "</Error></PPMDResults>") if ECHO["s0"] else "<r><Fault>the modifier is not accepted for " + NAME + "</Fault></r>"
amd = types.ModuleType("amd")
amd.msg = lambda action, cls, attrs=None, children="": '<ppmdmsg action="%s" class="%s"%s>%s</ppmdmsg>' % (action, cls, "".join(' %s="%s"' % kv for kv in (attrs or {}).items()), children)
amd._msgtime = lambda: "t"; amd.login_cached = lambda: None
def _post(body, timeout=0):
    act = (re.search(r'action="(\w+)"', body) or [None, ""])[1]; POSTS.append(body); TIMEOUTS.append((act, timeout)); _cut(act)
    if 'action="gettxhistory"' in body: return _history(body)
    if "getdemographic" in body: return '<r><patient respparty="resp9" insorder="1" deceased=""/><insplan id="ins1" carrier="car6085" begindate="01/01/2020" enddate="" x="" sequence="1"/></r>'
    if 'action="addvisit"' in body: SEQ[0] += 1; return '<r><visit id="vst%d"/></r>' % SEQ[0]
    if 'action="updvisitwithnewcharges"' in body:
        vid = re.search(r'<visit id="(vst\d+)"', body).group(1); gv = "mcode713" in body; pat = re.search(r'patientid="pat(\d+)"', body).group(1)
        if ECHO["raise_second"] and vid in REFUSED: raise TimeoutError("read timed out")
        if ECHO["raise_gv"] and gv: raise TimeoutError("read timed out")
        if ECHO["refuse_all"] or (ECHO["refuse_gv"] and gv):
            REFUSED.add(vid); REFUSED_PAT.add(pat)
            if ECHO["partial"]: CHART.setdefault(pat, []).append(("99309", "12/02/2026", "0", "1.00", vid) + (("only",) if ECHO["partial"] == "visit" else ()))      # the stand-in stores a line although it refuses the visit
            return _refusal()
        if ECHO["no_charge"] and gv: return '<r><visit id="%s"></visit></r>' % vid
        sent = re.findall(r'proccode="(pcode\d+)" cobcode="" pos="(\d+)"', body); mods = [m for m, _p in MODS(body)]
        for i in range(len(sent)): STORED["%d%d" % (int(vid[3:]), i)] = " ".join(t for t in (mods[i] if i < len(mods) else "").split() if not (ECHO["drop_gv"] and t == "mcode713"))
        return '<r><visit id="%s">%s</visit></r>' % (vid, "".join('<charge id="charge%d%d" fee="1.00" pos="%s"/>' % (int(vid[3:]), i, q) for i, (_pc, q) in enumerate(sent)))
    return "<r/>"
amd.post = _post
resave = types.ModuleType("resave")
def _detail(cid):
    cid = str(cid); DETAILS.append(cid)
    if cid in STORED: _cut("detail")
    if ECHO["detail"] == "raise" and cid in STORED: raise TimeoutError("read timed out")      # only the read-back of a charge this start entered: the import's own reads of older charges answer
    if ECHO["detail"] == "fault": return FAULT_ANSWER
    if ECHO["detail"] == "none" or cid not in STORED: return '<r><visit episode="eps9" refplan=""/></r>'
    if ECHO["detail"] == "bare": return '<r><visit episode="eps9" refplan=""/><charge id="charge%s" proccode="pcode1"/></r>' % cid
    return '<r><visit episode="eps9" refplan=""/>%s<charge id="charge%s" modcodes="%s" proccode="pcode1"/></r>' % ('<charge id="charge999999" modcodes="mcode713" proccode="pcode1"/>' if ECHO["detail"] == "two" else "", cid, STORED[cid])
resave.detail = _detail
txh = types.ModuleType("txh")
def _fetch(num):
    """the import's OWN read of a chart (until 12/5/2026 txh.fetch, the lenient read; since then page 1 of chart_history - see below): the chart's history - an answer that is a Fault
    comes back parsed, as the real one does (until 12/5/2026 the reporting lines' own steps took it for a chart with no charge; now it is no read of the chart)"""
    num = str(num); after = num in REFUSED_PAT; READS.append((num, after))
    if after and ECHO["chart"] == "raise": raise TimeoutError("read timed out")
    if after and ECHO["chart"] in ("fault", "flaky", "once"): return ET.fromstring(FAULT_ANSWER)
    return ET.fromstring(GOOD_ANSWER % "".join(_row(i, r_) for i, r_ in enumerate(CHART.get(num, [])) if "only" not in r_[5:]))
txh.fetch = _fetch
sys.modules.update({"amd": amd, "resave": resave, "txh": txh})
ci = load("claimocity_import_census_selftest", IMPORT)
# 12/6/2026 (pull request 55: the import reads a chart STRICTLY AND WHOLE - chart_history, for chart_ctx before a send and for the reporting lines' own steps): its own reads
# go out through its own page request, _history_page. The stand-in answers that request as it answered txh.fetch - page 1 is the whole chart (READS keeps one entry a read),
# a later page is empty - so the census's own STRICT reads stay the only gettxhistory requests that reach the stand-in AdvancedMD (POSTS, TIMEOUTS, STRICT, STARTED and CUT
# count them alone, as before). What the import does with the answer is its own: a Fault is no read of the chart.
ci._history_page = lambda num, page: _fetch(num) if page == 1 else ET.fromstring(GOOD_ANSWER % "")
ci.run_day = lambda: datetime.date(2026, 11, 20)
class _Clock:      # the import's own 'time': every wait it asks for is kept and none is waited, and its clock is the stand-in's NOW - the clock of this process stays what it is
    def __getattr__(self, k): return getattr(time, k)
    def sleep(self, s): SLEPT.append(s); NOW[0] += s
    def monotonic(self): return NOW[0]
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
HOSPICE = [{"chart_id": "pat9", "hospice": True, "hospice_since": "2026-11-01", "as_of": "2026-12-04"}, {"chart_id": "pat5001", "hospice": True, "hospice_since": "2026-11-01", "as_of": "2026-12-04"},
           {"chart_id": "pat5002", "hospice": True, "hospice_since": "2026-11-01", "as_of": "2026-12-04"}, {"chart_id": "pat5003", "hospice": False, "as_of": "2026-12-04"},
           {"chart_id": "pat5004", "hospice": True, "hospice_since": "2026-11-01", "as_of": "2026-12-04"}]      # chart ids as AdvancedMD writes them; the census was brought up to date the day before it is read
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
      and ci.CENSUS["line"] == "CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database, census as of 2026-12-04) - nothing is held for the census", lambda: ci.CENSUS["line"])
B1, I1 = build([VIS]); LB1 = last(); C1, IC1 = build(CCM, fid="h2"); LC1 = last()
check("7c a visit of a chart on hospice: GV (mcode713) on its line - and its ROW is the row of a build with no census: nothing in a register row says that a chart is on hospice",
      lambda: [m for m, _p in MODS(B1[1])] == ["mcode713"] and B1[1] == B1[2] and I1 == I0 and NOCENSUS(I1) and LB1 == {"codes": ["99309"], "why": ""}, lambda: (MODS(B1[1]), LB1, sorted(set(I1) ^ set(I0))))
_acp = [c_ for c_ in ("99497",) if c_ in ci.PCODE]
B1b, I1b = build([VIS, (_acp[0], VIS[1])]) if _acp else (None, {}); LB1b = last(); census_off(); B0b, I0b = build([VIS, (_acp[0], VIS[1])]) if _acp else (None, {}); census_on()
check("7c2 a line that carries a modifier of its own (the add-on's 25): GV goes BEHIND it, on that line too - every visit line of the visit carries GV, and with GV taken out again the requests are the no-census requests",
      lambda: bool(_acp) and [m for m, _p in MODS(B0b[1])] == ["", "mcode7"] and [m for m, _p in MODS(B1b[1])] == ["mcode713", "mcode7 mcode713"] and LB1b == {"codes": ["99309", _acp[0]], "why": ""}
      and (ci.census_strip(B1b[1]), ci.census_strip(B1b[2])) == (B0b[1], B0b[2]) and I1b == I0b, lambda: (_acp, B1b and MODS(B1b[1]), B0b and MODS(B0b[1]), LB1b))
check("7d a visit with a CARE-MANAGEMENT code gets GV at entry like any visit (William's answer of 12/5/2026, given with the narrowing of the 10/15/2026 write-off to the hospice denial - 11k2): GV on each of its lines, behind the add-on's own 25 - with GV taken out again its requests are, byte for byte, those of a build with no census, and its row is the same row",
      lambda: [m for m, _p in MODS(C1[1])] == ["mcode713", "mcode7 mcode713"] and (ci.census_strip(C1[1]), ci.census_strip(C1[2]), C1[0]) == (C0[1], C0[2], C0[0]) and IC1 == IC0 and NOCENSUS(IC1) and LC1 == {"codes": ["99487", "99489"], "why": ""},
      lambda: (MODS(C1[1]), LC1))
CCM12 = sorted(next(ast.literal_eval(n_.value) for n_ in ast.parse(_read("scripts/helpers/working_denials.py")).body if isinstance(n_, ast.Assign) and any(isinstance(t_, ast.Name) and t_.id == "CCM_CODES" for t_ in n_.targets)))      # care management as the denial engine names it (11k)
_cm = [c_ for c_ in CCM12 if c_ in ci.PCODE]; _cmb = []
for c_ in _cm:
    try:
        _b, _i = build([VIS, (c_, "20261130")], fid="h2"); _l = None if _b is None else last(); census_off(); _b0, _i0 = build([VIS, (c_, "20261130")], fid="h2"); census_on()
        _cmb.append((c_, _b is None and _b0 is None or (_b is not None and len(MODS(_b[1])) == 2 and all("mcode713" in m.split() for m, _p in MODS(_b[1])) and (ci.census_strip(_b[1]), ci.census_strip(_b[2]), _b[0]) == (_b0[1], _b0[2], _b0[0]) and _i == _i0), _l))
    except Exception as e: _cmb.append((c_, False, type(e).__name__))
check("7d2 ... for EVERY care-management code the import can enter, also beside a visit line in the same message: every line of such a visit gets GV, and with GV taken out its requests are the no-census requests",
      lambda: len(_cm) >= 2 and all(ok for _c, ok, _l in _cmb) and all(sorted(l["codes"]) == sorted([VIS[0], c]) and l["why"] == "" for c, _ok, l in _cmb if isinstance(l, dict)) and sum(isinstance(l, dict) for _c, _ok, l in _cmb) >= 2, lambda: _cmb)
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
      lambda: _keep[0] is not None and _keep[1].startswith("CENSUS: 5 chart(s) on the practice census, 4 on hospice (the saved copy of 2026-12-05, census as of 2026-12-04) [the copy answers for dates of service up to its own day]") and ("[%s]" % DOWN) in _keep[1]
      and (build([VIS]), last())[1] == {"codes": ["99309"], "why": ""}, _keep[1:])
check("8h the import's own defaults: the clone at /home/claude/effinger-billing-backend/scripts/helpers first, then the folder the import itself is in - and census_load is called ONCE, by main(), before any visit is built",
      lambda: (lambda s: 'CENSUS_REPO = "/home/claude/effinger-billing-backend/scripts/helpers"' in s and "(CENSUS_REPO, _os.path.dirname(_os.path.abspath(__file__)))" in s and len(re.findall(r"^\s+census_load\(\)", s, re.M)) == 1
               and s.index("\n    census_load()") < s.index("\n    for msg in PARSED:") and "census_load" not in s.split("\ndef build(", 1)[1].split("\ndef main(", 1)[0])(_read(REL_IMPORT)))

# ---- 8x. the census's own steps in the import, one by one --------------------------------------------------------------------------------
WHY_TOOK = "AdvancedMD refused a visit with GV and took it without (GV, or a passing fault)"; WHY_CHART = "AdvancedMD refused a visit with GV and the chart could not be shown free of it"
WHY_ERROR = "AdvancedMD refused a visit with GV and the second send, without GV, ended in an error"; WHY_KEPT = "AdvancedMD took a visit sent with GV but its charge shows no GV"; WHY_TWICE = "2 visits were refused with and without GV"
WHY_SEND = "a send that carried GV ended in an error"; WHY_NO_CHARGE = "AdvancedMD's answer to a visit sent with GV names no charge"
F_ = lambda x: ci._census_fault(ET.fromstring(x))
check("8i what counts as NO ANSWER from AdvancedMD: an ELEMENT named Fault (wherever it stands, with or without a namespace) or success=0 - the empty Error element of a good answer and the letters 'Fault' in a value do not",
      lambda: [F_(x) for x in (GOOD_ANSWER % "", FAULT_ANSWER, "<PPMDResults><Fault>x</Fault></PPMDResults>", '<r xmlns:s="urn:x"><s:Fault/></r>', '<PPMDResults success="0"/>', '<r><x success="0"/></r>',
                               '<r><charge lineitemnote="Fault line" success="1"/></r>', GOOD_ANSWER % '<charge id="charge1" proccode="Fault"/>')] == [False, True, True, True, True, True, False, False])
# chart pat77 as the stand-in holds it: a visit line, a void line, a reversal, a reporting line - and what stands on the visits vst9 and vst90
ON9 = [("99309", "12/02/2026"), ("99308", "12/01/2026", "1"), ("99307", "11/30/2026", "0", "-1.00"), ("1123F", "12/02/2026"), ("99310", "12/02/2026", "0", "1.00", "vst9"), ("99311", "12/02/2026", "0", "1.00", "visitid:vst9"),
       ("99312", "12/02/2026", "0", "1.00", "vst90"), ("99313", "12/02/2026", "0", "1.00", "vst9", "only"), ("99314", "12/02/2026", "1", "1.00", "vst9")]
LONG_ROWS = lambda n: [("99231", "%02d/%02d/2025" % (1 + i % 12, 1 + i % 28)) for i in range(n)]      # a long history: n older charge rows
P9 = lambda *codes: {(c_, "12/02/2026") for c_ in codes}; LIVE9 = P9("99309", "1123F", "99310", "99311", "99312")
def chart(rows_=ON9, mode="", visit="", until=None, vmode="", cost=0.0, repeat=False):
    """census_chart() for chart pat77 -> (what it answers, or the error it raises; the requests it made: chart, page, visit)"""
    CHART.clear(); CHART["77"] = list(rows_); ECHO.update(ECHO0); ECHO["chart"] = mode; ECHO["visit"] = vmode; ECHO["repeat"] = repeat; REFUSED_PAT.clear(); REFUSED_PAT.add("77"); STRICT[:] = []; TIMEOUTS[:] = []; NOW[0] = 1000.0; COST[0] = cost
    try: out = ci.census_chart("pat77", visit, until)
    except Exception as e: out = "%s: %s" % (type(e).__name__, e)
    finally: ECHO.update(ECHO0); REFUSED_PAT.clear(); COST[0] = 0.0
    return out, list(STRICT)
def _raises(fn):
    try: fn(); return ""
    except Exception as e: return "%s: %s" % (type(e).__name__, e)
REQ = lambda page, visit: amd.msg("gettxhistory", "demographics", {"patientid": "77", "filterhistory": "0", "pagenumber": str(page), "typefilter": "0", "sortbypayment": "false", "groupbyvisit": "0", "sortdescending": "1",
                                                                  "visitid": visit, "profileid": "", "getmemo": "false", "nocookie": "1"})
check("8j the census's read of a chart is STRICT: the live charges of a good answer (a void line and a reversal are not on the chart) - and an answer that is a Fault is NOT a read: it raises (it is never taken for a chart with no charge)",
      lambda: chart() == ((LIVE9, set()), [("77", 1, "0")]) and chart(mode="fault")[0] == "RuntimeError: the chart's history answered a Fault" and chart(mode="raise")[0] == "TimeoutError: read timed out"
      and NAME not in chart(mode="fault")[0] and chart([])[0] == (set(), set()) and _raises(lambda: ci.census_chart("pat")) == "RuntimeError: no chart number", lambda: (chart(), chart(mode="fault"), chart(mode="raise")))
check("8j2 with the visit's number, what stands ON THAT VISIT is told apart: a live charge the chart's pages show on it (under visit or visitid - a visit whose number only begins the same is another visit) and a charge that only the visit's own history shows; a void line is not on it. A visit's own history that is a Fault or ends in an error says nothing: the read of the chart stands",
      lambda: chart(visit="vst9") == ((LIVE9, P9("99310", "99311", "99313")), [("77", 1, "0"), ("77", 1, "9")]) and all(chart(visit="vst9", vmode=m) == ((LIVE9, P9("99310", "99311")), [("77", 1, "0"), ("77", 1, "9")]) for m in ("fault", "raise"))
      and chart(visit="vst90")[0][1] == P9("99312") and chart(visit="")[1] == [("77", 1, "0")], lambda: (chart(visit="vst9"), chart(visit="vst9", vmode="fault"), chart(visit="vst90")))
check("8j3 THE WHOLE CHART is read: the history comes 100 charge rows a page, and page after page is asked for until one brings fewer than a full page - a line on page 3 is on the chart, and after exactly one full page the next is asked for. A history longer than 15 pages is NOT read whole: that raises, it is never taken for the chart - and an AdvancedMD that answers a page past the end with the last page again: the rows it gave already are not counted twice, so the read ends there",
      lambda: (lambda r: ("99309", "12/02/2026") in r[0][0] and r[1] == [("77", 1, "0"), ("77", 2, "0"), ("77", 3, "0")])(chart(LONG_ROWS(249) + [("99309", "12/02/2026")]))
      and chart(LONG_ROWS(100))[1] == [("77", 1, "0"), ("77", 2, "0")] and chart(LONG_ROWS(99))[1] == [("77", 1, "0")] and (lambda r: isinstance(r[0], tuple) and r[1] == [("77", 1, "0"), ("77", 2, "0")])(chart(LONG_ROWS(100), repeat=True)) and (lambda r: isinstance(r[0], tuple) and len(r[1]) == 15)(chart(LONG_ROWS(1499)))
      and (lambda r: r[0] == "RuntimeError: the chart's history is longer than 15 pages" and len(r[1]) == 15)(chart(LONG_ROWS(1500))) and (ci.CENSUS_PAGE_ROWS, ci.CENSUS_PAGES) == (100, 15),
      lambda: (chart(LONG_ROWS(249) + [("99309", "12/02/2026")])[1], chart(LONG_ROWS(100))[1], chart(LONG_ROWS(1500))[0]))
check("8j4 THE CLOCK: no request of a read STARTS after the moment its caller names - a read that would begin late raises without asking, one whose pages took too long stops between two pages, and one that used its time up on the pages does not ask for the visit's own history",
      lambda: chart(until=999.0) == ("RuntimeError: the chart's history was not read in time", []) and chart(visit="vst9", until=1030.0, cost=20.0)[1] == [("77", 1, "0"), ("77", 1, "9")]
      and chart(visit="vst9", until=1030.0, cost=40.0) == ((LIVE9, P9("99310", "99311")), [("77", 1, "0")]) and chart(LONG_ROWS(250), until=1030.0, cost=20.0) == ("RuntimeError: the chart's history was not read in time", [("77", 1, "0"), ("77", 2, "0")]),
      lambda: (chart(until=999.0), chart(visit="vst9", until=1030.0, cost=40.0), chart(LONG_ROWS(250), until=1030.0, cost=20.0)))
check("8j5 every request of that read is READ-ONLY and is the request the practice's own history helper makes (txh.py: gettxhistory, the same attributes) - for a page and for the visit's own history - and none waits longer than 20 seconds for its answer",
      lambda: (lambda n0: (chart(LONG_ROWS(100), visit="vst9"), POSTS[n0:])[1])(len(POSTS)) == [REQ(1, "0"), REQ(2, "0"), REQ(1, "9")] and set(TIMEOUTS) == {("gettxhistory", 20)} and ci.CENSUS_READ_TIMEOUT == 20
      and all(("'%s':'%s'" % kv) in _read("scripts/helpers/txh.py") for kv in (("filterhistory", "0"), ("typefilter", "0"), ("sortbypayment", "false"), ("groupbyvisit", "0"), ("sortdescending", "1"), ("profileid", ""), ("getmemo", "false"), ("nocookie", "1")))
      and "amd.msg('gettxhistory','demographics'," in _read("scripts/helpers/txh.py"), lambda: (sorted(set(TIMEOUTS)), POSTS[-1]))
STORED.clear(); STORED.update({"71": "mcode713", "72": "", "73": "mcode7 mcode713", "74": "mcode7", "75": "mcode7130"})
def _shown(cids, mode=""):
    ECHO["detail"] = mode; DETAILS[:] = []
    try: return ci.census_shown(cids)
    finally: ECHO["detail"] = ""
check("8k the read-back of a visit entered with GV: True as soon as ONE of its charges shows mcode713; False only when EVERY charge was read and none shows it; otherwise nothing is said (None) - and it never raises",
      lambda: [_shown(x) for x in (["charge71"], ["charge72"], ["charge72", "charge73"], ["charge72", "charge74"], ["charge75"], ["charge72", "charge999"], ["charge999", "charge71"], [], None, ["x"], [None], [object()])]
      == [True, False, True, False, False, None, True, None, None, None, None, None] and [_shown(["charge71"], m) for m in ("fault", "none", "raise")] == [None, None, None], lambda: [_shown(x) for x in (["charge71"], ["charge72"], ["charge72", "charge73"], ["charge72", "charge74"], ["charge75"], ["charge72", "charge999"], ["charge999", "charge71"])])
check("8k2 ... it reads the charge it ASKED for and no other one in the answer; a charge whose detail names no modifier at all shows none (the practice's own GV helper reads it the same way); and after a read that ended in an error no further charge is asked for",
      lambda: _shown(["charge72"], "two") is False and _shown(["charge71"], "two") is True and _shown(["charge71"], "bare") is False and (_shown(["charge72", "charge71"], "raise"), list(DETAILS)) == (None, ["72"])
      and (_shown(["charge72", "charge71"]), list(DETAILS)) == (True, ["72", "71"]), lambda: (_shown(["charge72"], "two"), _shown(["charge71"], "bare"), _shown(["charge72", "charge71"], "raise"), list(DETAILS)))
def hist(regs, day=None):
    census_off(); ci.census_history(regs, day) if day else ci.census_history(regs); return ci.CENSUS["proven"], ci.CENSUS["off"], ci.CENSUS["how"]
RG = lambda name, **c_: ("registers/feed_import_%s.json" % name, {"created": [], "census": dict(c_)})
PAUSED = "paused until %s (on %s AdvancedMD did not take a visit sent with GV, and GV at entry is not proven yet)"
PAUSED2 = "paused until %s (on %s a visit sent with GV was not entered, or nobody knows whether it was)"
check("8l GV at entry is PROVEN when an earlier batch's register counts a visit AdvancedMD showed GV on (gv_shown) - visits entered with GV that were never read back prove nothing",
      lambda: hist([]) == (False, "", "") and hist([RG("20261101T1200Z", gv_shown=1)]) == (True, "", "") and hist([RG("20261101T1200Z", gv_visits=9, gv_without=4, gv_not_cause=5)]) == (False, "", ""))
check("8m while it is not proven, a batch that counts a GV visit AdvancedMD did not take with it - entered without after a refusal, not entered, ended in an error, or taken without the modifier - PAUSES GV at entry for 30 days from that batch's day; the line says until when",
      lambda: all(hist([RG("20261110T1200Z", **{k: 1})]) == (False, PAUSED % ("12/10/2026", "11/10/2026"), "paused") for k in ("gv_refused", "gv_unsettled", "gv_not_kept", "gv_error")) and ci.CENSUS_PAUSE_DAYS == 30
      and hist([RG("20261110T1200Z", gv_refused=1)], D("2026-12-09"))[2] == "paused" and hist([RG("20261110T1200Z", gv_refused=1)], D("2026-12-10")) == (False, "", "")
      and hist([RG("20261101T1200Z", gv_refused=1), RG("2026-11-15T1200Z", gv_not_kept=2), RG("20261105T1200Z", gv_unsettled=1)])[1] == PAUSED % ("12/15/2026", "11/15/2026")
      and hist([RG("20261125T1200Z", gv_refused=1)])[1] == PAUSED % ("12/25/2026", "11/25/2026"), lambda: (hist([RG("20261110T1200Z", gv_refused=1)]), hist([RG("20261110T1200Z", gv_error=1)]), hist([RG("20261125T1200Z", gv_refused=1)])))
check("8n once GV at entry is PROVEN, a later refusal or a dropped modifier stops GV for its own run only and pauses nothing. But a visit that was NOT ENTERED, or of which nobody knows whether it was (gv_unsettled, gv_error), rests GV at entry for 30 days from its batch's day ALSO when it is proven (still on day 29, over on day 30) - one such visit in 30 days is the most the census can cost",
      lambda: hist([RG("20261101T1200Z", gv_shown=1), RG("20261115T1200Z", gv_refused=3, gv_not_kept=1)]) == (True, "", "") and hist([RG("20261115T1200Z", gv_refused=3), RG("20261101T1200Z", gv_shown=1)]) == (True, "", "")
      and all(hist([RG("20261101T1200Z", gv_shown=1), RG("20261115T1200Z", **{k: 1})]) == (True, PAUSED2 % ("12/15/2026", "11/15/2026"), "paused") for k in ("gv_unsettled", "gv_error"))
      and hist([RG("20261101T1200Z", gv_shown=1, gv_unsettled=1), RG("20261115T1200Z", gv_refused=1)]) == (True, PAUSED2 % ("12/01/2026", "11/01/2026"), "paused")
      and hist([RG("20261015T1200Z", gv_shown=1, gv_error=1)]) == (True, "", "") and hist([RG("20261101T1200Z", gv_shown=1, gv_unsettled=1)], D("2026-12-01")) == (True, "", "") and hist([RG("20261101T1200Z", gv_shown=1, gv_unsettled=1)], D("2026-11-30"))[2] == "paused",
      lambda: (hist([RG("20261101T1200Z", gv_shown=1), RG("20261115T1200Z", gv_unsettled=1)]), hist([RG("20261101T1200Z", gv_shown=1), RG("20261115T1200Z", gv_error=1)]), hist([RG("20261101T1200Z", gv_shown=1, gv_unsettled=1), RG("20261115T1200Z", gv_refused=1)])))
check("8o a register that does not read this way says nothing and never raises: no register list, a register that is no table, counts that are no numbers, a name with no day",
      lambda: all(hist(x) == (False, "", "") for x in (None, [("x", None)], [("x", {"census": 5})], [("x", {"census": ["gv_shown"]})], [RG("20261110T1200Z", gv_refused="x", gv_shown=-3, gv_not_kept=None, gv_error=[], gv_unsettled={})],
                                                       [("registers/feed_import_SELFTEST.json", {"census": {"gv_refused": 1, "gv_error": 1}})], [RG("20261341T1200Z", gv_refused=1, gv_unsettled=1)])) and hist([5]) == (False, "", "") and hist([RG("20261101T1200Z", gv_shown="2")]) == (True, "", ""))
BODY = 'B modcodes="mcode713" <visit id="%VISIT%" patientid="pat77"/> action="updvisitwithnewcharges"'; PLAIN = 'P modcodes="mcode7 mcode713"'; KEPT = []
def refused_direct(chart_rows, info, mode="", cost=0.0, **echo):
    """census_refused() for ONE refused visit (vst9) of chart pat77 -> what it answers, the requests it sent besides its reads, how the visit ended, the counts, why GV stopped, its reads of the chart (whole = reads begun,
    pages = requests for a page, own = requests for the visit's own history, latest = seconds after the refusal at which its last request STARTED), its waits, what it found, and what main()'s keep saw when it was called"""
    census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["last"] = {"codes": ["99309"], "why": ""}; CHART.clear(); CHART["77"] = list(chart_rows); REFUSED.clear(); REFUSED.add("vst9"); REFUSED_PAT.clear(); REFUSED_PAT.add("77")
    READS[:] = []; SLEPT[:] = []; STRICT[:] = []; STARTED[:] = []; TIMEOUTS[:] = []; KEPT[:] = []; NOW[0] = 1000.0; COST[0] = cost; ECHO.update(ECHO0); ECHO.update(echo); ECHO["chart"] = mode; n0 = len(POSTS); buf = io.StringIO()
    def _keep(): KEPT.append(({k: v for k, v in ci.CENSUS["n"].items() if v}, ci.CENSUS["last"].get("end"), list(ci.CENSUS["last"].get("stored") or ())))
    try:
        with contextlib.redirect_stdout(buf): out = ci.census_refused("<r><Fault>first</Fault></r>", BODY, PLAIN, info, "pat77", "vst9", _keep)
    except Exception as e: out = "%s: %s" % (type(e).__name__, e)
    finally: ECHO.update(ECHO0); COST[0] = 0.0
    z = ci.CENSUS["last"]
    return {"out": out, "sent": [b for b in POSTS[n0:] if 'action="gettxhistory"' not in b], "end": z.get("end"), "n": {k: v for k, v in ci.CENSUS["n"].items() if v}, "off": ci.CENSUS["off"],
            "whole": len([s_ for s_ in STRICT if s_[1] == 1 and s_[2] == "0"]), "pages": len([s_ for s_ in STRICT if s_[2] == "0"]), "own": len([s_ for s_ in STRICT if s_[2] != "0"]), "latest": (max(STARTED) - 1000.0) if STARTED else None,
            "waits": list(SLEPT), "stored": z.get("stored"), "kept": ci.census_kept(), "keep": list(KEPT), "lenient": len(READS), "timeouts": sorted(set(TIMEOUTS)), "said": buf.getvalue()}
INFO = {"cpts": ["99309"], "dos": "12/02/2026"}; QINFO = dict(INFO, quality_codes=["1123F"], quality_dos="12/02/2026"); INFO2 = {"cpts": ["99309", "99308"], "dos": "12/02/2026", "dos_lines": ["12/02/2026", "12/03/2026"]}
SENT = 'B modcodes="" <visit id="vst9" patientid="pat77"/> action="updvisitwithnewcharges"'; NOT_YET = ({"unsettled": 1}, "unsettled", ["chart not read: not read yet"])
RD = {"free": refused_direct([("99309", "10/03/2026")], INFO), "part": refused_direct([("99309", "12/02/2026")], INFO), "void": refused_direct([("99309", "12/02/2026", "1")], INFO),
      "fault": refused_direct([], INFO, "fault"), "raise": refused_direct([], INFO, "raise"), "flaky": refused_direct([], INFO, "flaky"), "once": refused_direct([], INFO, "once"),
      "own": refused_direct([("99308", "12/01/2026", "0", "1.00", "vst9")], INFO), "only": refused_direct([("99308", "12/01/2026", "0", "1.00", "vst9", "only")], INFO),
      "only_unread": refused_direct([("99308", "12/01/2026", "0", "1.00", "vst9", "only")], INFO, visit="fault"), "other_visit": refused_direct([("99308", "12/01/2026", "0", "1.00", "vst90")], INFO),
      "page3": refused_direct(LONG_ROWS(249) + [("99309", "12/02/2026")], INFO), "long": refused_direct(LONG_ROWS(1500), INFO), "long_slow": refused_direct(LONG_ROWS(1400), INFO, cost=5.0),
      "two_days": refused_direct([("99308", "12/03/2026")], INFO2), "two_days_free": refused_direct([("99308", "12/02/2026")], INFO2),
      "slow": refused_direct([], INFO, cost=35.0), "fault_slow": refused_direct([], INFO, "fault", cost=20.0),
      "quality": refused_direct([("1123F", "12/02/2026")], QINFO), "quality_plain": refused_direct([("1123F", "12/02/2026")], INFO)}
check("8p a visit refused with GV, the chart read TWICE and free of it both times: the SAME visit goes again WITHOUT GV - the first read two seconds after the refusal, the second two seconds later, then one request - and from there every step works on the requests without GV",
      lambda: RD["free"]["out"][1:] == ('B modcodes="" <visit id="%VISIT%" patientid="pat77"/> action="updvisitwithnewcharges"', 'P modcodes="mcode7"') and RD["free"]["sent"] == [SENT] and (RD["free"]["end"], RD["free"]["n"], RD["free"]["off"]) == ("refused", {"refused": 1}, WHY_TOOK)
      and (RD["free"]["whole"], RD["free"]["own"], RD["free"]["waits"], RD["free"]["stored"], RD["free"]["kept"], RD["free"]["lenient"]) == (2, 2, [2.0, 2.0], None, None, 0) and RD["void"]["end"] == "refused" and ci.CENSUS_FREE == 2
      and RD["free"]["said"] == "GV AT ENTRY: refused with GV, entered without pat77 12/02/2026\n", lambda: RD["free"])
check("8p2 ... the second send waits as long as the first (180 seconds), every read of the chart 20 at most; and UNTIL the end of the visit is known it is COUNTED as not entered - main() is handed that count at once, before the first wait (a start cut off while the chart is read leaves it in the register)",
      lambda: RD["free"]["timeouts"] == [("gettxhistory", 20), ("updvisitwithnewcharges", 180)] and all(RD[k]["keep"] == [NOT_YET] for k in RD) and "keep and keep()" in _read(REL_IMPORT), lambda: (RD["free"]["timeouts"], RD["free"]["keep"]))
check("8q the chart SHOWS a line of the visit: NOT sent a second time (a second send could double it) - one read is enough for that; the refusal stands, nothing was sent, no further visit gets GV in the run, and what the chart showed is kept for the steps behind",
      lambda: RD["part"]["out"][0] == "<r><Fault>first</Fault></r>" and RD["part"]["sent"] == [] and (RD["part"]["end"], RD["part"]["n"], RD["part"]["off"]) == ("unsettled", {"unsettled": 1}, WHY_CHART) and (RD["part"]["whole"], RD["part"]["waits"]) == (1, [2.0])
      and RD["part"]["stored"] == RD["part"]["kept"] == [("99309", "12/02/2026")] and RD["part"]["said"] == "GV AT ENTRY: refused with GV and NOT sent again without it pat77 12/02/2026 - the chart shows part of it; no further visit gets GV in this run\n", lambda: RD["part"])
check("8r the chart CANNOT BE READ - every answer is a Fault, or every read ends in an error: five reads (2, 2, 4, 8 and 14 seconds apart: 30 seconds of waiting), then NOT sent a second time. An answer that is a Fault never leads to a second send - and the lenient read of the reporting lines' steps is never used",
      lambda: all(RD[k]["sent"] == [] and (RD[k]["end"], RD[k]["n"]) == ("unsettled", {"unsettled": 1}) and (RD[k]["whole"], RD[k]["own"], RD[k]["waits"], RD[k]["lenient"]) == (5, 0, [2.0, 2.0, 4.0, 8.0, 14.0], 0) and RD[k]["out"][0] == "<r><Fault>first</Fault></r>"
                  and RD[k]["stored"] == RD[k]["kept"] == ["chart not read: %s" % e] and RD[k]["said"].endswith("- the chart could not be read free of it twice; no further visit gets GV in this run\n") for k, e in (("fault", "RuntimeError"), ("raise", "TimeoutError")))
      and ci.CENSUS_WAITS == (2.0, 2.0, 4.0, 8.0, 14.0), lambda: (RD["fault"], RD["raise"]))
check("8s one failed read does not decide it, and ONE good read does not either: two answers that are a Fault, then two reads that show the chart free - the visit goes again without GV after the fourth read; a chart read free ONCE and then not again is NOT sent",
      lambda: RD["flaky"]["sent"] == [SENT] and (RD["flaky"]["end"], RD["flaky"]["whole"], RD["flaky"]["waits"]) == ("refused", 4, [2.0, 2.0, 4.0, 8.0])
      and RD["once"]["sent"] == [] and (RD["once"]["end"], RD["once"]["whole"], RD["once"]["stored"]) == ("unsettled", 5, ["chart not read: RuntimeError"]), lambda: (RD["flaky"], RD["once"]))
check("8s2 what stands on the refused VISIT ITSELF is part of it whatever its code and day: a line the chart's pages show on that visit, and a line only the visit's own history shows - NOT sent again. A line on another visit is no part of it; and a visit's own history that cannot be read holds nothing back (the chart's pages were read twice and show nothing of it)",
      lambda: all(RD[k]["sent"] == [] and RD[k]["end"] == "unsettled" and RD[k]["stored"] == [("99308", "12/01/2026")] and RD[k]["whole"] == 1 for k in ("own", "only")) and RD["only"]["own"] == 1
      and all(RD[k]["sent"] == [SENT] and RD[k]["end"] == "refused" and (RD[k]["whole"], RD[k]["own"]) == (2, 2) for k in ("other_visit", "only_unread")), lambda: (RD["own"], RD["only"], RD["only_unread"], RD["other_visit"]))
check("8s3 a line of the visit on PAGE 3 of a long history is found (every page is read); a history too long to read whole, and a chart whose pages come too slowly, end on the careful side - NOT sent again - and no request of any read starts later than a minute after the refusal",
      lambda: RD["page3"]["sent"] == [] and (RD["page3"]["pages"], RD["page3"]["stored"]) == (3, [("99309", "12/02/2026")]) and RD["long"]["sent"] == [] and (RD["long"]["whole"], RD["long"]["pages"], RD["long"]["stored"]) == (5, 75, ["chart not read: RuntimeError"])
      and RD["long_slow"]["sent"] == [] and (RD["long_slow"]["whole"], RD["long_slow"]["pages"], RD["long_slow"]["waits"], RD["long_slow"]["stored"]) == (1, 12, [2.0], ["chart not read: RuntimeError"])
      and RD["slow"]["sent"] == [] and (RD["slow"]["whole"], RD["slow"]["own"], RD["slow"]["waits"], RD["slow"]["stored"]) == (1, 1, [2.0], ["chart not read: not read free of the visit twice"])
      and (RD["fault_slow"]["whole"], RD["fault_slow"]["waits"]) == (3, [2.0, 2.0, 4.0]) and all(RD[k]["latest"] is not None and RD[k]["latest"] <= 60.0 for k in RD) and ci.CENSUS_BUDGET == 60.0,
      lambda: ({k: (RD[k]["whole"], RD[k]["pages"], RD[k]["waits"], RD[k]["stored"], RD[k]["latest"]) for k in ("page3", "long", "long_slow", "slow", "fault_slow")}))
check("8s4 a visit with lines on TWO dates of service: each line is looked for under its OWN date - a line of the second date on the chart is part of the visit (not sent again); the same code under the first date is not",
      lambda: RD["two_days"]["sent"] == [] and (RD["two_days"]["end"], RD["two_days"]["stored"]) == ("unsettled", [("99308", "12/03/2026")]) and RD["two_days_free"]["sent"] == [SENT] and RD["two_days_free"]["end"] == "refused", lambda: (RD["two_days"], RD["two_days_free"]))
check("8t a visit with a reporting line: its reporting line on the chart is PART OF THE VISIT - not sent a second time; the same line on the chart of a visit that carries none is no part of it",
      lambda: RD["quality"]["sent"] == [] and RD["quality"]["end"] == "unsettled" and RD["quality"]["kept"] == [("1123F", "12/02/2026")] and RD["quality_plain"]["sent"] == [SENT] and RD["quality_plain"]["end"] == "refused", lambda: (RD["quality"], RD["quality_plain"]))
MINFO = dict(QINFO, mvp_codes=[ci.MVP_CODE], mvp_dos="12/02/2026"); RD["mvp"] = refused_direct([(ci.MVP_CODE, "12/02/2026")], MINFO); RD["mvp_plain"] = refused_direct([(ci.MVP_CODE, "12/02/2026")], QINFO)
check("8t2 ... and so is its option line M0004: the chart shows it - not sent a second time; the same line on the chart of a visit that carries no M0004 is no part of it",
      lambda: RD["mvp"]["sent"] == [] and RD["mvp"]["end"] == "unsettled" and RD["mvp"]["kept"] == [(ci.MVP_CODE, "12/02/2026")] and RD["mvp_plain"]["sent"] == [SENT] and RD["mvp_plain"]["end"] == "refused", lambda: (RD["mvp"], RD["mvp_plain"]))
RD2 = {"both": refused_direct([], INFO, refuse_all=True), "both_s0": refused_direct([], INFO, refuse_all=True, s0=True), "error": refused_direct([], INFO, raise_second=True)}
check("8u refused WITHOUT GV as well - worded as a Fault or as success=0: GV was not the cause - the second refusal is the answer that counts, GV stays on for the next visit (until two such visits); the second send ending in an ERROR: not known what AdvancedMD kept - the error goes to main(), no further visit gets GV",
      lambda: RD2["both"]["out"][0].startswith("<r><Fault>the modifier is not accepted") and RD2["both_s0"]["out"][0].startswith('<PPMDResults success="0">') and all((RD2[k]["end"], RD2[k]["n"], RD2[k]["off"], RD2[k]["kept"]) == ("not_cause", {"not_cause": 1}, "", None) for k in ("both", "both_s0"))
      and ci.CENSUS_TWICE == 2 and RD2["error"]["out"] == "TimeoutError: read timed out" and (RD2["error"]["end"], RD2["error"]["n"], RD2["error"]["off"]) == ("unsettled", {"unsettled": 1}, WHY_ERROR)
      and RD2["error"]["stored"] == RD2["error"]["kept"] == ["chart not read: the second send ended in an error"] and RD2["error"]["said"] == "GV AT ENTRY: the second send of a refused visit ended in an error pat77 12/02/2026 - no further visit gets GV in this run\n", lambda: RD2)
GVL = lambda: {"codes": ["99309"], "why": ""}
def error_direct(last_):
    census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["last"] = last_; buf = io.StringIO()
    with contextlib.redirect_stdout(buf): out = ci.census_error("pat77", "12/02/2026")
    return out, {k: v for k, v in ci.CENSUS["n"].items() if v}, ci.CENSUS["off"], last_.get("end") if isinstance(last_, dict) else None, buf.getvalue()
EE = {"gv": error_direct(GVL()), "ended": error_direct(dict(GVL(), end="unsettled")), "care": error_direct({"codes": [], "why": "care"}), "asis": error_direct(dict(ASIS)), "none": error_direct(None)}
check("8u2 the send that CARRIED GV ends in an error (a time-out): nobody knows what AdvancedMD kept, nor whether GV had a part in it - it is counted, and no further visit gets GV in the run. A send that carried no GV, and a visit whose end the census already knows, are not counted",
      lambda: EE["gv"] == (None, {"error": 1}, WHY_SEND, "error", "GV AT ENTRY: the send of a visit with GV ended in an error pat77 12/02/2026 - what AdvancedMD kept is not known; no further visit gets GV in this run\n")
      and EE["ended"] == (None, {}, "", "unsettled", "") and all(EE[k][:3] == (None, {}, "") and EE[k][4] == "" for k in ("care", "asis", "none")), lambda: EE)
def entered_direct(last_, cids, proven=False, n=None, **echo):
    census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["proven"] = proven; ci.CENSUS["last"] = last_; ci.CENSUS["n"].update(n or {}); DETAILS[:] = []; ECHO.update(ECHO0); ECHO.update(echo); buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): ci.census_entered("pat77", cids, "12/02/2026")
    finally: ECHO.update(ECHO0)
    return {k: v for k, v in ci.CENSUS["n"].items() if v}, ci.CENSUS["proven"], ci.CENSUS["off"], list(DETAILS), buf.getvalue()
ED = {"shown": entered_direct(GVL(), ["charge72", "charge71"]), "not_kept": entered_direct(GVL(), ["charge72", "charge74"]), "unread": entered_direct(GVL(), ["charge71"], detail="fault"), "after_unread": entered_direct(GVL(), ["charge71"], n={"unread": 1}),
      "no_charge": entered_direct(GVL(), []), "bare": entered_direct(GVL(), ["charge71"], detail="bare"), "two": entered_direct(GVL(), ["charge72"], detail="two"),
      "proven": entered_direct(GVL(), ["charge72"], proven=True), "proven_no_charge": entered_direct(GVL(), [], proven=True), "care": entered_direct({"codes": [], "why": "care"}, ["charge72"]), "asis": entered_direct(dict(ASIS), ["charge72"]), "none": entered_direct(None, ["charge72"]),
      "unsettled": entered_direct(dict(GVL(), end="unsettled"), ["charge72"], n={"unsettled": 1}), "refused": entered_direct(dict(GVL(), end="refused"), ["charge72"], n={"refused": 1}), "errored": entered_direct(dict(GVL(), end="error"), [], n={"error": 1})}
check("8v a visit AdvancedMD took with GV, while GV at entry is not proven: its charges are read back. GV shown: counted, PROVEN from here on. No GV on any charge (also: a charge that names no modifier at all, and GV on ANOTHER charge of the answer): AdvancedMD dropped the modifier - not counted as entered with GV, GV at entry stops",
      lambda: ED["shown"][:4] == ({"gv": 1, "shown": 1}, True, "", ["72", "71"]) and "GV AT ENTRY PROVEN" in ED["shown"][4]
      and ED["not_kept"][:4] == ({"not_kept": 1}, False, WHY_KEPT, ["72", "74"]) and ED["not_kept"][4].startswith("GV AT ENTRY NOT KEPT pat77 12/02/2026")
      and ED["bare"][:4] == ({"not_kept": 1}, False, WHY_KEPT, ["71"]) and ED["two"][:4] == ({"not_kept": 1}, False, WHY_KEPT, ["72"]), lambda: (ED["shown"], ED["not_kept"], ED["bare"], ED["two"]))
check("8v2 the read-back CANNOT BE READ: the visit is in and counted, nothing is concluded - the import says so and reads back no further visit in this start (the next start reads again). AdvancedMD's answer to a visit sent with GV names NO CHARGE: nobody knows what it kept - never counted as entered with GV, proven or not; GV at entry stops",
      lambda: ED["unread"][:4] == ({"gv": 1, "unread": 1}, False, "", ["71"]) and ED["unread"][4].endswith("GV AT ENTRY: the read-back of a visit entered with GV could not be read - nothing is concluded, and no further visit is read back in this run\n")
      and ED["after_unread"][:4] == ({"gv": 1, "unread": 1}, False, "", []) and ED["no_charge"][:4] == ({"error": 1}, False, WHY_NO_CHARGE, []) and ED["proven_no_charge"][:4] == ({"error": 1}, True, WHY_NO_CHARGE, [])
      and ED["no_charge"][4] == "GV AT ENTRY: AdvancedMD's answer to a visit sent with GV names no charge pat77 12/02/2026 - what it kept is not known; no further visit gets GV in this run\n", lambda: (ED["unread"], ED["after_unread"], ED["no_charge"], ED["proven_no_charge"]))
check("8w once GV at entry is proven nothing is read back; a hospice visit that went in without GV is counted with its reason; a visit the census says nothing about is not counted; and a visit whose end the census already counted (refused and entered without, not entered, an error) is not counted a second time",
      lambda: ED["proven"][:4] == ({"gv": 1}, True, "", []) and ED["care"][:4] == ({"without": {"care": 1}}, False, "", []) and ED["asis"][0] == {} and ED["none"][0] == {}
      and ED["unsettled"][:4] == ({"unsettled": 1}, False, "", []) and ED["refused"][:4] == ({"refused": 1}, False, "", []) and ED["errored"][:4] == ({"error": 1}, False, "", []), lambda: (ED["proven"], ED["care"], ED["unsettled"], ED["refused"], ED["errored"]))
def reads_direct(last_, proven=False, unread=0):
    census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["proven"] = proven; ci.CENSUS["last"] = last_; ci.CENSUS["n"]["unread"] = unread; return ci.census_reads()
check("8w2 main() writes the register file BEFORE a read-back; census_reads() says when one is coming: a visit that went in with GV, GV at entry not proven, no read-back of this start unread - and for nothing else",
      lambda: [reads_direct(GVL()), reads_direct(GVL(), proven=True), reads_direct(GVL(), unread=1), reads_direct(dict(GVL(), end="refused")), reads_direct({"codes": [], "why": "care"}), reads_direct(None), reads_direct("x")] == [True, False, False, False, False, False, False])
def odd_entered():
    out = []; buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        for last_ in (GVL(), {"codes": 5, "why": 5}, {"codes": ["x"], "why": ["x"]}, "x", 5, None):
            for a in (None, 5, "pat1"):
                for b in (None, 5, ["x"], [None], object()):
                    for c_ in (None, 5, ""):
                        census_off(); ci.CENSUS["m"] = object(); ci.CENSUS["last"] = last_; out.append(ci.census_entered(a, b, c_))
            census_off(); ci.CENSUS["last"] = last_; out.append(ci.census_error(object(), object())); out.append(ci.census_kept())
        census_off(); ci.CENSUS["n"] = None; out.append(ci.census_entered("pat1", ["charge71"], "")); out.append(ci.census_dry()); out.append(ci.census_error("pat1", "")); out.append(ci.census_keep(None)); out.append(ci.census_keep(object(), object(), object())); census_off()
    return out, buf.getvalue()
ODD = odd_entered()
check("8x every word the import prints about ONE visit starts 'GV AT ENTRY' - never 'CENSUS' (a run reads the census's ONE line by its start) - and none of these census steps ever raises on what it is handed",
      lambda: all(l.startswith("GV AT ENTRY") for said in [ED[k][4] for k in ED] + [RD[k]["said"] for k in RD] + [RD2[k]["said"] for k in RD2] + [EE[k][4] for k in EE] for l in said.splitlines()) and len(ODD[0]) == 287 and set(ODD[0]) == {None}
      and all(l.startswith("GV AT ENTRY") for l in ODD[1].splitlines()) and ci.census_dry() is None and ci.census_due(None, None) is False and ci.census_due({}, "x") is False and ci.census_history(object()) is None and ci.census_shown(object()) is None
      and ci.census_kept() is None and ci.census_reads() is False and ci.census_error(None) is None and isinstance(ci.census_line(object(), object())[0], str), lambda: (len(ODD[0]), set(ODD[0]), ODD[1][:300]))


# ---- 9. live runs of the import against the stand-in AdvancedMD --------------------------------------------------------------------------
NM = lambda k: "zz census " + k; DOBK = "1900" + "0101"; DOBQ = "1940" + "0215"
def P_(fid, k, lines, dob=DOBK): return {"pid": fid, "name": NM(k), "dob": dob, "file": "f", "FT1": [{"cpt": c_, "dos": d_, "dx": "I10", "units": "1"} for c_, d_ in lines]}
for k, pid in (("h1", "pat5001"), ("h2", "pat5002"), ("p1", "pat5003"), ("h3", "pat5004")): ci.MATCH[NM(k).upper().strip() + "|" + DOBK] = {"resolved": pid}
ci.MATCH[NM("q1").upper().strip() + "|" + DOBQ] = {"resolved": "pat5001"}      # the same hospice chart in a message with a real date of birth: its visit can carry the reporting line 1123F
BATCH = [P_("h1", "h1", [VIS]), P_("p1", "p1", [VIS]), P_("h2", "h2", CCM), P_("h3", "h3", [VIS])]      # two hospice charts with a visit, one with care management (GV at entry too since 12/5/2026), one chart not on hospice
REGDIR = os.path.join(FEED, "registers"); REG0 = ci.REG; DATED = "feed_import_20261120T0900Z.json"
def run(parsed=BATCH, argv=("--all",), census=HOSPICE, text=None, env=None, keep_copy=False, keep_reg=False, keep_chart=False, prior=None, reg=None, files=None, cut=None, cost=0.0, confirm=False, **echo):
    """one start of the import's main(): the census this start will read, the stand-in AdvancedMD's mood, the registers of earlier batches (prior: file name -> register), other files of the registers folder for this
    start only (files: name -> content), where the start is cut off (cut: (kind of request, the n-th of them)), whether the reporting lines' pilot is taken as proven for it (confirm) - and what came of it"""
    if not keep_copy and os.path.exists(SNAP): os.remove(SNAP)
    clone(WRAP if text is None else text); census_rows(census)
    if not keep_chart: CHART.clear(); CHART.update({"5001": [("99309", "10/03/2026")], "5002": [], "5003": [("99309", "10/03/2026")], "5004": [("99309", "10/03/2026")]})
    ci.REG = ("registers/" + reg) if reg else REG0
    for f in glob.glob(os.path.join(REGDIR, "feed_import_*.json")):
        if not (keep_reg and os.path.basename(f) == os.path.basename(ci.REG)): os.remove(f)
    for name, body in list((prior or {}).items()) + list((files or {}).items()): json.dump(body, open(os.path.join(REGDIR, name), "w"))
    ci.PARSED[:] = parsed; POSTS.clear(); REFUSED.clear(); REFUSED_PAT.clear(); STORED.clear(); DETAILS[:] = []; READS[:] = []; SLEPT[:] = []; STRICT[:] = []; STARTED[:] = []; TIMEOUTS[:] = []; NOW[0] = 1000.0; COST[0] = cost; CUT[0] = cut
    ECHO.update(ECHO0); ECHO.update(echo); ci._ctx.clear(); ci.BATCH_NF.clear(); ci.BATCH_NF_ERR[0] = ""; ci.QUALITY.clear(); ci.QUALITY.update(ci._quality_fresh())
    buf = io.StringIO(); _argv = sys.argv[:]; sys.argv = ["claimocity_import.py"] + list(argv); err = ""
    if env is not None: os.environ["CENSUS_ADVICE"] = env
    _qs = ci.quality_state
    if confirm: ci.quality_state = lambda *a, **k: (_qs(*a, **k), ci.QUALITY.update(confirmed=True))[0]      # the census, not that pilot, is what such a start checks
    try:
        with contextlib.redirect_stdout(buf): ci.main()
    except BaseException as e: err = "%s: %s" % (type(e).__name__, e)
    finally:
        sys.argv = _argv; ECHO.update(ECHO0); os.environ.pop("CENSUS_ADVICE", None); CUT[0] = None; COST[0] = 0.0; ci.quality_state = _qs
        for name in (files or {}): os.remove(os.path.join(REGDIR, name))
    regp = os.path.join(FEED, ci.REG); ci.REG = REG0
    return {"out": buf.getvalue(), "reg": json.load(open(regp)) if os.path.exists(regp) else None, "err": err, "charges": [b for b in POSTS if 'action="updvisitwithnewcharges"' in b], "posts": list(POSTS),
            "off": ci.CENSUS["off"], "how": ci.CENSUS["how"], "proven": ci.CENSUS["proven"], "back": [d for d in DETAILS if d in STORED], "after": [n_ for n_, a_ in READS if a_],
            "whole": [s_[0] for s_ in STRICT if s_[1] == 1 and s_[2] == "0"], "own": len([s_ for s_ in STRICT if s_[2] != "0"]), "latest": (max(STARTED) - 1000.0) if STARTED else None,
            "waits": [x for x in SLEPT if x != 0.6], "timeouts": sorted(set(TIMEOUTS))}
def norm(bodies): return [re.sub(r"vst\d+", "vstN", b) for b in bodies]      # visit numbers never repeat between starts
def calm(bodies): return [b for b in bodies if 'action="gettxhistory"' not in b]      # every request but the census's own reads of a chart
def rows_of(r, key="created"): return {(x["pid"], tuple((x.get("info") or x)["cpts"])): x for x in (r["reg"] or {}).get(key, [])}
def cline(r): return [l for l in r["out"].splitlines() if l.startswith("CENSUS: ")]
def done(r): return r["out"].strip().splitlines()[-1]
def counts(r, **want): return {k: v for k, v in r["reg"]["census"].items() if k != "line"} == dict(ZERO, **want)
def GVS(r): return [("mcode713" in b) for b in r["charges"]]
KEYS = [("pat5001", ("99309",)), ("pat5003", ("99309",)), ("pat5002", ("99487", "99489")), ("pat5004", ("99309",))]
NOKEYS = lambda x: {k: v for k, v in x.items() if k not in ("at", "visit", "charges")}
ZERO = {"gv_visits": 0, "gv_shown": 0, "gv_without": 0, "gv_refused": 0, "gv_not_cause": 0, "gv_unsettled": 0, "gv_not_kept": 0, "gv_error": 0}
HEAD = "CENSUS: 5 chart(s) on the practice census, 4 on hospice (the practice database, census as of 2026-12-04)"; NOH = " - nothing is held for the census"; FORW = " - for William"
NOTYET = " (not proven yet: a visit entered with GV is read back)"; UNREAD = " (not proven yet: the read-back of a visit entered with GV could not be read, the next run reads again)"; PROVED = " (PROVEN in this run: AdvancedMD shows GV on the charge)"
STOP2 = "; 2 visit(s) of a hospice chart entered without GV (GV at entry stopped or paused 2)"; STOP3 = STOP2.replace("2", "3")
STOPPED = " - GV AT ENTRY STOPPED IN THIS RUN: %s; a hospice denial of a visit line is answered by GV + rebill (9/20/2026)"
NOT_ENTERED = " - 1 VISIT(S) OF A HOSPICE CHART NOT ENTERED: AdvancedMD refused each with GV, what it kept is not known, so none was sent again (see the failed rows of this batch)"
MAYBE = " - 1 VISIT(S) OF A HOSPICE CHART MAY BE NOT ENTERED: the send with GV ended in an error or its answer names no charge, so what AdvancedMD kept is not known (see the rows of this batch)"
EARLIER = " - %d VISIT(S) OF A HOSPICE CHART NOT ENTERED by an earlier start of this batch (sent with GV and refused or ended in an error, not sent again by that start - see the batch's failed rows; a later start may have entered them)"

R0 = run(env="off")
check("9a (the ground) the run with the census switched off: four visits entered, none failed, one request per visit, no modifier but the add-on's 25 - and the line says the census was switched off",
      lambda: R0["err"] == "" and sorted(rows_of(R0)) == sorted(KEYS) and R0["reg"]["failed"] == [] and len(R0["charges"]) == 4 and "mcode713" not in "".join(R0["posts"]) and cline(R0) == ["CENSUS: switched off for this run (CENSUS_ADVICE=off)" + NONE_]
      and R0["reg"]["census"]["line"] == cline(R0)[0] and counts(R0) and R0["back"] == [] and R0["whole"] == [], lambda: (R0["err"], sorted(rows_of(R0)), cline(R0), R0["out"][-600:]))
R1 = run()
check("9b with the census, the FIRST run: the same four visits entered, none failed, still ONE request per visit - the three visits of charts on hospice carry GV on every line, the care-management visit too (behind the add-on's 25 - William 12/5/2026), the chart not on hospice goes in exactly as before",
      lambda: R1["err"] == "" and sorted(rows_of(R1)) == sorted(KEYS) and R1["reg"]["failed"] == [] and len(R1["charges"]) == 4 and [[m for m, _p in MODS(b)] for b in R1["charges"]] == [["mcode713"], [""], ["mcode713", "mcode7 mcode713"], ["mcode713"]],
      lambda: (R1["err"], [[m for m, _p in MODS(b)] for b in R1["charges"]], R1["out"][-500:]))
check("9c GV is the only difference to the run without the census: every other request is the same byte for byte, the hospice requests are the same once GV is taken out - and every register ROW is the same row: no row says that a chart is on hospice",
      lambda: norm([ci.census_strip(b) for b in R1["charges"]]) == norm(R0["charges"]) and norm([b for b in R1["posts"] if "updvisitwithnewcharges" not in b]) == norm([b for b in R0["posts"] if "updvisitwithnewcharges" not in b])
      and norm(R1["charges"][1:2]) == norm(R0["charges"][1:2]) and [NOKEYS(rows_of(R1)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS] and all(NOCENSUS(x) for x in rows_of(R1).values()))
L1 = cline(R1)
check("9d THE FIRST VISIT PROVES THE FORM: the first visit that went in with GV is read back (its charge's own detail, read-only) - AdvancedMD shows GV on it, so the second is not read back; the line says PROVEN and the register's counts keep it for every later run",
      lambda: len(R1["back"]) == 1 and R1["proven"] is True and "GV AT ENTRY PROVEN" in R1["out"] and L1 == [HEAD + " - GV at entry in this run: 3 visit(s)" + PROVED + NOH] and R1["reg"]["census"]["line"] == L1[0]
      and counts(R1, gv_visits=3, gv_shown=1), lambda: (R1["back"], L1, R1["reg"].get("census")))
check("9d2 the run prints ONE line that starts 'CENSUS: ' - counts only - above the two QUALITY lines; the DONE line counts the visits with GV and no hospice visit without (none went in without GV)",
      lambda: (lambda o: o.index(L1[0]) + 1 == next(i for i, l in enumerate(o) if l.startswith("QUALITY 1123F")) and o[-1].startswith("DONE ") and ("'%s': 3" % ci.CENSUS_COUNT) in o[-1] and ci.CENSUS_WITHOUT not in o[-1])(R1["out"].strip().splitlines())
      and not re.search(r"500\d", L1[0]) and [l for l in R1["out"].splitlines() if l.startswith("GV AT ENTRY")] == ["GV AT ENTRY pat5001 12/02/2026 ['99309']", "GV AT ENTRY PROVEN - AdvancedMD shows GV on the charge of a visit entered with it", "GV AT ENTRY pat5002 11/30/2026 ['99487', '99489']", "GV AT ENTRY pat5004 12/02/2026 ['99309']"],
      lambda: (L1, [l for l in R1["out"].splitlines() if l.startswith("GV AT ENTRY")], R1["out"].strip().splitlines()[-6:]))
check("9e the saved copy of that read is in the workspace's patient_db/ - and NOTHING of the census is in the import's register but the line and the counts: no key in any row, no modifier, no hospice day",
      lambda: os.path.exists(SNAP) and sorted(json.load(open(SNAP))["charts"]) == ["5001", "5002", "5004", "9"] and "hospice_since" not in json.dumps(R1["reg"]) and "2026-11-01" not in json.dumps(R1["reg"]) and "mcode713" not in json.dumps(R1["reg"])
      and sorted(R1["reg"]["census"]) == sorted(list(ZERO) + ["line"]) and [k for k in R1["reg"] if "census" in k.lower()] == ["census"])
R2 = run(refuse_gv=True); R2s = run(refuse_gv=True, s0=True)
check("9f AdvancedMD REFUSES every request that carries GV: all four visits are entered all the same, none failed - the first hospice visit went twice (with GV, then without, after TWO reads that showed its chart free of it, two seconds apart), every later one once, without GV; the reporting lines' lenient read of the chart is never used",
      lambda: R2["err"] == "" and sorted(rows_of(R2)) == sorted(KEYS) and R2["reg"]["failed"] == [] and GVS(R2) == [True, False, False, False, False] and R2["whole"] == ["5001", "5001"] and R2["own"] == 2 and R2["waits"] == [2.0, 2.0] and R2["after"] == []
      and R2["timeouts"] == [("addvisit", 120), ("getdemographic", R2["timeouts"][1][1]), ("gettxhistory", 20), ("updvisitwithnewcharges", 180)], lambda: (R2["err"], sorted(rows_of(R2)), GVS(R2), R2["reg"]["failed"], R2["whole"], R2["waits"], R2["timeouts"], R2["out"][-700:]))
check("9g ... the request that went in is the no-census request, byte for byte - for the visit that was sent again and for every visit after it - and the rows are the rows of the run without the census: AdvancedMD's words about the refused GV are in no row",
      lambda: norm(R2["charges"][1:]) == norm(R0["charges"]) and re.search(r'<visit id="(vst\d+)"', R2["charges"][0]).group(1) == re.search(r'<visit id="(vst\d+)"', R2["charges"][1]).group(1) and norm(calm(R2["posts"])[:2] + calm(R2["posts"])[3:]) == norm(R0["posts"])
      and [NOKEYS(rows_of(R2)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS] and "not accepted" not in json.dumps(R2["reg"]) and NAME not in json.dumps(R2["reg"]))
L2 = cline(R2)
check("9h ... and the line says it, for William: no visit with GV, two hospice visits entered without, GV AT ENTRY STOPPED IN THIS RUN with the reason - nothing is held; the counts keep the refusal (the next 30 days' runs read it there)",
      lambda: L2 == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOH + STOPPED % WHY_TOOK + FORW] and counts(R2, gv_without=2, gv_refused=1) and ("'%s': 1" % ci.CENSUS_REFUSED) in done(R2)
      and "GV AT ENTRY: refused with GV, entered without pat5001 12/02/2026" in R2["out"] and (R2["off"], R2["how"]) == (WHY_TOOK, "stopped"), lambda: (L2, done(R2)[:300], R2["reg"].get("census")))
check("9h2 a refusal AdvancedMD words success=0, without the word Fault, is a refusal all the same: the run is the run of 9f - the visit goes again without GV and is entered",
      lambda: R2s["err"] == "" and sorted(rows_of(R2s)) == sorted(KEYS) and R2s["reg"]["failed"] == [] and GVS(R2s) == GVS(R2) and cline(R2s) == L2 and R2s["whole"] == ["5001", "5001"] and counts(R2s, gv_without=2, gv_refused=1), lambda: (R2s["err"], GVS(R2s), cline(R2s), R2s["reg"]["failed"]))
R3 = run(refuse_all=True); R3o = run(refuse_all=True, env="off"); R3s = run(refuse_all=True, s0=True)
check("9i AdvancedMD refuses EVERY request (GV is not the cause): each visit ends exactly as it ends with no census - the same failed rows with the same words, nothing entered - after ONE more try without GV for the two visits that carried it before GV at entry stopped (the second refusal stops it: the care-management visit after them goes in without GV)",
      lambda: R3["err"] == "" and R3["reg"]["created"] == [] and sorted(rows_of(R3, "failed")) == sorted(rows_of(R3o, "failed")) == sorted(KEYS) and [rows_of(R3, "failed")[k]["err"] for k in KEYS] == [rows_of(R3o, "failed")[k]["err"] for k in KEYS]
      and GVS(R3) == [True, False, False, True, False, False] and len(R3o["charges"]) == 4 and norm([b for b in R3["charges"] if "mcode713" not in b]) == norm(R3o["charges"]) and all(NOCENSUS(x) and NOCENSUS(x["info"]) for x in rows_of(R3, "failed").values()),
      lambda: (R3["err"], sorted(rows_of(R3, "failed")), GVS(R3), len(R3o["charges"])))
check("9j ... the line says GV was not the cause; after TWO such visits no further visit gets GV in the run (the reason stands in the line, for William); nothing is held, and such a batch pauses nothing - also when each refusal is worded success=0",
      lambda: cline(R3) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + "; 2 visit(s) refused with GV and without it as well (GV was not the cause)" + NOH + STOPPED % WHY_TWICE + FORW]
      and counts(R3, gv_not_cause=2) and ("'%s': 2" % ci.CENSUS_NOT_CAUSE) in done(R3) and hist([(DATED, R3["reg"])]) == (False, "", "") and cline(R3s) == cline(R3) and GVS(R3s) == GVS(R3) and counts(R3s, gv_not_cause=2), lambda: (cline(R3), done(R3)[:400], cline(R3s)))
R4 = run(refuse_gv=True, partial=True); R4v = run(refuse_gv=True, partial="visit")
check("9k THE FIRST WAY A VISIT IS NOT ENTERED - refused with GV while the chart already SHOWS a line of the visit: it is NOT sent a second time (a second send could double it) - one request, a failed row that names the visit AdvancedMD made, as for any such visit - and no further visit gets GV in the run",
      lambda: R4["err"] == "" and sorted(rows_of(R4, "failed")) == [KEYS[0]] and sorted(rows_of(R4)) == sorted(KEYS[1:]) and GVS(R4) == [True, False, False, False] and str(rows_of(R4, "failed")[KEYS[0]].get("empty_visit") or "").startswith("vst")
      and NOCENSUS(rows_of(R4, "failed")[KEYS[0]]) and NOCENSUS(rows_of(R4, "failed")[KEYS[0]]["info"]) and norm(R4["charges"][1:]) == norm(R0["charges"][1:]) and R4["whole"] == ["5001"] and R4["waits"] == [2.0] and R4["after"] == [],
      lambda: (R4["err"], sorted(rows_of(R4, "failed")), GVS(R4), R4["whole"], R4["waits"]))
L4 = cline(R4)
check("9l ... and the line says so in plain words: the visit was NOT ENTERED - the line does NOT say that nothing is held - GV AT ENTRY STOPPED, for William; the counts keep it and the DONE line counts it",
      lambda: L4 == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOT_ENTERED + STOPPED % WHY_CHART + FORW] and "nothing is held" not in L4[0] and counts(R4, gv_without=2, gv_unsettled=1)
      and ("'%s': 1" % ci.CENSUS_UNSHOWN) in done(R4) and "GV AT ENTRY: refused with GV and NOT sent again without it pat5001 12/02/2026 - the chart shows part of it" in R4["out"], lambda: (L4, done(R4)[:300]))
check("9l2 ... the same when the kept line is shown ONLY by the visit's own history (the chart's pages do not show it): the census asks for the visit's own history too - NOT sent a second time",
      lambda: R4v["err"] == "" and sorted(rows_of(R4v, "failed")) == [KEYS[0]] and GVS(R4v) == [True, False, False, False] and cline(R4v) == L4 and R4v["whole"] == ["5001"] and R4v["own"] == 1 and counts(R4v, gv_without=2, gv_unsettled=1), lambda: (R4v["err"], GVS(R4v), cline(R4v), R4v["whole"], R4v["own"]))
R4b = run(refuse_gv=True, chart="fault"); R4c = run(refuse_gv=True, chart="raise"); R4e = run(refuse_gv=True, chart="once")
check("9m ... the same when the chart CANNOT BE READ FREE OF IT TWICE after the refusal - every answer a Fault, every read an error, or one good read and Faults from then on: five reads, 30 seconds of waiting, then NOT sent a second time (an answer that is a Fault is never taken for an empty chart); the other visits go in",
      lambda: all(r["err"] == "" and sorted(rows_of(r, "failed")) == [KEYS[0]] and sorted(rows_of(r)) == sorted(KEYS[1:]) and GVS(r) == [True, False, False, False] and r["whole"] == ["5001"] * 5 and r["waits"] == [2.0, 2.0, 4.0, 8.0, 14.0] and r["after"] == []
                  and cline(r) == L4 and "- the chart could not be read free of it twice" in r["out"] and counts(r, gv_without=2, gv_unsettled=1) for r in (R4b, R4c, R4e)), lambda: [(r["err"], GVS(r), r["whole"], r["waits"], cline(r)) for r in (R4b, R4c, R4e)])
R4d = run(refuse_gv=True, chart="flaky")
check("9n ... but failed reads alone do not leave a visit un-entered: two Fault answers, then two reads that show the chart free - the visit goes in without GV, and the run is the run of 9f",
      lambda: R4d["err"] == "" and sorted(rows_of(R4d)) == sorted(KEYS) and R4d["reg"]["failed"] == [] and GVS(R4d) == [True, False, False, False, False] and R4d["whole"] == ["5001"] * 4 and R4d["waits"] == [2.0, 2.0, 4.0, 8.0] and cline(R4d) == L2, lambda: (R4d["err"], GVS(R4d), R4d["whole"], cline(R4d)))
R5 = run(refuse_gv=True, raise_second=True)
check("9o the second send (without GV) ends in a time-out: handled like an error of the first send - that visit is a failed row with the error, and the run goes on: every later visit is entered, without GV",
      lambda: R5["err"] == "" and sorted(rows_of(R5)) == sorted(KEYS[1:]) and len(R5["reg"]["failed"]) == 1 and R5["reg"]["failed"][0]["pid"] == "pat5001" and "read timed out" in R5["reg"]["failed"][0]["err"] and "ERR pat5001" in R5["out"]
      and GVS(R5) == [True, False, False, False, False] and norm(R5["charges"][2:]) == norm(R0["charges"][1:]) and NOCENSUS(R5["reg"]["failed"][0]), lambda: (R5["err"], sorted(rows_of(R5)), R5["reg"]["failed"], GVS(R5)))
check("9p ... nobody knows what AdvancedMD kept of it: the line says NOT ENTERED, not that nothing is held, and why GV at entry stopped, for William; the DONE line counts it",
      lambda: cline(R5) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOT_ENTERED + STOPPED % WHY_ERROR + FORW] and counts(R5, gv_without=2, gv_unsettled=1) and ("'%s': 1" % ci.CENSUS_UNSHOWN) in done(R5), lambda: (cline(R5), done(R5)[:300]))
R5b = run(raise_gv=True); R5bo = run(raise_gv=True, env="off"); R5c = run(no_charge=True)
check("9p2 THE SECOND WAY - the send that CARRIED GV ends in an error (a time-out): main() does with it what it did before 12/5/2026 (a failed row with the error, the run goes on), nothing is sent again - and the census says what it cannot know: the line says MAY BE NOT ENTERED, not that nothing is held; no further visit gets GV; the batch counts it",
      lambda: R5b["err"] == "" and sorted(rows_of(R5b)) == sorted(KEYS[1:]) and len(R5b["reg"]["failed"]) == 1 and R5b["reg"]["failed"][0]["pid"] == "pat5001" and "read timed out" in R5b["reg"]["failed"][0]["err"] and "ERR pat5001" in R5b["out"]
      and GVS(R5b) == [True, False, False, False] and NOCENSUS(R5b["reg"]["failed"][0]) and R5b["whole"] == [] and cline(R5b) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + MAYBE + STOPPED % WHY_SEND + FORW]
      and counts(R5b, gv_without=2, gv_error=1) and ("'%s': 1" % ci.CENSUS_ERROR) in done(R5b) and "GV AT ENTRY: the send of a visit with GV ended in an error pat5001 12/02/2026" in R5b["out"]
      and len(R5bo["charges"]) == 4 and "mcode713" not in "".join(R5bo["posts"]), lambda: (R5b["err"], sorted(rows_of(R5b)), R5b["reg"]["failed"], GVS(R5b), cline(R5b), done(R5b)[:300]))
check("9p3 ... and AdvancedMD's answer to a visit sent with GV names NO CHARGE: the visit's row is the row main() always wrote for such an answer, the census never counts it as entered with GV - MAY BE NOT ENTERED, GV at entry stops, for William",
      lambda: R5c["err"] == "" and GVS(R5c) == [True, False, False, False] and R5c["back"] == [] and cline(R5c) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + MAYBE + STOPPED % WHY_NO_CHARGE + FORW]
      and counts(R5c, gv_without=2, gv_error=1) and ("'%s': 1" % ci.CENSUS_ERROR) in done(R5c) and rows_of(R5c)[KEYS[0]]["charges"] == [] and all(NOCENSUS(x) for x in rows_of(R5c).values()), lambda: (R5c["err"], GVS(R5c), cline(R5c), R5c["reg"]["created"][:1]))
RK = run(drop_gv=True)
check("9q AdvancedMD TAKES the visit but keeps no GV on its charge (the read-back shows it): the visit is in - it is not counted as entered with GV - GV at entry stops, and the line says it for William; nothing is held",
      lambda: RK["err"] == "" and sorted(rows_of(RK)) == sorted(KEYS) and RK["reg"]["failed"] == [] and GVS(RK) == [True, False, False, False] and len(RK["back"]) == 1
      and cline(RK) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + STOP2 + NOH + STOPPED % WHY_KEPT + FORW] and counts(RK, gv_without=2, gv_not_kept=1) and ("'%s': 1" % ci.CENSUS_NOT_KEPT) in done(RK)
      and "GV AT ENTRY NOT KEPT pat5001 12/02/2026" in RK["out"], lambda: (RK["err"], GVS(RK), RK["back"], cline(RK)))
RU = run(detail="fault"); RU2 = run(detail="none"); RU3 = run(detail="raise")
check("9r the read-back cannot be read (a Fault, an answer without the charge, an error): nothing is concluded - the three hospice visits go in with GV and are counted, GV at entry stays unproven, the line says that the read-back could not be read - and no second read-back is asked for in this start (the next start reads again)",
      lambda: all(r["err"] == "" and GVS(r) == [True, False, True, True] and len(r["back"]) == 1 and r["proven"] is False and cline(r) == [HEAD + " - GV at entry in this run: 3 visit(s)" + UNREAD + NOH] and counts(r, gv_visits=3)
                  and "GV AT ENTRY: the read-back of a visit entered with GV could not be read" in r["out"] for r in (RU, RU2, RU3)), lambda: [(r["err"], GVS(r), r["back"], cline(r)) for r in (RU, RU2, RU3)])
_PR = lambda day, **c_: {"feed_import_%sT1200Z.json" % day: {"created": [], "skipped": [], "failed": [], "census": dict({"line": "CENSUS: x"}, **c_)}}
PRIOR_REFUSED = _PR("20261110", gv_refused=1); PRIOR_SHOWN = _PR("20261101", gv_visits=3, gv_shown=1); PRIOR_OLD = _PR("20261015", gv_unsettled=1); PRIOR_HELD = _PR("20261110", gv_unsettled=1); PRIOR_ERROR = _PR("20261110", gv_error=1)
R9 = run(prior=PRIOR_REFUSED)
check("9s PAUSED: ten days after a batch in which AdvancedMD did not take a visit with GV (and GV at entry not proven) the run does not repeat the form - it is the run without the census, byte for byte - and the line says until when; this is no stop of this run, so nothing goes to the top",
      lambda: R9["err"] == "" and norm(R9["posts"]) == norm(R0["posts"]) and sorted(rows_of(R9)) == sorted(KEYS) and R9["how"] == "paused" and R9["back"] == []
      and cline(R9) == [HEAD + " - GV at entry " + PAUSED % ("12/10/2026", "11/10/2026") + STOP3 + NOH] and counts(R9, gv_without=3), lambda: (R9["err"], cline(R9)))
R10 = run(prior=PRIOR_SHOWN); R11 = run(prior=dict(PRIOR_SHOWN, **PRIOR_REFUSED)); R12 = run(prior=PRIOR_OLD)
check("9t PROVEN by an earlier batch's register: GV goes in and nothing is read back - also when a later batch counted a refusal (proven comes first); and a pause is over after 30 days: the form is tried again, and read back",
      lambda: all(r["err"] == "" and GVS(r) == [True, False, True, True] and r["back"] == [] and cline(r) == [HEAD + " - GV at entry in this run: 3 visit(s)" + NOH] and counts(r, gv_visits=3) for r in (R10, R11))
      and GVS(R12) == [True, False, True, True] and len(R12["back"]) == 1 and cline(R12) == L1, lambda: [(r["err"], GVS(r), r["back"], cline(r)) for r in (R10, R11, R12)])
R13 = run(prior=dict(PRIOR_SHOWN, **PRIOR_HELD)); R13b = run(prior=dict(PRIOR_SHOWN, **PRIOR_ERROR))
check("9t2 ... but a batch that left a visit NOT ENTERED, or of which nobody knows, rests GV at entry for 30 days ALSO when it is proven: the run is the run without the census, byte for byte, and the line says until when and why",
      lambda: all(r["err"] == "" and norm(r["posts"]) == norm(R0["posts"]) and sorted(rows_of(r)) == sorted(KEYS) and (r["how"], r["proven"]) == ("paused", True) and r["back"] == []
                  and cline(r) == [HEAD + " - GV at entry " + PAUSED2 % ("12/10/2026", "11/10/2026") + STOP3 + NOH] and counts(r, gv_without=3) for r in (R13, R13b)), lambda: [(r["err"], r["how"], cline(r)) for r in (R13, R13b)])
S1 = run(argv=("--limit", "1"), reg=DATED); S2 = run(keep_reg=True, keep_copy=True, reg=DATED)
check("9u a SECOND START of the same batch adds to the batch's counts and says what the first start did: the first entered one visit with GV (proven), the second the rest - with GV, not read back again",
      lambda: S1["err"] == S2["err"] == "" and sorted(rows_of(S1)) == [KEYS[0]] and sorted(rows_of(S2)) == sorted(KEYS) and GVS(S1) == [True] and GVS(S2) == [False, True, True] and len(S1["back"]) == 1 and S2["back"] == []
      and cline(S1) == [HEAD + " - GV at entry in this run: 1 visit(s)" + PROVED + NOH] and counts(S1, gv_visits=1, gv_shown=1)
      and cline(S2) == [HEAD + " - GV at entry in this run: 2 visit(s)" + "; earlier start(s) of this batch: 1 visit(s) entered with GV" + NOH] and counts(S2, gv_visits=3, gv_shown=1), lambda: (S1["err"], S2["err"], cline(S1), cline(S2), S2["reg"].get("census")))
U1 = run(refuse_gv=True, argv=("--limit", "1"), reg=DATED); U2 = run(keep_reg=True, reg=DATED)
check("9u2 ... a second start after a start whose GV visit was refused and entered without: GV at entry is paused by this batch's own counts, the rest goes in without GV, and the line still says what the first start saw",
      lambda: U1["err"] == U2["err"] == "" and GVS(U1) == [True, False] and GVS(U2) == [False, False, False] and sorted(rows_of(U2)) == sorted(KEYS) and U2["how"] == "paused"
      and cline(U2) == [HEAD + " - GV at entry " + PAUSED % ("12/20/2026", "11/20/2026") + STOP2 + "; earlier start(s) of this batch: 1 visit(s) refused with GV and entered without" + NOH] and counts(U2, gv_without=2, gv_refused=1), lambda: (U1["err"], U2["err"], GVS(U2), cline(U2), U2["reg"].get("census")))
T1 = run(refuse_gv=True, partial=True, reg=DATED); T2 = run(keep_reg=True, keep_chart=True, reg=DATED); T3 = run(keep_reg=True, keep_chart=True, reg=DATED, env="off"); T4 = run(keep_reg=True, keep_chart=True, reg=DATED, census={"why": DOWN})
check("9v a second start after a start that left a visit NOT ENTERED: GV at entry is paused (this batch's own counts), and the second start's line still does not say that nothing is held - it names the visit of the earlier start, for William; the counts stay",
      lambda: T1["err"] == T2["err"] == "" and cline(T1) == L4 and T2["charges"] == [] and T2["how"] == "paused"
      and cline(T2) == [HEAD + " - GV at entry " + PAUSED % ("12/20/2026", "11/20/2026") + EARLIER % 1 + FORW]
      and "nothing is held" not in cline(T2)[0] and counts(T2, gv_without=2, gv_unsettled=1), lambda: (T1["err"], T2["err"], cline(T2), T2["reg"].get("census")))
check("9v2 ... also a later start that has NO census at all (switched off, or the practice database down): its line does not say that nothing is held either - it names the visit the earlier start left, for William - and the batch's counts stay in the register",
      lambda: T3["err"] == T4["err"] == "" and cline(T3) == ["CENSUS: switched off for this run (CENSUS_ADVICE=off) - every charge goes exactly as without the census" + EARLIER % 1 + FORW]
      and cline(T4) == ["CENSUS: not read (%s) - every charge goes exactly as without the census" % DOWN + EARLIER % 1 + FORW] and all("nothing is held" not in cline(r)[0] and counts(r, gv_without=2, gv_unsettled=1) for r in (T3, T4)),
      lambda: (T3["err"], T4["err"], cline(T3), cline(T4), T4["reg"].get("census")))
C1 = run(cut=("detail", 1), reg=DATED); C2 = run(keep_reg=True, reg=DATED)
check("9v3 A START THAT IS CUT OFF during the read-back of the first visit entered with GV: the visit's row is ALREADY in the register file (written before the read-back asks AdvancedMD anything) - so the next start does not enter that visit a second time, enters the rest, and proves the form",
      lambda: C1["err"].startswith("KeyboardInterrupt") and sorted(rows_of(C1)) == [KEYS[0]] and len(C1["charges"]) == 1 and C2["err"] == "" and sorted(rows_of(C2)) == sorted(KEYS) and GVS(C2) == [False, True, True] and len(C2["back"]) == 1
      and cline(C2) == [HEAD + " - GV at entry in this run: 2 visit(s)" + PROVED + NOH], lambda: (C1["err"], sorted(rows_of(C1)), C2["err"], GVS(C2), cline(C2)))
C3 = run(refuse_gv=True, cut=("gettxhistory", 1), reg=DATED); C4 = run(keep_reg=True, reg=DATED)
check("9v4 ... cut off WHILE THE CHART IS READ after a refusal: the register file already counts that visit as not entered and its line says NOT ENTERED, for William (never an older 'nothing is held') - so the next start rests GV at entry, enters every visit without it, and its line still names the visit the first start left",
      lambda: C3["err"].startswith("KeyboardInterrupt") and C3["reg"]["created"] == [] and C3["reg"]["census"] == dict(ZERO, gv_unsettled=1, line=HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + NOT_ENTERED + FORW)
      and C4["err"] == "" and sorted(rows_of(C4)) == sorted(KEYS) and "mcode713" not in "".join(C4["posts"]) and C4["how"] == "paused"
      and cline(C4) == [HEAD + " - GV at entry " + PAUSED % ("12/20/2026", "11/20/2026") + STOP3 + EARLIER % 1 + FORW] and counts(C4, gv_without=3, gv_unsettled=1), lambda: (C3["err"], C3["reg"], C4["err"], cline(C4)))
C5 = run(refuse_gv=True, partial=True, cut=("addvisit", 2), reg=DATED); C6 = run(raise_gv=True, cut=("addvisit", 2), reg=DATED)
check("9v5 ... cut off at the NEXT visit: what the census knows of the visit before - not entered, GV at entry stopped and why; or a send with GV that ended in an error - is in the register file with that visit's row, line and counts as they stood",
      lambda: C5["err"].startswith("KeyboardInterrupt") and sorted(rows_of(C5, "failed")) == [KEYS[0]] and C5["reg"]["census"] == dict(ZERO, gv_unsettled=1, line=HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + NOT_ENTERED + STOPPED % WHY_CHART + FORW)
      and C6["err"].startswith("KeyboardInterrupt") and [x["pid"] for x in C6["reg"]["failed"]] == ["pat5001"] and C6["reg"]["census"] == dict(ZERO, gv_error=1, line=HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + MAYBE + STOPPED % WHY_SEND + FORW),
      lambda: (C5["err"], C5["reg"].get("census"), C6["err"], C6["reg"].get("census")))
C7 = run(cut=("addvisit", 2), reg=DATED); C8 = run(keep_reg=True, reg=DATED)
check("9v6 ... cut off at the NEXT visit after a visit that went in WITH GV and was read back showing it: that visit's row, its count and the PROOF are in the register file with the line as it stood - so the next start knows that GV at entry is proven: it reads nothing back and its line says what the first start did",
      lambda: C7["err"].startswith("KeyboardInterrupt") and sorted(rows_of(C7)) == [KEYS[0]] and C7["reg"]["census"] == dict(ZERO, gv_visits=1, gv_shown=1, line=HEAD + " - GV at entry in this run: 1 visit(s)" + PROVED + NOH)
      and C8["err"] == "" and sorted(rows_of(C8)) == sorted(KEYS) and GVS(C8) == [False, True, True] and C8["proven"] is True and C8["back"] == [] and cline(C8) == cline(S2) and counts(C8, gv_visits=3, gv_shown=1),
      lambda: (C7["err"], C7["reg"] and C7["reg"].get("census"), C8["err"], GVS(C8), C8["back"], cline(C8)))
_AS = "2026-12-04"; _MOST = [dict(x) for x in HOSPICE] + [{"chart_id": "pat%d" % (6000 + i), "hospice": True, "hospice_since": "2026-11-01", "as_of": _AS} for i in range(20)]
for _label, _kw, _want in (("the practice database cannot be reached and there is no saved copy", {"census": {"why": DOWN}}, NOT_READ % DOWN), ("the census view is empty", {"census": []}, NOT_READ % "the census view is empty"),
                           ("the helper does not load", {"text": "def census(:\n"}, "CENSUS: not read (SyntaxError)" + NONE_), ("the helper raises when asked", {"text": "def census(): raise KeyError('x')\n"}, "CENSUS: not read (KeyError)" + NONE_),
                           ("the census lists none of the batch's charts", {"census": [{"chart_id": "pat9", "hospice": True, "hospice_since": "2026-11-01", "as_of": _AS}]}, "CENSUS: 1 chart(s) on the practice census, 1 on hospice (the practice database, census as of 2026-12-04) - GV at entry in this run: 0 visit(s)" + NOTYET + NOH),
                           ("hospice began after every visit of the batch", {"census": [dict(x, hospice_since="2026-12-04") for x in HOSPICE]}, HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + NOH),
                           ("the view writes its chart ids as bare numbers (they may be the front desk's chart numbers)", {"census": [dict(x, chart_id=x["chart_id"][3:]) for x in HOSPICE]}, NOT_READ % "the census view answered 5 row(s) and none carries a chart id written as AdvancedMD writes it (pat12345)"),
                           ("the view names no day it was last brought up to date", {"census": [{k: v for k, v in x.items() if k != "as_of"} for x in HOSPICE]}, NOT_READ % "the census view names no day it was last brought up to date (as_of)"),
                           ("the view shows nearly every chart on hospice", {"census": _MOST}, NOT_READ % "the census view shows 24 of its 25 chart(s) on hospice - more than half is not a census"),
                           ("the census was last brought up to date five weeks before it is read", {"census": [dict(x, as_of="2026-11-01") for x in HOSPICE]}, HEAD.replace(_AS, "2026-11-01") + " [the census was last brought up to date more than 14 days before it was read: GV only for dates of service up to that day] - GV at entry in this run: 0 visit(s)" + NOTYET + NOH)):
    _r = run(**_kw)
    check("9w %s: the run is the run without the census - the same requests byte for byte, the same four visits entered, none failed, nothing read back - and the line says why" % _label,
          lambda: _r["err"] == "" and norm(_r["posts"]) == norm(R0["posts"]) and sorted(rows_of(_r)) == sorted(KEYS) and _r["reg"]["failed"] == [] and [NOKEYS(rows_of(_r)[k]) for k in KEYS] == [NOKEYS(rows_of(R0)[k]) for k in KEYS]
          and cline(_r) == [_want] and counts(_r) and _r["back"] == [], lambda: (_r["err"], cline(_r), len(_r["posts"]), len(R0["posts"])))
R6 = run(); R7 = run(census={"why": DOWN}, keep_copy=True)
check("9x the practice database down in the NEXT start, the copy of the last read in the workspace: the visits of the hospice charts still go in with GV (their dates of service are not after the copy's day), and the line names the copy",
      lambda: R7["err"] == "" and GVS(R7) == [True, False, True, True] and cline(R7) == ["CENSUS: 5 chart(s) on the practice census, 4 on hospice (the saved copy of 2026-12-05, census as of 2026-12-04) [the copy answers for dates of service up to its own day] [%s] - GV at entry in this run: 3 visit(s)" % DOWN + PROVED + NOH], lambda: (R7["err"], cline(R7)))
R8 = run(argv=("--dry",))
check("9y a dry run sends no visit, reads nothing back and writes no register - and its line says what a live run WOULD do: three visits with GV (the care-management visit too), none without; the DONE line counts them as a dry run's",
      lambda: R8["err"] == "" and R8["reg"] is None and not any("addvisit" in b or "updvisitwithnewcharges" in b for b in R8["posts"]) and R8["out"].count("\nDRY ") + R8["out"].startswith("DRY ") == 4 and R8["back"] == []
      and cline(R8) == [HEAD + " - a live run would enter 3 visit(s) with GV" + NOH]
      and ("'%s': 3" % ci.CENSUS_DRY) in done(R8) and ci.CENSUS_DRY_WITHOUT not in done(R8) and ci.CENSUS_COUNT not in done(R8) and ci.CENSUS_WITHOUT not in done(R8), lambda: (R8["err"], cline(R8), done(R8)[:400]))
R8b = run(argv=("--dry",), prior=PRIOR_REFUSED)
check("9y1 ... a dry run while GV at entry rests (an earlier batch's refusal, ten days ago): it sends and writes nothing, and its line says that a live run would enter every hospice visit WITHOUT GV and why; the DONE line counts them as a dry run's",
      lambda: R8b["err"] == "" and R8b["reg"] is None and not any("addvisit" in b or "updvisitwithnewcharges" in b for b in R8b["posts"]) and R8b["out"].count("\nDRY ") + R8b["out"].startswith("DRY ") == 4 and R8b["back"] == []
      and cline(R8b) == [HEAD + " - a live run would enter 0 visit(s) with GV; 3 visit(s) of a hospice chart would go in without GV (GV at entry stopped or paused 3)" + NOH]
      and ("'%s': 3" % ci.CENSUS_DRY_WITHOUT) in done(R8b) and ci.CENSUS_DRY not in done(R8b) and ci.CENSUS_COUNT not in done(R8b) and ci.CENSUS_WITHOUT not in done(R8b), lambda: (R8b["err"], cline(R8b), done(R8b)[:400]))
# A VISIT THAT CARRIES THE REPORTING LINE 1123F, in whole runs: the chart's insurance check of an earlier batch released it with Medicare leading, the message brings a real date of birth
QBATCH = [P_("h1", "q1", [VIS], dob=DOBQ)]; VERIFY = {"feed_verify_20261101T1200Z.json": {"pat5001": {"decision": "RELEASE", "lead": {"code": "FLO02"}}}}; QKEY = ("pat5001", ("99309",))
QMODS = lambda r: [MODS(b) for b in r["charges"]]; PV = ci.PCODE["99309"]; PQ = ci.QUALITY_PCODE
NOQ = lambda x: {k: v for k, v in NOKEYS(x).items() if k != "quality_charge"}      # the reporting line's charge id never repeats between starts either
Q9 = {"ground": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, env="off"), "unproven": run(parsed=QBATCH, files=VERIFY), "proven": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN),
      "refused": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, refuse_gv=True), "unread": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, refuse_gv=True, chart="fault"),
      "part": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, refuse_gv=True, partial=True), "unread_ground": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, refuse_all=True, chart="fault", env="off")}
check("9y2 (the ground) a visit that carries the reporting line 1123F, in a whole run with no census: one request, the visit line and the reporting line, no modifier - and while GV at entry is NOT proven the census changes nothing of it (the same request byte for byte; the line counts the visit and says why)",
      lambda: Q9["ground"]["err"] == Q9["unproven"]["err"] == "" and QMODS(Q9["ground"]) == [[("", PV), ("", PQ)]] and rows_of(Q9["ground"])[QKEY].get("quality_codes") == ["1123F"] and norm(Q9["unproven"]["posts"]) == norm(Q9["ground"]["posts"])
      and cline(Q9["unproven"]) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + "; 1 visit(s) of a hospice chart entered without GV (a reporting line before GV at entry is proven 1)" + NOH] and counts(Q9["unproven"], gv_without=1),
      lambda: (Q9["ground"]["err"], QMODS(Q9["ground"]), Q9["ground"]["out"][-900:], cline(Q9["unproven"])))
check("9y3 ... once GV at entry is PROVEN (an earlier batch's register): GV on the visit line, no modifier on the reporting line, one request, the same row. AdvancedMD refuses it with GV and the chart reads free of it twice: the SAME visit goes again without GV and WITH its reporting line - the no-census request, byte for byte - and is entered with the line",
      lambda: Q9["proven"]["err"] == Q9["refused"]["err"] == "" and QMODS(Q9["proven"]) == [[("mcode713", PV), ("", PQ)]] and NOQ(rows_of(Q9["proven"])[QKEY]) == NOQ(rows_of(Q9["ground"])[QKEY])
      and cline(Q9["proven"]) == [HEAD + " - GV at entry in this run: 1 visit(s)" + NOH] and Q9["proven"]["back"] == [] and QMODS(Q9["refused"]) == [[("mcode713", PV), ("", PQ)], [("", PV), ("", PQ)]] and norm(Q9["refused"]["charges"][1:]) == norm(Q9["ground"]["charges"])
      and NOQ(rows_of(Q9["refused"])[QKEY]) == NOQ(rows_of(Q9["ground"])[QKEY]) and all(str(rows_of(Q9[k])[QKEY].get("quality_charge")).startswith("charge") for k in ("ground", "proven", "refused"))
      and Q9["refused"]["reg"]["failed"] == [] and Q9["refused"]["after"] == []
      and cline(Q9["refused"]) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOH + STOPPED % WHY_TOOK + FORW], lambda: (Q9["proven"]["err"], QMODS(Q9["proven"]), cline(Q9["proven"]), Q9["refused"]["err"], QMODS(Q9["refused"]), cline(Q9["refused"])))
check("9y4 ... refused with GV and the chart CANNOT BE READ (every answer a Fault), or shows part of the visit: NO step of the import sends that visit again - ONE charge request in the whole run. The reporting line's own step does not read the chart again and does not send: it takes the census's finding, and the failed row carries it",
      lambda: all(Q9[k]["err"] == "" and len(Q9[k]["charges"]) == 1 and Q9[k]["after"] == [] and Q9[k]["reg"]["created"] == [] and [x["pid"] for x in Q9[k]["reg"]["failed"]] == ["pat5001"] and str(Q9[k]["reg"]["failed"][0].get("empty_visit") or "").startswith("vst")
                  and cline(Q9[k]) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOT_ENTERED + STOPPED % WHY_CHART + FORW] and counts(Q9[k], gv_unsettled=1) and NOCENSUS(Q9[k]["reg"]["failed"][0]) for k in ("unread", "part"))
      and Q9["unread"]["reg"]["failed"][0].get("stored") == ["chart not read: RuntimeError"] and Q9["unread"]["whole"] == ["5001"] * 5 and Q9["part"]["reg"]["failed"][0].get("stored") == [["99309", "12/02/2026"]] and Q9["part"]["whole"] == ["5001"],
      lambda: [(Q9[k]["err"], len(Q9[k]["charges"]), Q9[k]["after"], Q9[k]["reg"]["failed"], cline(Q9[k])) for k in ("unread", "part")])
check("9y5 the same refusal with NO census: the reporting line's own step reads the chart itself - STRICTLY since 12/5/2026 (pull request 55; until then it took the Fault for a chart with no charge and sent the visit a second time): a Fault is no read of the chart: the step tries its read three times (every answer a Fault), then the visit is NOT sent a second time - ONE charge request, and a failed row names the visit AdvancedMD made: 'chart not read: HistoryFault'",
      lambda: Q9["unread_ground"]["err"] == "" and len(Q9["unread_ground"]["charges"]) == 1 and Q9["unread_ground"]["after"] == ["5001"] * 3 and Q9["unread_ground"]["whole"] == []
      and [x["pid"] for x in Q9["unread_ground"]["reg"]["failed"]] == ["pat5001"] and str(Q9["unread_ground"]["reg"]["failed"][0].get("empty_visit") or "").startswith("vst")
      and Q9["unread_ground"]["reg"]["failed"][0].get("stored") == ["chart not read: HistoryFault"], lambda: (Q9["unread_ground"]["err"], len(Q9["unread_ground"]["charges"]), Q9["unread_ground"]["after"], Q9["unread_ground"]["reg"]["failed"]))
QM = {"taken": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, confirm=True), "part": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, refuse_gv=True, partial=True, confirm=True),
      "unread": run(parsed=QBATCH, files=VERIFY, prior=PRIOR_SHOWN, refuse_gv=True, chart="fault", confirm=True)}; PM = ci.MVP_PCODE
check("9y6 ... a visit that carries 1123F AND the option code M0004 (the reporting lines' pilot taken as proven for these starts - the census, not that pilot, is checked here) goes in as one request with GV on its visit line only. Refused with GV while the chart cannot be read, or shows part of it: the M0004 step and the 1123F step BOTH take what the census's strict reads found - neither reads the chart its own way, neither sends the visit again: ONE charge request in the whole run, a failed row, NOT ENTERED, for William",
      lambda: QM["taken"]["err"] == "" and QMODS(QM["taken"]) == [[("mcode713", PV), ("", PQ), ("", PM)]] and QM["taken"]["reg"]["failed"] == [] and sorted(rows_of(QM["taken"])) == [QKEY]
      and all(QM[k]["err"] == "" and QMODS(QM[k]) == [[("mcode713", PV), ("", PQ), ("", PM)]] and QM[k]["after"] == [] and QM[k]["reg"]["created"] == [] and [x["pid"] for x in QM[k]["reg"]["failed"]] == ["pat5001"]
              and str(QM[k]["reg"]["failed"][0].get("empty_visit") or "").startswith("vst") and cline(QM[k]) == [HEAD + " - GV at entry in this run: 0 visit(s)" + NOT_ENTERED + STOPPED % WHY_CHART + FORW] and counts(QM[k], gv_unsettled=1) for k in ("part", "unread"))
      and QM["unread"]["reg"]["failed"][0].get("stored") == ["chart not read: RuntimeError"] and QM["part"]["reg"]["failed"][0].get("stored") == [["99309", "12/02/2026"]],
      lambda: [(QM[k]["err"], QMODS(QM[k]), QM[k]["after"], QM[k]["reg"] and QM[k]["reg"]["failed"], cline(QM[k])) for k in QM])
RB = run(census=[dict(HOSPICE[0]), dict(HOSPICE[1], hospice_until="11/20/26"), dict(HOSPICE[2]), dict(HOSPICE[3]), dict(HOSPICE[4], hospice_until="Nov 20, 2026")])
BADHEAD = "CENSUS: 5 chart(s) on the practice census, 2 on hospice (the practice database, census as of 2026-12-04) [2 row(s) on hospice with an end day that does not read as a day: no GV for them]"
check("9y7 a whole run with a census whose hospice rows for two charts write the END day in a form the helper does not read (11/20/26, Nov 20, 2026): their visits go in WITHOUT GV, exactly as before 12/5/2026 - never as if their stays had no end - nothing is held, and the line says how many such rows there were; the third hospice chart's care-management visit carries GV and proves the form",
      lambda: RB["err"] == "" and sorted(rows_of(RB)) == sorted(KEYS) and RB["reg"]["failed"] == [] and len(RB["charges"]) == 4 and [[m for m, _p in MODS(b)] for b in RB["charges"]] == [[""], [""], ["mcode713", "mcode7 mcode713"], [""]] and len(RB["back"]) == 1
      and cline(RB) == [BADHEAD + " - GV at entry in this run: 1 visit(s)" + PROVED + NOH] and counts(RB, gv_visits=1, gv_shown=1),
      lambda: (RB["err"], cline(RB), RB["reg"] and RB["reg"].get("census"), [[m for m, _p in MODS(b)] for b in RB["charges"]]))
ALL9 = [R0, R1, R2, R2s, R3, R3o, R3s, R4, R4v, R4b, R4c, R4e, R4d, R5, R5b, R5bo, R5c, RK, RU, RU2, RU3, R9, R10, R11, R12, R13, R13b, S1, S2, U1, U2, T1, T2, T3, T4, C2, C4, R6, R7, R8, R8b, RB] + [Q9[k] for k in sorted(Q9)]      # forty-nine starts that ended by themselves
HELD9 = [R4, R4v, R4b, R4c, R4e, R5, R5b, R5c, T1, T2, T3, T4, C4, Q9["part"], Q9["unread"]]                           # ... fifteen of them with a visit that was not entered, or of which nobody knows
check("9z1 in every one of these starts the import ended by itself (no start raised) and printed exactly ONE line that starts 'CENSUS' - no word about a single visit starts that way",
      lambda: len(ALL9) == 49 and all(r["err"] == "" and len(cline(r)) == 1 and len([l for l in r["out"].splitlines() if l.startswith("CENSUS")]) == 1 for r in ALL9), lambda: [(i, r["err"], cline(r)) for i, r in enumerate(ALL9) if r["err"] or len(cline(r)) != 1][:3])
check("9z2 the line says that nothing is held in every start but the fifteen that left a visit un-entered or unknown - there it says NOT ENTERED instead, never both; and a line that is for William ends with those words",
      lambda: all(("nothing is held for the census" in cline(r)[0]) != ("NOT ENTERED" in cline(r)[0]) for r in ALL9) and [r for r in ALL9 if "NOT ENTERED" in cline(r)[0]] == [r for r in ALL9 if any(r is h for h in HELD9)] and len(HELD9) == 15
      and all(cline(r)[0].endswith("nothing is held for the census") or cline(r)[0].endswith(FORW) for r in ALL9) and all(cline(r)[0].endswith(FORW) for r in HELD9), lambda: [cline(r)[0][-200:] for r in ALL9 if ("nothing is held for the census" in cline(r)[0]) == ("NOT ENTERED" in cline(r)[0])][:3])
check("9z3 nothing AdvancedMD said in a refusal is in a line the census printed, and no register row of any start carries a census key: the register keeps the ONE line and the counts",
      lambda: not any(NAME in l or "not accepted" in l for r in ALL9 for l in r["out"].splitlines() if l.startswith(("CENSUS", "GV AT ENTRY"))) and not any(NAME in json.dumps((r["reg"] or {}).get("census")) for r in ALL9)
      and all(NOCENSUS(x) and NOCENSUS(x.get("info") or {}) for r in ALL9 if r["reg"] for k in ("created", "failed", "skipped") for x in r["reg"].get(k, [])) and all("mcode713" not in json.dumps(r["reg"]) for r in ALL9 if r["reg"]))
check("9z3b in no start did a request of the census's own reads of a chart begin later than a minute after the refusal it follows, and none of them waited longer than 20 seconds for its answer",
      lambda: all(r["latest"] is None or r["latest"] <= 60.0 + 180.0 for r in ALL9) and all(t == 20 for r in ALL9 for a, t in r["timeouts"] if a == "gettxhistory") and any(r["latest"] is not None for r in ALL9))
# the longest line the import can make: every count large, every note there, a second start, visits not entered then and now, GV stopped
class _Long:
    def line(self, c=None, did="", held=False):
        return CA.line({"ok": True, "source": "the saved copy", "read_on": "2026-12-05", "as_of": "2026-11-01", "total": 20000, "hospice": 20000, "nostart": 20000, "note": "the census view answered more than %d bytes - that is not a census" % CA.MAX_BYTES}, did=did, held=held)
PREV9 = {"gv_visits": 9999, "gv_refused": 9999, "gv_not_kept": 9999, "gv_unsettled": 9999, "gv_error": 9999}
def long_line(why, how="stopped", m=None):
    census_off(); ci.CENSUS["m"] = m or _Long(); ci.CENSUS["n"].update(gv=9999, shown=1, refused=9999, not_cause=9999, unsettled=9999, not_kept=9999, error=9999, unread=1, without={"care": 9999, "report": 9999, "stop": 9999}); ci.CENSUS["off"] = why; ci.CENSUS["how"] = how
    return ci.census_line(False, dict(PREV9))
ALLWHYS = sorted(set(re.findall(r'_census_stop\("([^"]*)"', _read(REL_IMPORT)))); WHYS = [w for w in ALLWHYS if not w.startswith("paused until ")]      # every reason the import can give for GV at entry stopping in a run - read from its own text
LONG = {w: long_line(w.replace("%d", "2"))[0] for w in WHYS}; SHAPE = r"CENSUS: [A-Za-z0-9 _,.;:()\[\]'+=/-]{1,890}"
TAIL = (NOT_ENTERED.replace(" - 1 ", " - 9999 ") + MAYBE.replace(" - 1 ", " - 9999 ") + EARLIER % 19998 + STOPPED + FORW)
check("9z4 THE LINE IS NEVER CUT AT ITS END: the longest line the import can make - for every reason GV at entry can stop - is no longer than the digest prints (890 characters), is of the shape the digest prints, and keeps what is for William whole at its end; what is too long loses words in its MIDDLE",
      lambda: len(WHYS) == 7 and len(ALLWHYS) == 9 and ci.CENSUS_LINE_MAX == 890 and all(len(l) <= 890 and re.fullmatch(SHAPE, l) and l.endswith(TAIL % w.replace("%d", "2")) and " ... - 9999 VISIT(S)" in l and "nothing is held" not in l for w, l in LONG.items())
      and WHYS == sorted(x.replace("2 visits", "%d visits") for x in (WHY_TOOK, WHY_CHART, WHY_ERROR, WHY_KEPT, WHY_TWICE, WHY_SEND, WHY_NO_CHARGE)), lambda: (WHYS, sorted((len(l), l[:140], l[-200:]) for l in LONG.values())[-1:]))
check("9z5 ... the paused lines fit too, a short line is not touched, and what the import keeps of the line (900 characters at most) never bites",
      lambda: all((lambda l: len(l) <= 890 and re.fullmatch(SHAPE, l) and l.endswith(TAIL.replace(STOPPED, "")))(long_line(p % ("12/10/2026", "11/10/2026"), "paused")[0]) for p in (PAUSED, PAUSED2))
      and all(len(cline(r)[0]) < 890 and " ..." not in cline(r)[0] and re.fullmatch(SHAPE, cline(r)[0]) for r in ALL9) and "str(_cl)[:900]" in _read(REL_IMPORT) and 'dict({"line": str(line)[:900]}' in _read(REL_IMPORT))
_bad = types.SimpleNamespace(line=lambda **k: 1 / 0); _f1 = long_line("x", m=_bad); census_off(); ci.CENSUS["m"] = _bad; _f0 = ci.census_line(False, None)
_f2 = ci.census_line(False, {"line": "x", "gv_shown": 1, "gv_refused": 2, "gv_unsettled": 3, "gv_visits": True, "gv_not_kept": "4", "other": 5, "gv_without": -1, "gv_error": 2})
check("9z6 a line that cannot be built at all (the helper's line raises): the import still has a line - it never says that nothing is held when this batch left a visit un-entered or unknown - and EVERY count is kept, this start's added to what an earlier start left (the proof and the pause are read from them)",
      lambda: _f1 == ("CENSUS: the line could not be built - 39996 VISIT(S) OF A HOSPICE CHART NOT ENTERED - for William", {"gv_visits": 19998, "gv_shown": 1, "gv_without": 29997, "gv_refused": 19998, "gv_not_cause": 9999, "gv_unsettled": 19998, "gv_not_kept": 19998, "gv_error": 19998})
      and _f0 == ("CENSUS: the line could not be built", {}) and _f2 == ("CENSUS: the line could not be built - 5 VISIT(S) OF A HOSPICE CHART NOT ENTERED - for William", {"gv_shown": 1, "gv_refused": 2, "gv_unsettled": 3, "gv_not_kept": 4, "gv_error": 2})
      and all(re.fullmatch(SHAPE, x[0]) for x in (_f1, _f0, _f2)), lambda: (_f1, _f0, _f2))
census_on(); _dl = ci.census_line(False, {"gv_refused": 2, "gv_not_kept": 1, "gv_visits": 3, "gv_error": 1, "gv_unsettled": 2}); _kreg = {}; _kl = ci.census_keep(_kreg, {"gv_shown": 1}); census_off()
check("9z7 what an earlier start of the same batch counted stays said by a later start's line, each count under its own words - and census_keep puts the line and the batch's counts AS THEY STAND into the register it is handed",
      lambda: _dl == (HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + "; earlier start(s) of this batch: 3 visit(s) entered with GV, 2 visit(s) refused with GV and entered without, 1 visit(s) taken without the modifier" + EARLIER % 3 + FORW,
                      dict(ZERO, gv_visits=3, gv_refused=2, gv_not_kept=1, gv_error=1, gv_unsettled=2))
      and _kl == HEAD + " - GV at entry in this run: 0 visit(s)" + NOTYET + NOH and _kreg == {"census": dict(ZERO, gv_shown=1, line=_kl)}, lambda: (_dl, _kl, _kreg))
census_off(); ci.CENSUS["line"] = "CENSUS: switched off for this run (CENSUS_ADVICE=off)" + NONE_
_nl = ci.census_line(False, {"gv_visits": 1, "gv_refused": 1, "gv_not_kept": 1})[0]; _nl2 = ci.census_line(False, {"gv_visits": 1, "gv_unsettled": 1})[0]
check("9z8 a later start with NO census at all says, word for word, what an earlier start of the same batch counted - and it says that nothing is held only when that start left no visit un-entered",
      lambda: _nl == "CENSUS: switched off for this run (CENSUS_ADVICE=off) - every charge goes exactly as without the census - earlier start(s) of this batch: 1 visit(s) entered with GV, 1 visit(s) refused with GV and entered without, 1 visit(s) taken without the modifier; nothing is held for the census"
      and _nl2 == "CENSUS: switched off for this run (CENSUS_ADVICE=off) - every charge goes exactly as without the census - earlier start(s) of this batch: 1 visit(s) entered with GV" + EARLIER % 1 + FORW, lambda: (_nl, _nl2))
census_off()


# ---- 10. the feed digest prints the import's line from its register -------------------------------------------------------------------------
RSRC = _read(REL_REPORT); _i = RSRC.index('try:\n    _cx0 = reg.get("census")'); BLOCK = RSRC[_i:RSRC.index("\n# place of service in the nursing buildings", _i)]
def digest(reg):
    body, top = [], []
    exec(compile(BLOCK, "census block of claimocity_report.py", "exec"), {"reg": reg, "re": re, "L": body.append, "_T": lambda s_: top.append(s_)})
    return body, top
TOP = lambda r: digest(r["reg"])[1]; PC = "The practice census"
REGS9 = [r for r in ALL9 if r["reg"]] + [C3, C5, C6]      # every register the starts above left with a census entry - those of three starts that were cut off too
check("10a the digest prints the register's census line as one body line, word for word - for every register the runs above left, also a cut-off start's; a start cut off before the census had anything to say left no census entry, and nothing is printed for it",
      lambda: len(REGS9) == 50 and all(digest(r["reg"])[0] == ["- " + r["reg"]["census"]["line"]] for r in REGS9) and all(r["reg"]["census"]["line"] == cline(r)[0] for r in ALL9 if r["reg"]) and digest(R1["reg"]) == (["- " + L1[0]], [])
      and "census" not in C1["reg"] and digest(C1["reg"]) == ([], []), lambda: (len(REGS9), [digest(r["reg"]) for r in REGS9 if digest(r["reg"])[0] != ["- " + r["reg"]["census"]["line"]]][:2], C1["reg"].get("census")))
check("10b GV AT ENTRY STOPPED IN THIS RUN also stands at the TOP OF THE REPORT, for William - for each way it can stop without a visit left un-entered",
      lambda: TOP(R2) == TOP(R2s) == TOP(R4d) == TOP(U1) == TOP(Q9["refused"]) == [PC + STOPPED % WHY_TOOK + FORW] and TOP(R3) == TOP(R3s) == [PC + STOPPED % WHY_TWICE + FORW] and TOP(RK) == [PC + STOPPED % WHY_KEPT + FORW], lambda: (TOP(R2), TOP(U1), TOP(R3), TOP(RK)))
check("10c a visit NOT ENTERED stands at the top with everything behind it - the visit refused with GV, the visit whose send ended in an error or whose answer names no charge (MAY BE NOT ENTERED), a later start's line that names the visit an earlier start left, and the register of a start that was cut off",
      lambda: all(TOP(r) == [PC + NOT_ENTERED + STOPPED % WHY_CHART + FORW] for r in (R4, R4v, R4b, R4c, R4e, T1, C5, Q9["part"], Q9["unread"])) and TOP(R5) == [PC + NOT_ENTERED + STOPPED % WHY_ERROR + FORW]
      and TOP(R5b) == TOP(C6) == [PC + MAYBE + STOPPED % WHY_SEND + FORW] and TOP(R5c) == [PC + MAYBE + STOPPED % WHY_NO_CHARGE + FORW] and TOP(T2) == TOP(T3) == TOP(T4) == TOP(C4) == [PC + EARLIER % 1 + FORW] and TOP(C3) == [PC + NOT_ENTERED + FORW]
      and digest({"census": {"line": LONG[WHY_ERROR]}})[1] == [PC + TAIL % WHY_ERROR] and digest({"census": {"line": _f1[0]}})[1] == [PC + " - 39996 VISIT(S) OF A HOSPICE CHART NOT ENTERED - for William"],
      lambda: (TOP(R4), TOP(R5), TOP(R5b), TOP(R5c), TOP(T2), TOP(C3), TOP(C4)))
COUNTS1 = PC + " - the register of this batch counts %d visit(s) of a hospice chart sent with GV and NOT ENTERED, or not known to be entered; its line does not say so - read census and the failed rows in the import register - for William"
_c1 = lambda r, **c_: digest({"census": dict(r["reg"]["census"], **c_)})
check("10c2 THE COUNTS SPEAK WHEN THE LINE DOES NOT: a register whose line says that nothing is held while its counts hold a visit sent with GV and not entered, or not known to be entered (a line written by hand, a register put together from two) - "
      "the line is printed as it stands and the counts put that visit at the top, for William; a line that says NOT ENTERED itself gets no second top line",
      lambda: _c1(R1, gv_unsettled=1) == (["- " + L1[0]], [COUNTS1 % 1]) and _c1(R1, gv_error=2) == (["- " + L1[0]], [COUNTS1 % 2]) and _c1(R1, gv_unsettled="1", gv_error=2) == (["- " + L1[0]], [COUNTS1 % 3])
      and _c1(R2, gv_error=1) == (["- " + L2[0]], [PC + STOPPED % WHY_TOOK + FORW, COUNTS1 % 1]) and _c1(R4, gv_unsettled=5, gv_error=5) == (["- " + L4[0]], [PC + NOT_ENTERED + STOPPED % WHY_CHART + FORW])
      and [_c1(R1, gv_unsettled=x)[1] for x in (True, -3, "x", None, 0, [1])] == [[]] * 6 and _c1(R1, gv_refused=4, gv_not_kept=4, gv_not_cause=4)[1] == [], lambda: (_c1(R1, gv_unsettled=1), _c1(R2, gv_error=1), _c1(R4, gv_unsettled=5)))
check("10d a run with nothing for William puts nothing at the top: the census off, GV entered, GV proven, the read-back unread, GV paused, a second start, the saved copy, a reporting-line visit, a dry run's line",
      lambda: [TOP(r) for r in (R0, R1, RU, RU2, RU3, R9, R10, R11, R12, R13, R13b, S1, S2, U2, C2, R6, R7, Q9["ground"], Q9["unproven"], Q9["proven"])] == [[]] * 20 and digest({"census": {"line": cline(R8)[0]}}) == (["- " + cline(R8)[0]], []))
SHAPELESS = "- CENSUS: the import's census line is not of a shape this digest prints - read census in the import register."
_ALLOWED = "CENSUS: Az09 _,.;:()[]'+=/-"
check("10e a register from before 12/5/2026 (no census key): nothing is printed. A census entry with no line this digest prints - no table, no text, a line break, a tag, a quote, an address sign, a per cent sign, a star, too long: ONE fixed line says so, "
      "the line itself is never printed, and nothing raises; every character the import's line can hold is printed",
      lambda: digest({}) == ([], []) and [digest(x) for x in ({"census": None}, {"census": "x"}, {"census": {}}, {"census": {"line": 5}}, {"census": {"line": None}}, {"census": []})] == [([SHAPELESS], [])] * 6
      and [digest({"census": {"line": x}}) for x in ("census: x", "CENSUS:x", "X CENSUS: y", "CENSUS: a\nb", "CENSUS: <b>", 'CENSUS: "x"', "CENSUS: a@b", "CENSUS: a|b", "CENSUS: 100%", "CENSUS: a*b", "CENSUS: a&b", "CENSUS: a#b", "CENSUS: a`b", "CENSUS: a$b",
                                                 "CENSUS: a\\b", "CENSUS: {a}", "CENSUS: a!", "CENSUS: a?", "CENSUS: a~b", "CENSUS: a^b", "CENSUS: a\tb", "CENSUS: café", "CENSUS: " + "x" * 891, "CENSUS: ")] == [([SHAPELESS], [])] * 24
      and digest({"census": {"line": _ALLOWED}}) == (["- " + _ALLOWED], []) and digest({"census": {"line": "CENSUS: " + "x" * 890}}) == (["- CENSUS: " + "x" * 890], []))
COUNTS2 = PC + (" - the register of this batch counts %d visit(s) of a hospice chart sent with GV and NOT ENTERED, or not known to be entered, %d entered without GV after AdvancedMD refused them with it and %d taken without the modifier; "
                "its line could not be printed - read census in the import register - for William")
check("10f ... and the batch's COUNTS still put what is for William at the top when the line cannot be printed: a visit not entered or not known to be entered, a refusal, a modifier that was not kept",
      lambda: digest({"census": {"line": "bad\nline", "gv_unsettled": 2, "gv_error": 1, "gv_refused": 1, "gv_not_kept": "x"}}) == ([SHAPELESS], [COUNTS2 % (3, 1, 0)]) and digest({"census": {"gv_not_kept": 3}}) == ([SHAPELESS], [COUNTS2 % (0, 0, 3)])
      and digest({"census": {"gv_error": 1}}) == ([SHAPELESS], [COUNTS2 % (1, 0, 0)]) and digest({"census": {"line": 7, "gv_refused": "2"}}) == ([SHAPELESS], [COUNTS2 % (0, 2, 0)])
      and digest({"census": {"line": "x", "gv_visits": 9, "gv_shown": 1, "gv_without": 4, "gv_not_cause": 2}}) == ([SHAPELESS], []) and digest({"census": {"gv_unsettled": True, "gv_error": -1, "gv_refused": None}}) == ([SHAPELESS], []),
      lambda: (digest({"census": {"line": "bad\nline", "gv_unsettled": 2, "gv_error": 1, "gv_refused": 1, "gv_not_kept": "x"}}), digest({"census": {"gv_not_kept": 3}})))
check("10g with a register that is not a table the digest gets ONE fixed line and goes on - a line that claims nothing about what was held", lambda: digest(None) == (["- CENSUS: the practice census's line could not be built - read census in the import register."], []))

# ---- 11. the texts the scheduled runs read: the census is read, never waited for ------------------------------------------------------------
WORDS = ('"all billing runs should check in with this current practice census database when billing for example to know if they are on hospice they will need a gv modifier added, '
         'i dont want anything in this to hold up billing codes though"')
CMD = "`cd /home/claude/effinger-billing-backend && python3 scripts/helpers/census_advice.py refresh`"
GREP = "`grep -h '^CENSUS: ' logs/claimocity_<stamp>_*.log`"
T = {k: _read("nightly/live/%s.txt" % k) for k in ("columns", "billing_button", "cascade", "feed_daily")}; STEP = _read("nightly/claimocity_feed_step.md"); RULES = _read("practices/ehpa/rules.md"); LIVE_README = _read("nightly/live/README.md")
LIVE = list(T.values()) + [STEP, LIVE_README]
def para(text, start="PRACTICE CENSUS - READ, NEVER WAITED FOR"): return next((l for l in text.split("\n") if l.startswith(start)), "")
PARA = para(T["columns"]); FLAGS = T["feed_daily"].rstrip("\n").split("\n")[-1]
_CR = [l for l in RULES.split("\n") if "THE PRACTICE CENSUS IS READ, NEVER WAITED FOR: " in l]; CENSUS_RULE = _CR[0] if len(_CR) == 1 else ""      # the census rule by its own words, wherever it stands: the next rule William states is written below it
YES_CCM = ("a care-management line denied for hospice (CO-B9) is written off, with or without GV (rules.md 10/4/2026), and denied for any other reason, with or without GV, "
           "it is worked like every other denial (William's answer of 12/5/2026)")      # William's answer of 12/5/2026 in the same words in every text a run reads
TWICE_FREE = "once two reads of the whole chart have shown it free of that visit"
WAYS = ("(a) AdvancedMD refused %s with GV and the chart showed part of it or could not be read free of it twice within a minute (or the second send ended in an error); "
        "(b) the send that carried GV itself ended in an error, or AdvancedMD's answer to it names no charge")
check("11a the six-hourly run and the Billing Button carry the SAME paragraph, a line of its own between the FEED paragraph and 'WORK EVERY RUN' - William's words, the ONE read-only command, its line into the report, and the saved copy that answers when the practice database cannot be reached",
      lambda: PARA != "" and PARA == para(T["billing_button"]) and all(T[k].count("PRACTICE CENSUS - READ, NEVER WAITED FOR") == 1 and ("\n\n" + para(T[k]) + "\n\nWORK EVERY RUN, in order - ") in T[k] for k in ("columns", "billing_button"))
      and WORDS in PARA and CMD in PARA and "Its ONE line (it starts 'CENSUS:') goes into the report and the digest word for word - counts and days only, never a chart id or a name." in PARA
      and "the copy of the last good read (patient_db/census_snapshot.json in the workspace) answers for up to 14 days and the line names the copy's day" in PARA and CA.SNAP == os.path.join("patient_db", "census_snapshot.json"))
check("11a2 ... and it says what the import really does with the census: GV on the visit lines of a hospice chart's visit - a care-management visit too (and what becomes of such a claim when it is denied: written off only for hospice), NOT on a visit with a reporting line until GV at entry is proven, on none after GV at entry stopped or while it is paused - and the five texts a run reads say the care-management sentence in the same words",
      lambda: all(YES_CCM in x for x in (T["columns"], T["billing_button"], T["cascade"], T["feed_daily"], STEP)) and all(s in PARA for s in ("ENTERS a visit of a chart the census shows on hospice on the date of service with modifier GV on its visit lines", "- a care-management visit too: " + YES_CCM + " - but NOT a visit with a reporting line (1123F / M0004) until GV at entry is proven (the first visit entered with GV is read back)",
              "and none after GV at entry stopped or while it is paused: those visits go in exactly as before 12/5/2026, and the import's line counts them")))
check("11b ... that nothing is held: no charge held, skipped, delayed, voided, kept in Charge Review or put on a card; no waiting for a GV/GW decision; a refused GV = the same visit again without it once the chart is shown free of it; what follows a denial, for a visit line and for a care-management line; a helper that fails is one report line",
      lambda: all(s in PARA for s in ("WHAT IT NEVER DOES: no charge is held, skipped, delayed, voided, kept in Charge Review or put on a card because of the census, and nobody waits for a GV/GW decision",
              "every charge goes exactly as it would without the census (when the census could not be read, the line says so)", "AdvancedMD refuses a visit with GV = the import sends the same visit again without GV in the same run, " + TWICE_FREE,
              "a hospice denial of a visit line is answered by GV + rebill as before (the work queue), and a care-management line denied for hospice is written off as before", "The helper missing or failing = one report line ('CENSUS: not read this run - nothing is held for the census') and go on.")))
check("11b2 ... and, in plain words, THE TWO WAYS in which a visit does not go in, or nobody knows whether it did, because GV was on it: the import's line then says NOT ENTERED instead of 'nothing is held', no step sends the visit again, GV at entry rests for 30 days - and both that and a stop of GV at entry go to the top of the report",
      lambda: all(s in PARA for s in ("THE TWO WAYS A VISIT DOES NOT GO IN, OR NOBODY KNOWS WHETHER IT DID, BECAUSE GV WAS ON IT - the import's line then says 'NOT ENTERED' (or 'MAY BE NOT ENTERED') instead of 'nothing is held': " + WAYS % "the visit" + ".",
              "No step of the import sends such a visit a second time; it stands among the visits whose entry did NOT FINISH at the top of the feed digest (a visit whose answer named no charge: a row without a charge in the import register), for William to look at in AdvancedMD",
              "no further visit gets GV in that run, and GV at entry then rests for 30 days.", "'NOT ENTERED' and 'GV AT ENTRY STOPPED IN THIS RUN' in the import's line go to the TOP OF THE REPORT."))
      and not any(re.search(r"(?i)the one case", t) for t in LIVE + [RULES, _read(REL_IMPORT), RSRC, SRC]))
check("11c the nightly cascade carries its own paragraph before STEP 1 - the same words of William, the same command, 'It NEVER holds' - and says what is true of a care-management claim: GV at entry too, written off only when denied for hospice (CO-B9), any other denial worked like every other",
      lambda: T["cascade"].count("PRACTICE CENSUS - READ, NEVER WAITED FOR") == 1 and ("\n\n" + para(T["cascade"]) + "\n\nSTEP 1 - Pre-claim check:") in T["cascade"] and WORDS in para(T["cascade"]) and CMD in para(T["cascade"])
      and "It NEVER holds: no claim is held, skipped, delayed, voided or put on a card because of the census, and nobody waits for a GV/GW decision" in para(T["cascade"]) and "= one report line and go on." in para(T["cascade"])
      and ("The feed import puts modifier GV on the visit lines of a visit it enters for a chart the census shows on hospice - a care-management visit too: " + YES_CCM + "; this routine enters no charge, so here the census changes nothing by itself.") in para(T["cascade"]) and "goes into the report word for word - counts and days only, never a chart id or a name" in para(T["cascade"])
      and "a hospice denial of a visit line is GV + rebill (rules.md 9/20/2026) and a care-management line denied for hospice (CO-B9) is written off (10/4/2026), any other denial of it is worked like every other denial, with or without GV (12/5/2026); the two ways a visit the feed import sent with GV does not go in are in rules.md 12/5/2026 and at the top of the feed digest" in para(T["cascade"]))
check("11c2 no text says any more that a care-management claim gets GV after a hospice denial, that the same claim without GV is corrected and sent again, or that a hospice denial as such is answered by GV + rebill - each of the three was wrong for a care-management claim - nor (since William's answer of 12/5/2026) that a care-management visit gets no GV at entry or that a care-management line is written off for being denied with GV",
      lambda: not any(re.search(r"gets GV only the way it did before 12/5/2026|is corrected and sent again, so GV at entry|a hospice denial is (then )?answered by GV \+ rebill|a hospice denial is GV \+ rebill|so GV is not put on one at entry"
                                r"|gets no GV at entry|never gets GV at entry|NOT a visit with a care-management code|never on a visit with a care-management code|never on a care-management charge|or denied with GV is written off|until he says so these visits get no GV", t) for t in LIVE + [RULES, _read(REL_IMPORT), RSRC, SRC]))
check("11d the feed's daily text says it in STANDING FLAGS (its last line): what goes in with GV (a care-management visit too) and what does not, that nothing is held, how the run finds the import's ONE line and under which stamp - and the two ways, which go to the top",
      lambda: FLAGS.startswith("STANDING FLAGS: ") and ("THE PRACTICE CENSUS IS READ, NEVER WAITED FOR (William 12/5/2026: " + WORDS + ")") in FLAGS and "Nothing is held, skipped, delayed or voided because of the census" in FLAGS
      and all(s in FLAGS for s in ("ENTERS a visit of a chart the census shows on hospice on the date of service with modifier GV on its visit lines - a care-management visit too (" + YES_CCM + "), NOT a visit with a reporting line (1123F / M0004) until GV at entry is proven", "AdvancedMD refuses a visit with GV = the import sends the same visit again without GV in the same run, " + TWICE_FREE + ".",
              "The import's ONE line that starts 'CENSUS: ' (" + GREP + "; the feed digest carries it too)",
              "'GV AT ENTRY STOPPED IN THIS RUN' in it goes to the top, and so does 'NOT ENTERED' - the TWO ways a visit does not go in, or nobody knows whether it did, because GV was on it: " + WAYS % "it" + " (the line then says 'MAY BE NOT ENTERED').",
              "No step of the import sends such a visit a second time; the line then does not say that nothing is held",
              "the visit is among the visits whose entry did NOT FINISH (a visit whose answer named no charge: a row without a charge in the import register) - for William to look at in AdvancedMD (no routine sends it again) - and GV at entry then rests for 30 days."))
      and FLAGS.endswith("The grep is run in /home/claude/unbilled with <stamp> exactly as the ingest prints it on its first line ('stamp 20261110T0121Z | ...': digits, T and Z only, not the dashed run stamp of A1) - with the dashed form grep answers 'No such file', and that is NOT 'no line'.")
      and "the import's 'CENSUS:' line word for word (the practice census, 12/5/2026 - STANDING FLAGS)" in T["feed_daily"])
INGEST = _read("scripts/helpers/claimocity_ingest.py")
check("11d2 ... and what it says about the stamp is what the ingest does: it strips the stamp to digits, T and Z, names the import's log with that form and prints it first on its first line",
      lambda: 'stamp = re.sub(r"[^0-9TZ]", "", stamp)' in INGEST and 'log = "logs/claimocity_%s_%s.log" % (stamp, name)' in INGEST and 'print("stamp %s | %d new file(s) of %d in %s | mode %s" % (stamp, ' in INGEST)
check("11e the feed runbook says the same in its charge-entry sentence and in its report step - the census sentence stands before the DEATH CHECK sentence, and the sentences behind it are whole",
      lambda: ("modifier GV on the visit lines of a visit whose chart the practice census shows on hospice on the date of service (William 12/5/2026: " + WORDS) in STEP
      and ("a visit AdvancedMD refuses with GV is sent again without it " + TWICE_FREE + "; a visit with a care-management code gets GV at entry too (" + YES_CCM + "), "
           "a visit with a reporting line only once GV at entry is proven; no register row names the census - the run's line and counts stand under census in the import register; the two ways a visit that carried GV is not entered, or nobody knows whether it is, are in (f))") in STEP
      and ("H holds (facesheets), D already in AMD'. A line that starts 'CENSUS: ' in the import's log (12/5/2026, the practice census - " + GREP + "; the feed digest carries it too) goes into the report word for word") in STEP
      and "- counts and days only (<stamp> in that grep as for the 'POS ' grep below: exactly as the ingest prints it, not the dashed run stamp - 'No such file' is NOT 'no line'). The census asks for no hold; " in STEP
      and ("'GV AT ENTRY STOPPED IN THIS RUN' in the line goes to the top, and so does 'NOT ENTERED' - the two ways a visit did not go in, or nobody knows whether it did, because GV was on it: " + WAYS % "it" + " ('MAY BE NOT ENTERED'). ") in STEP
      and ("No step of the import sent it a second time and the line does not say that nothing is held; that visit is one of the visits whose entry did NOT FINISH (below; a visit whose answer named no charge is a row without a charge in the import register), "
           "and GV at entry then rests for 30 days. A line 'DEATH CHECK: ") in STEP
      and STEP.count("has the line below). A line 'DEATH DAY UNKNOWN: ...'") == 1 and STEP.count("A line that starts 'CENSUS: '") == 1 and STEP.count("as for the 'POS ' grep below") == 1 and STEP.index("as for the 'POS ' grep below") < STEP.index("`grep -h 'POS ' logs/claimocity_<stamp>_*.log` - <stamp> exactly as the ingest prints it on its first line"))
FLAG = ("STANDING FLAGS: a patient on hospice is never held for a GV/GW decision; modifier GV goes on only where the PRACTICE CENSUS paragraph says - the feed import at entry (a care-management visit too, 12/5/2026), "
        "the work queue after a hospice denial of a visit line (never after a care-management line's: denied for hospice it is written off) - and a charge already in AdvancedMD goes out as it is "
        "(rules.md 9/20/2026, 10/15/2026 and 12/5/2026; the one-patient hospice hold that stood here is superseded); never send hospitalizationto;")
check("11f the one-patient hospice hold that stood in the standing flags of two prompts is gone - no live text tells a run to hold a hospice patient for a GV/GW direction any more - and the flag in its place does not say more than the code does: GV only where the census paragraph says - at entry (a care-management visit too) and after a hospice denial of a visit line, never after a care-management line's",
      lambda: not any(re.search(r"do not bill without William's GV/GW direction|is on hospice - do not bill|a patient on hospice is billed with modifier GV and", t) for t in LIVE) and all(FLAG in T[k] for k in ("columns", "billing_button")))
check("11g no live text names a verdict of the gate that was not merged (a HOLD for the census, 'never release or create'), and none names a register key the import does not write (census_gv, gv_charts) or greps the log for less than the line's own start",
      lambda: not any(re.search(r"HOLD_CCM|HOLD_HOSPICE|HOLD_REMOVED|NO_CCM_HOSPICE|census_gate|census_gv|gv_charts|grep -h '\^CENSUS'", t) for t in LIVE + [RULES, _read(REL_IMPORT), RSRC, SRC]))
check("11h the standing rule stands ONCE in rules.md (found by its own words - the next rule is written below it): William's words, GV at entry and the days it covers, what the view must give, the care-management visit that gets it like any visit, the two kinds of hospice visit that go in without it, never a hold, what follows a denial",
      lambda: CENSUS_RULE.startswith("- (12/5/2026, William in chat, STANDING for every billing task, the charge feed and all billing operations) THE PRACTICE CENSUS IS READ, NEVER WAITED FOR: " + WORDS + ".")
      and all(s in CENSUS_RULE for s in ("goes in with modifier GV (mcode713) on its visit lines", "never for a day after the day the census was read and - when the census was last brought up to date more than 14 days before it is read - never for a day after the day it was last brought up to date",
              "WHAT THE VIEW MUST GIVE, one row per chart, under exactly these five names: chart_id = AdvancedMD's patient id written as AdvancedMD writes it (pat12345) - never the front desk's chart number", "a view with no row written that way is not read",
              "as_of = the day the census was last brought up to date - a view that names no such day is not read", "A view that shows more than half of its charts on hospice (from 20 charts on) is not believed.",
              "the copy of the last good read (the workspace's patient_db/census_snapshot.json, never in git) answers for up to 14 days, for dates of service up to its own day",
              "A CARE-MANAGEMENT VISIT GETS GV AT ENTRY LIKE ANY VISIT (William's answer the same day - the care-management line below).",
              "TWO KINDS OF HOSPICE VISIT GO IN WITHOUT GV, exactly as before 12/5/2026, and the run's line counts them: (1) a visit with a reporting line (1123F / M0004) until GV at entry is PROVEN",
              "(2) every visit after GV at entry stopped in a run, and every visit while it is paused (below)",
              "The census NEVER holds, skips, delays or voids a charge and never asks William for a GV/GW decision", "(when the census could not be read, the run's line that starts 'CENSUS: ' says so)",
              "a visit AdvancedMD refuses with GV is sent again without it in the same run, " + TWICE_FREE,
              "a hospice denial of a visit line is then answered by GV + rebill (9/20/2026), and a care-management line denied for hospice (CO-B9) is written off, with or without GV (10/4/2026); denied for any other reason, with or without GV, it is worked like every other denial (12/5/2026, the care-management line below)",
              "scripts/helpers/census_advice.py", "tools/selftest/test_census_advice.py"))
      and "17 of the 29 CCM-GV visits on the unpaid list were paid in Oct 2026" in RULES)
check("11h2 ... the two ways a visit that carried GV is not entered, said plainly, with the 30 days GV at entry then rests - and what a reader of the public register can still work out from the line beside the rows",
      lambda: all(s in CENSUS_RULE for s in ("THE TWO WAYS A VISIT THAT CARRIED GV IS NOT ENTERED, OR NOBODY KNOWS WHETHER IT IS: (a) AdvancedMD refuses it with GV AND the chart then shows part of it, or cannot be read free of it twice "
              "(up to five reads of the whole chart, the first two seconds after the refusal, none started later than a minute after it), or the second send ends in an error; (b) the send that carried GV itself ends in an error (a time-out), or AdvancedMD's answer to it names no charge.",
              "so NO step of the import sends it again", "the run's line says NOT ENTERED (for (b): MAY BE NOT ENTERED) instead of 'nothing is held', no further visit gets GV in that run, and GV at entry then rests for 30 days, proven or not - so one such visit in 30 days is the most the census can cost",
              "While GV at entry is not proven it rests for 30 days as well after a batch whose GV visit AdvancedMD took only without it (refused with GV and entered without, or the modifier not kept).",
              "No register row says that a chart is on hospice: the import register keeps the run's one line and its counts only. The line beside the rows can still let a reader of the public register work out a chart id: when a count in the line equals the number of the batch's rows of the kind it names "
              "(the batch's only visit, its only row with a reporting line, its only failed row), that row's chart is on hospice - a chart id only, never a name, a birth date, a member number or a hospice date.")))
_CM = [l for l in RULES.split("\n") if "CARE MANAGEMENT OF A HOSPICE PATIENT GETS GV AT ENTRY; ONLY A HOSPICE DENIAL WRITES IT OFF: " in l]
check("11h3 William's answer of 12/5/2026 stands ONCE in rules.md, below the census rule, with the words he chose ('GV + hospice-only write-off'): GV at entry on a care-management visit of a hospice chart, the 10/15/2026 write-off narrowed to the hospice denial (CO-B9), every other denial worked, the twelve codes, why the two went in together - and the 10/15/2026 rule itself says that it was narrowed",
      lambda: len(_CM) == 1 and RULES.split("\n").index(_CM[0]) > RULES.split("\n").index(CENSUS_RULE)
      and _CM[0].startswith("- (12/5/2026, William in chat, choosing the recommendation \"GV + hospice-only write-off\" when asked which way a hospice patient's care-management claim should go) ")
      and all(s in _CM[0] for s in ("goes in with modifier GV like any other visit (the census rule above)", "a care-management line is written off WONCS - no appeal, no rebill - only when it is denied for hospice (CO-B9), with or without GV (10/4/2026)",
              "a care-management line denied for any other reason, with or without GV, is worked like every other denial", "WO-CCM-HOSPICE-1015, which also refuses an ageing row whose denial is not CO-B9 - and so do its 11/2 rule past 12 months and its actor, which writes a care-management line off only when the planned row's denial codes hold B9",
              "of the 29 care-management visits billed with GV that the 10/15/2026 rule looked at, Medicare paid 17", "PCM 99424-99427", "tools/selftest/test_census_advice.py", "tools/selftest/test_work_queue.py"))
      and all(c_ in _CM[0] for c_ in CCM12 if not c_.startswith("9942")) and len(CCM12) == 12
      and RULES.count("NARROWED 12/5/2026 (William's answer, the care-management line of that day below): only the hospice denial (CO-B9) writes a CCM line off; a CCM line denied for any other reason, with or without GV, is worked like every other denial.") == 1,
      lambda: (len(_CM), [s for s in ("goes in with modifier GV like any other visit", "WO-CCM-HOSPICE-1015", "PCM 99424-99427") if s not in (_CM[0] if _CM else "")]))
check("11i every text names the command the same way, the helper it names is in scripts/helpers, and the texts name no option the helper does not have",
      lambda: all(CMD in T[k] for k in ("columns", "billing_button", "cascade")) and os.path.isfile(HELPER) and not re.search(r"census_advice\.py[^`\n]{0,40}--", "".join(T.values()) + STEP))
MIR = _read("tools/mirror/mirror.py")
check("11j the mirror never lets an older workspace copy go back over the census versions: each of the three helpers has a sentence only its census version carries",
      lambda: all(('"%s": %s' % (n, json.dumps(m) if "'" in m else "'%s'" % m)) in MIR or ('"%s": "%s"' % (n, m)) in MIR for n, m in (("claimocity_report.py", "GV AT ENTRY STOPPED IN THIS RUN"),))
      and '"claimocity_import.py": \'CENSUS_HELPER = "census_advice.py"\'' in MIR and '"census_advice.py": \'CENSUS_ADVICE_VERSION = "%s"\'' % CA.CENSUS_ADVICE_VERSION in MIR
      and 'CENSUS_HELPER = "census_advice.py"' in _read(REL_IMPORT) and "GV AT ENTRY STOPPED IN THIS RUN" in RSRC and ('CENSUS_ADVICE_VERSION = "%s"' % CA.CENSUS_ADVICE_VERSION) in SRC)
def _lit(rel, name):
    """the literal a file's source gives a name at its top level - read from the text, nothing is loaded or run"""
    for node in ast.parse(_read(rel)).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets): return ast.literal_eval(node.value)
    return None
_PA = _lit("tools/mirror/mirror.py", "PROTECTED_ALSO") or {}
_PA_WANT = {"working_denials.py": ('if c in CCM_CODES and code == "B9":', ("scripts/helpers/working_denials.py", "boards/working_denials.py")),
            "aging_refresh.py": ('elif is_ccm and not real_pays and "B9" in denial_codes:', ("scripts/helpers/aging_refresh.py", "tools/button/aging_refresh.py")),
            "work_queue.py": ('ccm_hospice = rule_txt.startswith("CCM denied on a hospice patient")', ("scripts/helpers/work_queue.py",)),
            "work_queue_act.py": ('CCM_HOSPICE_RULE = "CCM denied on a hospice patient"', ("scripts/helpers/work_queue_act.py",))}
check("11j2 ... and over William's answer of 12/5/2026 ('GV + hospice-only write-off'): the mirror names the narrowed line of the denial table, the ageing page, the work queue's planner and its actor, "
      "and each marker stands once in every copy of its helper - a copy from before writes a GV care-management claim off at its first denial of almost any kind",
      lambda: all(_PA.get(n) == m and all(_read(p).count(m) == 1 for p in ps) for n, (m, ps) in _PA_WANT.items()),
      lambda: {n: (_PA.get(n) == m, [_read(p).count(m) for p in ps]) for n, (m, ps) in _PA_WANT.items()})
SKILL_OVER = ('Where a skill and rules.md disagree, rules.md wins - for one: a care-management line is written off WONCS only when it is denied for hospice (B9), with or without GV, and denied for any other reason it is worked like every other denial (rules.md 12/5/2026, William\'s answer "GV + hospice-only write-off"), whatever `billing-unpaid-claims-task` says of a CCM line denied with GV (its 10/15/2026 line).')
_BOOT = _read("tools/nightly_bootstrap.sh").splitlines()
_bix = lambda s: [i for i, l in enumerate(_BOOT) if l.startswith(s)]
_TPL = _read("boards/templates/working_denials_template.html"); _ORD = re.search(r"const ORDER=\[([^\]]*)\]", _TPL); _DO = _lit("scripts/helpers/working_denials.py", "DISPO_ORDER")
check("11l the 12/5/2026 rules reach every run: (a) the two routines that load billing-unpaid-claims-task say rules.md wins over a skill, with the narrowed care-management write-off "
      "(the org skill still carries its 10/15/2026 line); (b) a fresh container's bootstrap copies the current rulebook LAST, over the registers folder - the stale copy of 11/27 in "
      "practices/ehpa/registers/ is gone and the Button's copy-back never puts one there again; (c) the denial board has a group for every disposition the engine gives, the care-management write-off (WRITEOFF) included, in the engine's order",
      lambda: all(T[k].count(SKILL_OVER) == 1 for k in ("columns", "billing_button"))
      and _bix('cp -r "$R"/practices/ehpa/registers/. "$W/registers/"') and _bix('cp "$R"/practices/ehpa/rules.md "$W/registers/"')
      and max(_bix('cp "$R"/practices/ehpa/rules.md "$W/registers/"')) > max(_bix('cp -r "$R"/practices/ehpa/registers/. "$W/registers/"'))
      and not os.path.exists(os.path.join(ROOT, "practices", "ehpa", "registers", "rules.md")) and T["billing_button"].count("NEVER rules.md (its home is practices/ehpa/rules.md") == 1
      and _ORD is not None and [x_.strip().strip("'\"") for x_ in _ORD.group(1).split(",")] == _DO and all(re.search(r"\b%s:\['" % d_, _TPL) for d_ in _DO),
      lambda: ([k for k in ("columns", "billing_button") if T[k].count(SKILL_OVER) != 1], _bix('cp "$R"/practices/ehpa/rules.md'), _ORD and _ORD.group(1), _DO))
def codes_of(rel, name):
    """the set a helper's source gives a name at its top level - read from the text, nothing is loaded or run"""
    for node in ast.parse(_read(rel)).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets): return set(ast.literal_eval(node.value))
    return None
check("11k 'care management' is ONE list, and the import keeps no list of its own (12/5/2026: no code is kept from GV at entry for being care management - its only reasons for a hospice visit without GV are the reporting line and a stop or pause): the denial engine (working_denials.CCM_CODES, both copies) and the aging pages (aging_refresh.CCM, both copies) name the same twelve codes, and every care-management code the import knows is among them - a code added in one place and not the others fails here",
      lambda: not hasattr(ci, "CENSUS_NO_GV") and set(ci.CENSUS_WHY) == {"report", "stop"}
      and codes_of("scripts/helpers/working_denials.py", "CCM_CODES") == codes_of("boards/working_denials.py", "CCM_CODES") == codes_of("scripts/helpers/aging_refresh.py", "CCM") == codes_of("tools/button/aging_refresh.py", "CCM") == set(CCM12)
      and len(CCM12) == 12 and set(ci.CCM) <= set(CCM12),
      lambda: (getattr(ci, "CENSUS_NO_GV", None), sorted(ci.CENSUS_WHY), CCM12, codes_of("boards/working_denials.py", "CCM_CODES"), codes_of("scripts/helpers/aging_refresh.py", "CCM"), codes_of("tools/button/aging_refresh.py", "CCM")))
WD = types.ModuleType("working_denials_under_test"); exec(compile(_read("scripts/helpers/working_denials.py"), "working_denials.py", "exec"), WD.__dict__)      # the denial engine's rules only: tables and pure functions, nothing is read or sent
_tl = lambda carc, cpt, mods="": WD.triage_line(carc, cpt, mods)[0]
_OTHER = sorted(k_ for k_ in WD.DENIAL_RULES if WD.norm(k_) != "B9") + ["CO16", "PR204", "CO97", "ZZ9"]      # every reason code of the denial table but the hospice one, a few written with their group, and one with no rule
check("11k2 WHAT THE TEXTS SAY ABOUT A DENIAL IS WHAT THE DENIAL ENGINE DOES (William's answer of 12/5/2026): a visit line denied for hospice is fixed and sent again (GV + rebill); a care-management line denied for hospice (CO-B9 or PR-B9) is written off WITH OR WITHOUT GV; "
      "a care-management line denied for ANY other reason is worked exactly like a visit line denied for it - GV on it changes nothing - for each of the twelve codes and every code of the denial table",
      lambda: _tl("COB9", "99309") == _tl("COB9", "99309", "GV") == "FIX" and "rebill Medicare with GV" in WD.triage_line("COB9", "99309")[1]
      and all(_tl("COB9", c) == _tl("COB9", c, "GV") == _tl("PRB9", c) == "WRITEOFF" for c in CCM12) and len(_OTHER) > 20
      and all(WD.triage_line(k, c, "GV") == WD.triage_line(k, c) == WD.triage_line(k, "99309") for c in CCM12 for k in _OTHER)
      and _tl("CO16", "99487", "GV") == _tl("CO16", "99309") == "FIX" and _tl("ZZ9", "99490", "GV") == "UNCLASSIFIED",
      lambda: [(c, k, WD.triage_line(k, c, "GV")[0], WD.triage_line(k, "99309")[0]) for c in CCM12 for k in _OTHER if WD.triage_line(k, c, "GV") != WD.triage_line(k, "99309")][:4])
check("11l the numbers the texts name are the numbers of the code: the helper's 30 seconds by the clock (20 for its one read), the 14 days of a saved copy and of a census nobody brought up to date, the 20 charts from which a share is judged; after a refusal up to five reads of the whole chart, "
      "the first two seconds after it, none started later than a minute after it, two that must show it free; the 30 days GV at entry rests; two visits refused both ways; the 890 characters of the line",
      lambda: (CA.HARD_LIMIT, CA.TIMEOUT, CA.KEEP_DAYS, CA.SHARE_FROM) == (30, 20, 14, 20) and ci.CENSUS_WAITS == (2.0, 2.0, 4.0, 8.0, 14.0) and (ci.CENSUS_FREE, ci.CENSUS_BUDGET, ci.CENSUS_READ_TIMEOUT, ci.CENSUS_PAGES, ci.CENSUS_PAGE_ROWS) == (2, 60.0, 20, 15, 100)
      and (ci.CENSUS_PAUSE_DAYS, ci.CENSUS_TWICE, ci.CENSUS_LINE_MAX) == (30, 2, 890)
      and "it waits no longer than 30 seconds and always ends with exit 0" in PARA and "it waits no longer than 30 seconds and always ends with exit 0" in para(T["cascade"]) and "{1,890}" in RSRC
      and all(TWICE_FREE in t for t in (CENSUS_RULE, PARA, FLAGS, STEP, LIVE_README)) and all("rests for 30 days" in t for t in (CENSUS_RULE, PARA, FLAGS, STEP, LIVE_README))
      and ci.CENSUS_NO_HOLD == CA.NO_HOLD == "nothing is held for the census")


# ---- 12. privacy and the checkout ------------------------------------------------------------------------------------------------------------
GATE = types.ModuleType("phi_gate_under_test"); GATE.__file__ = os.path.join(ROOT, "tools", "mirror", "phi_gate.py")
exec(compile(_read("tools/mirror/phi_gate.py"), GATE.__file__, "exec"), GATE.__dict__)      # the gate's text transform only: pure, no file, no network
for rel in (REL_HELPER, "tools/selftest/test_census_advice.py"):
    check("12a the privacy gate leaves %s exactly as it is (nothing in it reads as a patient's name, date or number)" % rel,
          lambda rel=rel: GATE.redact(_read(rel), {}, code=True) == _read(rel), lambda rel=rel: [(a, b) for a, b in zip(_read(rel).splitlines(), GATE.redact(_read(rel), {}, code=True).splitlines()) if a != b][:2])
PRINTED = ([LINE, M6["gv"][1], M6["asis"][1], M6b["down"][1], json.dumps(SNAP1)] + [cline(r)[0] for r in ALL9] + [json.dumps(r["reg"]["census"]) for r in REGS9] + list(LONG.values()) + [_f0[0], _f1[0], _f2[0], _dl[0], COUNTS1 % 3, COUNTS2 % (3, 2, 1)]
           + [l for r in ALL9 + [C1, C3, C5, C6] for l in r["out"].splitlines() if l.startswith("GV AT ENTRY")] + [x for r in REGS9 for x in digest(r["reg"])[0] + digest(r["reg"])[1]])
check("12b ... and every census line a run printed here, every word about a single visit, the saved copy, the register's census entry and what the digest makes of it",
      lambda: len(PRINTED) > 200 and [s[:120] for s in PRINTED if GATE.redact(s, {}, code=False) != s] == [], lambda: (len(PRINTED), [s[:160] for s in PRINTED if GATE.redact(s, {}, code=False) != s][:3]))
os.chdir(ROOT)
check("nothing was written in the checkout: every file git sees changed, untracked or ignored has the size and the time of writing it had before the first check",
      lambda: _git() == BEFORE and not BEFORE.startswith("git status failed"), lambda: sorted(set(_git().split("\n")) ^ set(BEFORE.split("\n")))[:6])
print("test_census_advice: %d checks, %d failed%s" % (N[0], len(FAILS), (" - " + "; ".join(FAILS))[:600] if FAILS else ""))
sys.exit(1 if FAILS else 0)
