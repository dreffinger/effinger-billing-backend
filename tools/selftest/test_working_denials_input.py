#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test, 12/11/2026 - the review of the Working Denials board's 'rerun'): what
#   scripts/helpers/working_denials.py reads. William's 'rerun' runs, in the run's workspace, `python3 denials_scan.py` (it writes
#   denials_<YYYYMMDD>.json, named by datetime.date.today()) and then `python3 working_denials.py --amd`. That folder also holds the
#   run's denials_updates_<stamp>.json files and scans kept from earlier runs. Until 12/11/2026 the helper read the last name of
#   sorted(glob('denials_*.json')): it crashed on a denials_updates file and quietly rebuilt the live board from an old scan.
# Decides: nothing. Runs the helper as its own program WITHOUT --amd (AdvancedMD is never asked; the practice database's two names point
#   at a closed local port) in fresh temporary folders, each holding the board template as the rerun leaves it there
#   (working_denials_template.html), and proves:
#   (a) no scan: ONE line saying why - run python3 denials_scan.py first - ending '- nothing written'; nothing is written, no 'board ->';
#   (b) only an older scan: the line names it (the newest older one when there are several; a scan dated after today is named as
#       such); it is never read and nothing is written;
#   (c) today's scan next to a denials_updates_<stamp>.json (a dict, as the run writes it): today's scan is read, the last line is
#       'board -> working_denials.html', the page holds exactly one data line - the template's placeholder line filled in, nothing
#       else changed - and the run's own count of '"visitid": ' on it is today's visits;
#   (d) names that only look like a scan (7 digits, 9 digits, a word) and an older scan next to today's: never read, today's is.
#   Every patient, chart, visit, check and amount is invented (Testperson A, 1000xxx); the helper changes no file it was given.
# Never touches: AdvancedMD, Neon, RingCentral, Drive, the network. Its temporary folder is removed when it ends, also after a failure.
# Run: python3 tools/selftest/test_working_denials_input.py   (exit 1 on any failure)
import os, sys, json, shutil, atexit, hashlib, datetime, tempfile, subprocess
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("the self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HELPER = os.path.join(ROOT, "scripts", "helpers", "working_denials.py")
TEMPLATE = os.path.join(ROOT, "boards", "templates", "working_denials_template.html")
PLACEHOLDER = "const D=/*__DATA__*/null;"            # the template's data line, as the rerun leaves it
FAILS = []; RAN = [0]

def check(name, cond, extra=""):
    RAN[0] += 1
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(extra)[:900]))
    if not cond: FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="working_denials_input_test_")
atexit.register(shutil.rmtree, TMP, True)          # this run's own folder only, at the end - also after a failed check or a crash
DEAD_DB = "postgresql://x:y@127.0.0.1:1/x"         # the practice database's names point at a closed port; no RingCentral name is passed on
ENV = {k: v for k, v in os.environ.items() if not k.startswith("RINGCENTRAL_")}
ENV.update(NEON_DATABASE_URL=DEAD_DB, DATABASE_URL=DEAD_DB, PYTHONDONTWRITEBYTECODE="1", NO_PROXY="", no_proxy="")
for _k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"): ENV[_k] = "http://127.0.0.1:9"

def stamp_of(n=0): return (datetime.date.today() + datetime.timedelta(days=n)).strftime("%Y%m%d")
def shift(stamp, n): return (datetime.datetime.strptime(stamp, "%Y%m%d").date() + datetime.timedelta(days=n)).strftime("%Y%m%d")
def updates_name(stamp): return "denials_updates_%s-%s-%sT0610Z.json" % (stamp[:4], stamp[4:6], stamp[6:])
def sha(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()

def line(patient, pid, visit, carc, amt):
    """one denied ERA line as denials_scan.py writes it (invented: check CHK1, carrier HUM01, a date of service 40 days back)"""
    return {"check": "CHK1", "checkid": 1, "carrier": "HUM01", "rarc": [], "patient": patient, "pid": pid, "visitid": visit,
            "dos": (datetime.date.today() - datetime.timedelta(days=40)).isoformat(), "cpt": "99349", "billed": 180.0,
            "group": "CO", "carc": carc, "reason": "invented reason", "amt": amt}
# today's scan: visit 1000002 has a CO-16 line (to fix) and a CO-45 line (contractual), visit 1000003 one CO-45 line
TODAY_ROWS = [line("Testperson A", 1000001, 1000002, "16", 120.0), line("Testperson A", 1000001, 1000002, "45", 35.5),
              line("Testperson A", 1000001, 1000003, "45", 20.0)]
TODAY_VISITS = [1000002, 1000003]
OLD = "denials_20200101.json"
OLD_ROWS = [line("Testperson B", 1000004, 1000005, "16", 75.0)]
UPDATES = {"schema": "wd-board-updates/1", "source": "selftest", "ops": [{"op": "update", "collection": "commands", "id": "cmd-selftest", "set": {"status": "done"}}]}
TODAY_OUT = ["visits triaged: 2 | actionable: 1 $120.00",
             "  %-12s %4d visits  $%12.2f  (%d patients)" % ("FIX", 1, 120.0, 1),
             "  %-12s %4d visits  $%12.2f  (%d patients)" % ("CONTRACTUAL", 1, 20.0, 1),
             "board -> working_denials.html"]

def run_case(label, files):
    """A fresh folder holding the template the rerun writes there and the files given (files(stamp) -> {name: content}); the helper
    is run there WITHOUT --amd. A run that crossed midnight is made again in a new folder (today's name changed under it)."""
    for _ in range(2):
        stamp = stamp_of()
        d = tempfile.mkdtemp(prefix=label + "_", dir=TMP)
        shutil.copy(TEMPLATE, os.path.join(d, "working_denials_template.html"))
        for name, data in files(stamp).items():
            with open(os.path.join(d, name), "w") as f: json.dump(data, f, indent=1)
        before = {n: sha(os.path.join(d, n)) for n in os.listdir(d)}
        p = subprocess.run([sys.executable, HELPER], cwd=d, env=ENV, capture_output=True, text=True, timeout=120)
        if stamp_of() == stamp: break
    return {"dir": d, "stamp": stamp, "code": p.returncode, "err": p.stderr, "lines": p.stdout.splitlines(), "before": before}

def new_files(r): return sorted(set(os.listdir(r["dir"])) - set(r["before"]))
def unchanged(r): return all(os.path.exists(os.path.join(r["dir"], n)) and sha(os.path.join(r["dir"], n)) == h for n, h in r["before"].items())
def page(r):
    """the page the helper wrote: its text, its data lines and the data of the first one (None when it cannot be read)"""
    p = os.path.join(r["dir"], "working_denials.html")
    if not os.path.exists(p): return "", [], None
    html = open(p).read(); lines = [l for l in html.split("\n") if l.startswith("const D=")]
    try: data = json.loads(lines[0][len("const D="):].rstrip(";")) if lines else None
    except ValueError: data = None
    return html, lines, data
def wd_json(r):
    p = os.path.join(r["dir"], "working_denials_%s.json" % r["stamp"])
    try: return json.load(open(p))
    except (OSError, ValueError): return None
def visit_ids(doc): return sorted(v.get("visitid") for v in (doc or {}).get("visits") or [])

TEMPLATE_TEXT = open(TEMPLATE).read()
check("the repository's template holds the placeholder line once and no visit", TEMPLATE_TEXT.split("\n").count(PLACEHOLDER) == 1
      and TEMPLATE_TEXT.count("/*__DATA__*/null") == 1 and TEMPLATE_TEXT.count('"visitid": ') == 0)

# ================================================================ (a) no scan at all
A = run_case("a", lambda s: {})
want = "no denials scan here (today's would be denials_%s.json) - run python3 denials_scan.py first - nothing written" % A["stamp"]
check("(a) no scan: exit 0, nothing on stderr", A["code"] == 0 and A["err"] == "", (A["code"], A["err"]))
check("(a) no scan: ONE line - run python3 denials_scan.py first - ending '- nothing written', no 'board ->' line", A["lines"] == [want], A["lines"])
check("(a) no scan: nothing written - no working_denials.html, no working_denials_<date>.json", new_files(A) == [] and unchanged(A), new_files(A))

# ================================================================ (b) only an older scan
B = run_case("b", lambda s: {OLD: OLD_ROWS})
want = "no scan from today (denials_%s.json) - only the older %s (not read) - run python3 denials_scan.py first - nothing written" % (B["stamp"], OLD)
check("(b) only an older scan: exit 0, nothing on stderr", B["code"] == 0 and B["err"] == "", (B["code"], B["err"]))
check("(b) only an older scan: ONE line naming it, ending '- nothing written', no 'board ->' line", B["lines"] == [want], B["lines"])
check("(b) only an older scan: it is not read and nothing is written; the old scan is unchanged", new_files(B) == [] and unchanged(B), new_files(B))
B2 = run_case("b2", lambda s: {OLD: OLD_ROWS, "denials_%s.json" % shift(s, -1): OLD_ROWS, updates_name(s): UPDATES})
want = "no scan from today (denials_%s.json) - only the older denials_%s.json (not read) - run python3 denials_scan.py first - nothing written" % (B2["stamp"], shift(B2["stamp"], -1))
check("(b) yesterday's scan and an older one next to today's denials_updates file: the line names yesterday's, the updates file is not taken",
      B2["code"] == 0 and B2["err"] == "" and B2["lines"] == [want], (B2["code"], B2["err"][-600:], B2["lines"]))
check("(b) ... and nothing is written, every file stays as it was", new_files(B2) == [] and unchanged(B2), new_files(B2))
B3 = run_case("b3", lambda s: {"denials_%s.json" % shift(s, 1): OLD_ROWS})
want = "no scan from today (denials_%s.json) - only denials_%s.json, dated after today (not read) - run python3 denials_scan.py first - nothing written" % (B3["stamp"], shift(B3["stamp"], 1))
check("(b) a scan dated after today is not today's either: named as such, not read, nothing written",
      B3["code"] == 0 and B3["err"] == "" and B3["lines"] == [want] and new_files(B3) == [] and unchanged(B3), (B3["lines"], new_files(B3)))

# ================================================================ (c) today's scan next to the run's denials_updates file
C = run_case("c", lambda s: {"denials_%s.json" % s: TODAY_ROWS, updates_name(s): UPDATES})
check("(c) today's scan next to a denials_updates file (a dict): exit 0, nothing on stderr", C["code"] == 0 and C["err"] == "", (C["code"], C["err"][-600:]))
check("(c) the last line is 'board -> working_denials.html'", C["lines"][-1:] == ["board -> working_denials.html"], C["lines"])
check("(c) today's scan is read: 2 visits triaged, 1 to work ($120.00), the counts by kind - the output is otherwise as before", C["lines"] == TODAY_OUT, C["lines"])
out = wd_json(C)
check("(c) working_denials_<date>.json holds today's scan: its 3 lines and its 2 visits", out is not None and out.get("total_lines") == 3
      and out.get("total_visits") == 2 and visit_ids(out) == TODAY_VISITS, out and (out.get("total_lines"), visit_ids(out)))
html, data_lines, data = page(C)
check("(c) the page holds exactly one data line and no '/*__DATA__*/null' left", len(data_lines) == 1 and "/*__DATA__*/null" not in html, (len(data_lines), html.count("/*__DATA__*/null")))
check("(c) the page is the template with only its data line filled in", bool(data_lines) and html.replace(data_lines[0], PLACEHOLDER, 1) == TEMPLATE_TEXT)
check("(c) the data line carries today's visits; the run's count of '\"visitid\": ' on the page is 2", data is not None and visit_ids(data) == TODAY_VISITS
      and data.get("total_lines") == 3 and html.count('"visitid": ') == 2, (data and visit_ids(data), html.count('"visitid": ')))
check("(c) the helper wrote only the page and working_denials_<date>.json; today's scan and the updates file are unchanged",
      new_files(C) == sorted(["working_denials.html", "working_denials_%s.json" % C["stamp"]]) and unchanged(C), new_files(C))

# ================================================================ (d) names that only look like a scan, and an older scan, next to today's
D = run_case("d", lambda s: {"denials_%s.json" % s: TODAY_ROWS, OLD: OLD_ROWS,
                             "denials_%s.json" % s[:7]: [line("Testperson C", 1000006, 1000007, "16", 60.0)],         # 7 digits
                             "denials_%s0.json" % s: [line("Testperson C", 1000006, 1000008, "16", 61.0)],            # 9 digits
                             "denials_x.json": [line("Testperson C", 1000006, 1000009, "16", 62.0)]})
check("(d) 7 digits, 9 digits, a word and an older scan next to today's: exit 0, the last line is 'board -> working_denials.html'",
      D["code"] == 0 and D["err"] == "" and D["lines"] == TODAY_OUT, (D["code"], D["err"][-600:], D["lines"]))
out = wd_json(D); html, data_lines, data = page(D)
check("(d) only today's scan is read: working_denials_<date>.json and the page carry its 3 lines and 2 visits, none of the others'",
      out is not None and out.get("total_lines") == 3 and visit_ids(out) == TODAY_VISITS and len(data_lines) == 1 and data is not None
      and visit_ids(data) == TODAY_VISITS, (out and visit_ids(out), data and visit_ids(data)))
check("(d) the helper wrote only the page and working_denials_<date>.json; every file it was given is unchanged",
      new_files(D) == sorted(["working_denials.html", "working_denials_%s.json" % D["stamp"]]) and unchanged(D), new_files(D))

print("\ntest_working_denials_input: %d checks, %d failed" % (RAN[0], len(FAILS)))
sys.exit(1 if FAILS else 0)
