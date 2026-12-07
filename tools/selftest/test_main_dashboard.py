#!/usr/bin/env python3
# PLAIN ENGLISH (self-test, 12/7/2026) - proves offline, with invented files only, that the Main Dashboard's data step
#   (tools/db/main_dashboard.py) does what its header says:
#   (1) the five documents have exactly the contract's keys, and every array of the series is as long as its list of days;
#   (2) the three census charts follow the Census inputs page: one row per encounter (a skip an entered retry replaced does not
#       count, an equal row goes to the newer batch), which statuses count, the Eastern pull day across midnight UTC, and the cascade's
#       empty night (null) against a recorded zero (0), the later of two documents of one night;
#   (3) the four columns come from the newest report that really scanned them - reports/button/latest.json is never read;
#   (4) each back-end process shows its last proven time, and the routine that has just run is timed now;
#   (5) the list rule: every label of boards/templates/irb_categories.json, the denial card id, the ask, the default - and the lists'
#       counts, dollars, new cards and sub-groups; a board read far shorter than the last full one is not used;
#   (6) the AdvancedMD stand-ins: 14 days of claim submissions, the efficiency cells, the financial rows and their month-over-month;
#   (7) the next credentialing task by William's rule (a deadline within 14 days first, else the most dollars blocked at the live payer
#       tracker), the skip file, a card whose name looks like patient data never shown, and a card's own step text never copied;
#   (8) planted patient-like text (a LAST,FIRST name, a birth date, a Medicare number, a member id, chart and visit numbers) in card
#       texts, run headlines, cascade notes and registers reaches NO output file and no printed line;
#   (9) an output folder inside a git checkout is refused (exit 2), a usage error exits 2, and nothing else ever exits non-zero:
#       each input removed or broken in turn still gives exit 0, the other sections and a fixed note;
#   (10) --no-neon, the canned answers of --neon-json, ONE failed database question turning the database off, change detection (and
#        that a document built from the database's older daily copy of a board never replaces one built from a newer read),
#        byte-identical output for the same --now, the one stdout line, and a writes file whose entries have exactly four keys and
#        point at files that exist;
#   (11) the step imports the standard library only, asks the database read-only questions only, writes nothing into the clone, and
#        the new files pass the repository's privacy gate unchanged.
#   Run: python3 tools/selftest/test_main_dashboard.py
import ast, contextlib, datetime, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True                                      # this test leaves nothing behind in the clone, not even a cache folder
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "db"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mirror"))
import main_dashboard as md
import weekly_scorecard as wsc
import board_apply as ba
import facesheets_needed as fn
import phi_gate

FAILS = []
UTC = datetime.timezone.utc
NOW = datetime.datetime(2026, 12, 7, 6, 39, tzinfo=UTC); NOW_S = "2026-12-07T06:39:00Z"; STAMP = "20261207T0639Z"   # a Monday, 1:39 AM Eastern
# The samples of patient-like text are assembled at run time: the privacy gate scrubs every file a mirror commit carries, this one
# included - written out, they would be rewritten and the checks that look for them would prove nothing (the self-tests' 11/25/2026 rule).
MBI_S = "1EG4" + "TE5MK73"
NAME_S = "FAKELAST" + "," + "FAKEFIRST"
DOB_S = "01/02/" + "1950"
MEM_S = "ZZ" + "1234" + "56789"
CHART_S = "9100" + "0001"; VISIT_S = "9200" + "0001"
PLANT = "%s DOB %s mem%s id %s chart %s visit %s %s" % (NAME_S, DOB_S, "ber", MEM_S, CHART_S, VISIT_S, MBI_S)
SECRETS = (NAME_S, "FAKELAST", "FAKEFIRST", DOB_S, MBI_S, MEM_S, CHART_S, VISIT_S)
FOUR_KEYS = ["collection", "doc_id", "file_path", "op"]
FEED_KEYS = ["last_check_at", "last_check_result", "last_ingest_at", "last_ingest_entered", "newest_dos", "newest_file"]
SERIES_KEYS = ["casc_changed", "casc_checked", "casc_dollars", "d", "dos", "dos_hosp", "dos_not", "pulled", "pulled_not", "sub_n", "sub_usd"]
LIST_KEYS = ["n", "new", "top", "url", "usd"]
PROC_KEYS = ["cadence", "expect_every_h", "headline", "key", "label", "last_at", "last_ok"]
EFF_KEYS = ["label", "posted_billed", "received_posted", "service_billed", "service_posted", "service_received"]


def check(n, c, detail=None):
    print(("ok   " if c else "FAIL ") + n + ("" if c or detail is None else "  -> %r" % (detail,)))
    (c or FAILS.append(n))


def ago(hours): return (NOW - datetime.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def put(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj))


def get(path):
    with open(path, encoding="utf-8") as fh: return json.load(fh)


def row(f, p, d, codes, s, pos=None, fee=None, file=None):
    r = {"f": f, "p": p, "d": d, "c": codes, "s": s, "dx": ["I10"], "prov": "FAKE", "u": 1, "file": file or ""}
    if pos: r.update({"pos": pos, "fee": fee, "fac": "FAKEFAC", "v": "vst" + VISIT_S, "ch": CHART_S, "lead": "FAKEPAYER"})
    return r


def report(stamp, ended, after=None, pay=None, ar=None, lines=None, col_ended=None, mode="live", trigger=None, status="ok"):
    sm = {"columns": {"before": {}, "after": after or {}}}
    if pay is not None: sm["posted"] = {"pay": pay, "woins": 0}
    if ar is not None: sm["outstanding"] = {"total": ar, "visits": 3, "charts": 3}
    steps = [{"name": "bootstrap", "status": "ok", "summary": "fake summary " + PLANT}]
    if after: steps.append({"name": "columns", "status": "ok", "started": ended, "ended": col_ended or ended, "summary": "fake columns " + PLANT, "lines": lines or []})
    j = {"schema": "button-run/1", "stamp": stamp, "mode": mode, "status": status, "started": ended, "ended": ended, "headline": "fake headline " + PLANT, "steps": steps, "summary": sm}
    if trigger: j["trigger"] = trigger
    return j


def cols(a, b, c, d): return {"charge_review": a, "claim_inspector": b, "unbilled": c, "exclusions": d}


def card(status, need, ask=None, amount=0, state=None, created=None, notes=None):
    c = {"patient": NAME_S, "dob": DOB_S, "mbi": MBI_S, "insid": MEM_S, "amdid": CHART_S, "facility": "FAKE FACILITY", "need": need, "why": "fake why " + PLANT,
         "amount": amount, "status": status, "notes": notes if notes is not None else [{"who": "Claude", "text": "fake note " + PLANT, "at": ago(200)}],
         "checks": [{"ok": True, "src": "fake", "result": PLANT}], "api": [{"text": PLANT}], "created": created or ago(300), "updated": ago(1), "syncAt": ago(1)}
    if ask: c["ask"] = ask
    if state: c["stateAt"] = state
    return c


def cards():
    return {
        "denial-12345-678901": card("william", "DENIAL ($120, v%s, DOS 2026-11-28, 99232, FAKEPAYER, CO-16): say what to do for %s" % (VISIT_S, NAME_S), amount=120, state=ago(2)),
        "denial-1234x-678902": card("william", "AUTHORIZATION ($80.5, v%s, DOS 2026-11-29): paste the authorization" % VISIT_S, amount="80.50", state=ago(30)),
        "fakecard-0001": card("william", "INSURANCE LOOK-UP: which plan for %s" % NAME_S, ask="facesheet", amount=200, state=ago(3)),
        "fakecard-0002": card("william", "no label here - %s" % PLANT, ask="carrier", amount="$1,250.50", state=ago(1),
                              notes=[{"who": "Claude", "text": PLANT, "at": ago(1)}, {"who": "William", "text": "answered " + PLANT, "at": ago(0.5)}]),
        "fakecard-0003": card("william", "WILLIAM: please look at %s" % NAME_S, amount=0, state=ago(100)),
        "fakecard-0004": card("william", "ONE DECISION: keep or drop", ask="decision", amount=60, state=ago(48)),
        "fakecard-0005": card("claude", "DENIAL ($500, v%s): waiting on a run" % VISIT_S, amount=500, state=ago(2)),
        "fakecard-0006": card("done", "DENIAL: closed", amount=999, state=ago(2)),
        "fakecard-0007": card("someone-else", "ASK THE PAYER: fake", amount=10, state=ago(2)),
        "fakecard-0008": card("william", "", ask="decision", amount=40, created=ago(5)),
    }


CRED_ROWS = [      # the cascade's export of the Credentialing Board: id, name, due, cycle, turn, need, contacts, holder, payment_alert
    {"id": "fake-a", "name": "Fake Payer A enrollment", "due": "2026-12-20", "turn": "claude", "need": "Send the fake form.", "holder": "Fake Holder", "contacts": "nobody",
     "payment_alert": {"FAKE4": "NEVER PAID fake reason"}},
    {"id": "fake-b", "name": "Fake Payer B revalidation", "due": "2026-11-30", "turn": "william",
     "need": "Call the fake line about " + PLANT + " and confirm the fake number. " + "Then read the fake letter and file the fake reply with the fake office. " * 3},
    {"id": "fake-c", "name": "Florida Community Care join network", "due": "2026-11-01", "turn": "william", "need": "Fake step."},
    {"id": "fake-d", "name": "Fake card " + NAME_S, "due": "2026-10-01", "turn": "william", "need": "fake " + PLANT},
    {"id": "fake-e", "name": "Fake Payer E", "due": "2027-03-01", "turn": "claude", "need": "Fake far step."},
    {"id": "fake-f", "name": "Fake done card", "due": "2026-11-15", "turn": "done", "need": "Fake."},
    {"id": "fake-g", "name": "Fake no-date card", "due": "TBD", "turn": "william", "need": "Fake undated step."},
]
NEON = {
    "stored": [],
    "claim_runs": [["2026-11-20", "1", "10", "1000.00", "2026-12-05 05:40:00+00"], ["2026-11-27", 2, 120, 20000.5, "2026-12-06 05:40:00+00"],
                   ["2026-12-04", "1", "30", "6000.00", "2026-12-07 05:40:00.123456+00"]],
    "items": [[json.dumps([{"id": "denial-55555-000001", "status": "william", "ask": None, "amount": 75, "label": "DENIAL (", "stateAt": ago(1), "updated": ago(1), "syncAt": ago(1), "created": ago(9), "w": None},
                           {"id": "fakecard-0100", "status": "claude", "ask": "facesheet", "amount": "12.50", "label": None, "stateAt": ago(1), "updated": ago(1), "syncAt": ago(1), "created": ago(9), "w": None}]),
               "2026-12-06 08:30:00.5+00", "2"]],
    "cred_cards": [["fake-n1", "Fake Neon card one", "2026-12-10", "claude", "2026-12-06 08:30:00.5+00"], ["fake-n2", "Fake Neon card two", "", "done", "2026-12-05 08:30:00+00"]],
    "payer_stuck": [["FAKE1", "5000.00", "NEVER PAID"], ["FLO99", "9000", "WARNING"], ["FAKE2", 100, "WARNING"], ["FAKE3", "260.75", "WARNING"], ["FAKE4", "70", "NEVER PAID"],
                    ["FAKE6", "0", "WARNING"]],
    "scorecard": [["20261207T0000Z", "2026-12-07 05:50:00.123456+00", "ok", "2026-11-30", "2026-12-06"]],
}


def world(base):
    """an invented repository clone and workspace, as a run finds them at 1:39 AM Eastern on Monday 12/7/2026"""
    repo, ws = os.path.join(base, "repo"), os.path.join(base, "ws")
    os.makedirs(os.path.join(repo, ".git")); os.makedirs(ws)
    for rel in ("boards/templates/irb_categories.json", "practices/ehpa/dashboard_skip.json"):
        os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True); shutil.copy(os.path.join(ROOT, rel), os.path.join(repo, rel))
    put(os.path.join(repo, "scripts", "helpers", "run_alerts.py"), "raise SystemExit('this helper is only ever READ by the step - it was run')\n"
        "CARD_FOR = {'FAKE1': 'fake-e', 'FLO99': 'fake-c',\n            'FAKE3': 'fake-b'}\n")
    reg = os.path.join(repo, "practices", "ehpa", "registers"); rb = os.path.join(repo, "reports", "button")
    # --- the feed: five batches built to try every rule of the Census inputs page
    put(os.path.join(reg, "feed_recon_20261201T0312Z.json"), {"schema": "fake", "built": "2026-12-01T03:20:00Z", "counts": {"entered": 2}, "rows": [   # 10:20 PM Eastern the evening BEFORE
        row("F1", "C1", "2026-11-28", ["99232"], "entered", "21", 100.0, "20261130"),
        row("F2", "C2", "2026-11-28", ["99308"], "dx"),                                      # a skip the retry batch below enters
        row("F3", "C3", "2026-11-29", ["99309", "99497"], "entered", "31", 150.0, "20261130"),
        row("F4", "", "2026-11-29", ["99232"], "nochart"),
        row("F5", "C5", "2026-11-29", ["99233"], "already")]})
    put(os.path.join(reg, "feed_recon_20261202T1904ZR.json"), {"schema": "fake", "built": "2026-12-02T19:05:00Z", "at": "2026-12-02T19:10:00.123456Z", "counts": {"entered": 2}, "rows": [
        row("F2b", "C2", "2026-11-28", ["99308"], "entered", "32", 80.0, "20261202"),         # the same visit under a new feed id: the chart key joins them
        row("F3", "C3", "2026-11-29", ["99497", "99309"], "entered", "31", 150.0, "20261130")]})   # the same row again, codes in another order: the newer batch wins
    put(os.path.join(reg, "feed_recon_20261206T1239Z.json"), {"schema": "fake", "built": "2026-12-06T12:59:00Z", "at": "2026-12-06T13:02:01Z", "counts": {"entered": 1}, "rows": [
        row("F8", "C8", "2026-12-05", ["99232"], "entered", "21", 100.0, "20261206"),
        row("F9", "C9", "2026-12-05", ["99232"], "voided"),
        row("F10", "C10", "2026-12-05", ["99999"], "cpt"),
        row("F11", "C11", "2026-12-04", ["99231"], "some_new_status"),                         # a status nobody knows yet counts as not entered
        row("F1", "C1", "2026-11-28", ["99232"], "already")]})                                # 'already' never outranks the entered row of 12/1
    put(os.path.join(reg, "feed_recon_1028.json"), {"schema": "fake", "built": None, "rows": [row("F13", "C13", "2026-10-27", ["99232"], "entered", "21", 100.0)]})   # the MMDD backlog stamp
    put(os.path.join(reg, "feed_recon_20261205T0330Z.json"), {"schema": "fake", "rows": [      # no time written: the stamp says 10:30 PM Eastern on 12/4
        row("F14", "C14", "2026-12-03", ["99232"], "entered", "21", 100.0),
        row("F15", "C15", "2026-12-03", ["99232"], "deceased")]})
    put(os.path.join(reg, "claimocity_ingest.json"), {"files": {"20261130_fake_feed.hl7": {"at": "2026-12-01T03:15:00Z"}, "20261206_fake_feed_%s.hl7" % CHART_S: {"at": "2026-12-06T12:50:00Z"}},
        "runs": [{"stamp": "20261201T0312Z", "at": "2026-12-01T03:20:00.5Z", "live": True, "files": ["20261130_fake_feed.hl7"], "exit": 0, "note": PLANT},
                 {"stamp": "20261206T1239Z", "at": "2026-12-06T13:02:01.935156Z", "live": True, "files": ["20261206_fake_feed.hl7"], "exit": 0}]})
    put(os.path.join(reg, "practice_db_written.jsonl"), "\n".join(json.dumps(x) for x in (
        {"at": "2026-12-01T03:30:00Z", "by": "2026-12-01T0312Z", "k": "feed_batches/20261201T0312Z"},
        {"at": "2026-12-07T05:00:00Z", "by": "sweep 20261207T050000Z", "k": "feed_checks/20261201T0312Z"},    # swept later: its time is the stamp's, not the sweep's
        {"at": "2026-12-07T01:35:40Z", "by": "2026-12-07T0134Z", "k": "feed_checks/20261207T0134Z"})) + "\nnot json " + PLANT + "\n")
    put(os.path.join(repo, "reports", "feed", "feed_monitor.json"), {"schema": "feed-monitor/1", "coverage": {"last_file": "20261206", "dos_max": "2026-12-05"}})
    # --- the nightly cascade: a night with no date field, two documents of one night, a recorded zero, and nights with nothing
    cr = os.path.join(reg, "cascade_runs")
    put(os.path.join(cr, "2026-12-02T0329Z.json"), {"at": "2026-12-02T03:29:00Z", "checked": 5, "changed": 1, "dollars": 160, "finished": "2026-12-02T03:50:00Z", "done": PLANT, "note": PLANT})
    put(os.path.join(cr, "2026-12-03T0535Z.json"), {"at": "2026-12-03T05:35:00Z", "date": "2026-12-03", "checked": 9, "changed": 9, "dollars": 9, "finished": "2026-12-03T06:00:00Z", "done": PLANT})
    put(os.path.join(cr, "2026-12-03T0730Z.json"), {"at": "2026-12-03T07:30:00Z", "date": "2026-12-03", "checked": 26, "changed": 0, "dollars": 0, "finished": "2026-12-03T07:50:00Z", "done": PLANT})
    put(os.path.join(cr, "2026-12-04T0535Z.json"), {"at": "2026-12-04T05:35:00Z", "date": "2026-12-04", "checked": 20, "changed": 3, "dollars": 470, "finished": "2026-12-04T06:10:00Z", "done": PLANT})
    put(os.path.join(cr, "2026-12-05T0535Z.json"), {"at": "2026-12-05T05:35:00Z", "date": "2026-12-05", "checked": 0, "changed": 0, "dollars": 0, "finished": "2026-12-05T06:00:00Z", "done": PLANT})
    # --- the run reports
    lines = [{"column": "unbilled", "kind": "Insurance order is missing on visit", "visits": 2, "ids": [VISIT_S, CHART_S]},
             {"column": "exclusions run 1700001", "kind": "AAA01 PA RETURND AS UNPRCESSBLE CLM", "visits": 3, "ids": [VISIT_S]},
             {"column": "claim inspector", "kind": "missing data / dx", "visits": [VISIT_S]},
             {"column": "exclusions run 1700002", "kind": "ZZZ99 a text nobody mapped " + PLANT, "visits": 4},
             {"column": "unbilled", "kind": "?", "visits": 1}, {"column": "feed", "kind": PLANT, "visits": 9},
             {"action": "fake", "chart": CHART_S, "visit": VISIT_S, "dollars": 5}, PLANT]
    put(os.path.join(rb, "2026-11-06T0039Z.json"), report("2026-11-06T0039Z", "2026-11-06T01:00:00Z", cols(0, 0, 4, 2), pay=10.0, ar=900.0))
    put(os.path.join(rb, "2026-12-01T0039Z.json"), "{ this file is broken " + PLANT)
    put(os.path.join(rb, "2026-12-02T0039Z.json"), report("2026-12-02T0039Z", "2026-12-02T01:00:00Z", cols(5, 5, 5, 5), pay=999.0, mode="dry"))
    put(os.path.join(rb, "2026-12-03T1500Z.json"), report("2026-12-03T1500Z", "2026-12-03T15:40:00Z", cols(7, 7, 7, 7), trigger=md.BUTTON_TRIGGER))
    put(os.path.join(rb, "2026-12-04T0639Z-engine.json"), report("2026-12-04T0639Z-engine", "2026-12-04T06:50:00Z", cols(0, 0, 2, 6)))
    put(os.path.join(rb, "2026-12-05T0039Z.json"), report("2026-12-05T0039Z", "2026-12-05T01:10:00Z", cols(1, 2, 3, 5), pay=100.0, ar=1000.0, col_ended="2026-12-05T00:50:00Z"))
    put(os.path.join(rb, "2026-12-06T1839Z.json"), report("2026-12-06T1839Z", "2026-12-06T19:20:00Z", cols(0, 1, 2, 4), pay=50.0, ar=1100.0, lines=lines, col_ended="2026-12-06T18:47:00Z"))
    put(os.path.join(rb, "2026-12-07T0539Z.json"), report("2026-12-07T0539Z", "2026-12-07T06:05:00Z", None, pay=25.0))           # the cascade's own report: no columns
    put(os.path.join(rb, "latest.json"), report("2026-12-07T0539Z", "2026-12-07T06:30:00Z", cols(9, 9, 9, 9), pay=7777.0, ar=8888.0))   # THE TRAP: never read
    put(os.path.join(rb, "outstanding_latest.json"), {"schema": "outstanding-claims/1", "at": "2026-12-06T19:15:00Z", "total": 1100.0, "rows": [{"patientid": CHART_S, "visitid": VISIT_S}]})
    put(os.path.join(reg, "board_turn_2026-12-07T0039Z.json"), {"what": "fake", "at": "2026-12-07T01:02:00Z", "cards_read": 10, "your_turn": 6, "facesheet": {"n": 2, "dollars": 1.0},
                                                                 "decision": {"n": 4, "dollars": 2.0}, "rows": [{"charts": [CHART_S], "kind": "facesheet", "text": PLANT}]})
    put(os.path.join(reg, "board_turn_20261205T0039Z.json"), {"at": "2026-12-05T01:02:00Z", "cards_read": 99, "your_turn": 1, "facesheet": {"n": 1}, "decision": {"n": 0}})
    put(os.path.join(reg, "practice_db_copies.json"), {"schema": "fake", "boards": {"fake_board_a": {"last_checked": "2026-12-06T08:39:49Z"}, "fake_board_b": {"last_checked": "2026-12-06T08:39:48Z"}},
        "runs": {"20261205T0838Z": {"fake_board_a": {"changed": [], "unchanged": ["x"]}}, "20261206T0838Z": {"fake_board_a": {"changed": ["x"], "unchanged": []}, "fake_board_b": {"changed": [], "unchanged": ["y"]}}}})
    # --- the workspace: the run's own read of the board and the cascade's credentialing rows
    for cid, c in cards().items(): put(os.path.join(ws, "board_read", "items", cid + ".json"), c)
    put(os.path.join(ws, "board_read", "meta", "other.json"), {"text": PLANT})
    fixed = (NOW - datetime.timedelta(minutes=20)).timestamp()
    for f in os.listdir(os.path.join(ws, "board_read", "items")): os.utime(os.path.join(ws, "board_read", "items", f), (fixed, fixed))
    put(os.path.join(ws, "cred_board_rows.json"), CRED_ROWS)
    put(os.path.join(ws, "neon.json"), NEON)
    return repo, ws


def run(*args):
    """the step in this process: (exit code, stdout, stderr)"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try: code = md.main(list(args))
        except SystemExit as e: code = e.code
    return code, out.getvalue(), err.getvalue()


def build(repo, ws, out, *extra, stamp=STAMP, now=NOW_S):
    return run("build", "--run", stamp, "--repo", repo, "--ws", ws, "--out", out, "--now", now, *extra)


def full(repo, ws, out, *extra, **kw):
    return build(repo, ws, out, "--board-items", os.path.join(ws, "board_read"), "--cred-rows", os.path.join(ws, "cred_board_rows.json"), "--neon-json", os.path.join(ws, "neon.json"), *extra, **kw)


def docs(out, stamp=STAMP):
    d = {}
    for k in md.COLLECTIONS:
        p = os.path.join(out, "docs", k, stamp + ".json")
        if os.path.exists(p): d[k] = get(p)
    return d


def tree(folder):
    """every file under a folder with its content's hash - to prove a folder was left alone"""
    out = {}
    for root, _dirs, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            with open(p, "rb") as fh: out[os.path.relpath(p, folder)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def all_text(folder):
    out = []
    for root, _dirs, files in os.walk(folder):
        for f in files:
            with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh: out.append(fh.read())
    return "\n".join(out)


def at(days, day): return days["d"].index(day)


def copy_world(base, name):
    dst = os.path.join(base, name); shutil.copytree(os.path.join(base, "repo"), os.path.join(dst, "repo"), symlinks=True)
    return os.path.join(dst, "repo")


tmp = tempfile.mkdtemp(prefix="main_dashboard_selftest_")
try:
    repo, ws = world(tmp)
    before = tree(repo)
    out1 = os.path.join(tmp, "out1")
    code, line, err = full(repo, ws, out1)
    D = docs(out1); st, se, li, am, cr = (D.get(k) for k in md.COLLECTIONS)
    printed = [line, err]

    # ---- 1. the contract's shape -------------------------------------------------------------------------------------------------------
    check("1a. a full call exits 0, writes all five documents and names them in ONE line that starts 'main_dashboard:'",
          code == 0 and sorted(D) == sorted(md.COLLECTIONS) and line.count("\n") == 1 and line.startswith("main_dashboard: 5 document(s) [status, series, lists, amd, cred] -> ")
          and line.rstrip().endswith("page url not set"), (code, line, err))
    check("1b. every document carries its schema, the run stamp and the one clock reading",
          all(D[k]["schema"] == "ehpa-dashboard-%s/1" % k and D[k]["stamp"] == STAMP and D[k]["at"] == NOW_S for k in D), {k: (v.get("schema"), v.get("stamp"), v.get("at")) for k, v in D.items()})
    check("1c. status has exactly the contract's keys (feed, columns, processes, pages, targets, notes ...)",
          sorted(st) == sorted(["schema", "stamp", "at", "by", "today", "feed", "columns", "processes", "pages", "targets", "notes"]) and sorted(st["feed"]) == FEED_KEYS
          and sorted(st["columns"]) == sorted(list(md.COLS) + ["at", "trend", "lines"]) and sorted(st["columns"]["trend"]) == sorted(list(md.COLS) + ["at"])
          and all(sorted(p) == PROC_KEYS for p in st["processes"]) and all(sorted(p) == ["group", "title", "url"] for p in st["pages"])
          and all(sorted(x) == ["column", "text", "visits"] for x in st["columns"]["lines"]) and st["today"] == "2026-12-07" and st["by"] == "manual run", st)
    check("1d. the quick links and the targets are the fixed lists: 8 billing and 6 practice pages, every link https, the contract's 8 targets",
          [p["group"] for p in st["pages"]] == ["billing"] * 8 + ["practice"] * 6 and all(p["url"].startswith("https://") for p in st["pages"])
          and st["targets"] == {"column_max": 20, "hospital_min": 15, "hospital_max": 20, "expected_share": 0.5, "feed_stale_days": 2, "snapshot_amber_hours": 3,
                                "snapshot_red_hours": 6, "efficiency_watch_days": 2}, (st["pages"], st["targets"]))
    days = se["days"]
    check("1e. series: exactly the contract's arrays, each as long as the list of days; the days run from the first day on hand to today without a gap",
          sorted(se) == ["at", "days", "schema", "stamp"] and sorted(days) == SERIES_KEYS and len({len(v) for v in days.values()}) == 1
          and days["d"][0] == "2026-10-27" and days["d"][-1] == "2026-12-07" and len(days["d"]) == 42 and days["d"] == sorted(set(days["d"])), {k: len(v) for k, v in days.items()})
    check("1f. lists: three lists with n, usd, new, url and top, plus claude with n and usd; as_of is when the board was read",
          sorted(li) == sorted(["schema", "stamp", "at", "as_of", "insurance", "denials", "questions", "claude"]) and all(sorted(li[k]) == LIST_KEYS for k in ("insurance", "denials", "questions"))
          and sorted(li["claude"]) == ["n", "usd"] and all(sorted(t) == ["label", "n", "usd"] for k in ("insurance", "denials", "questions") for t in li[k]["top"])
          and li["as_of"] == "2026-12-07T06:19:00Z" and [li[k]["url"] for k in ("insurance", "denials", "questions")] == [md.BOARD_URL + "#" + k for k in ("insurance", "denials", "questions")], li)
    sub, eff, fin = am["submissions"], am["efficiency"], am["financial"]
    check("1g. amd: submissions, efficiency and financial with the contract's keys; every block says source 'ours' and carries one note; the financial rows keep their order",
          sorted(am) == sorted(["schema", "stamp", "at", "submissions", "efficiency", "financial"])
          and sorted(sub) == sorted(["from", "to", "claims", "dollars", "expected", "posted", "as_of", "source", "note", "days"]) and sorted(sub["days"]) == ["d", "n", "usd"]
          and sorted(eff) == ["as_of", "months", "note", "source"] and all(sorted(m) == EFF_KEYS for m in eff["months"])
          and sorted(fin) == sorted(["thru", "prev_label", "cur_label", "source", "note", "rows"]) and all(sorted(r) == ["cur", "key", "label", "pct", "unit"] for r in fin["rows"])
          and [r["key"] for r in fin["rows"]] == ["days_in_ar", "total_ar", "unbilled", "excluded", "encounters", "charges", "payments", "adjustments"]
          and [r["unit"] for r in fin["rows"]] == ["days", "usd", "count", "count", "count", "usd", "usd", "usd"]
          and all(b["source"] == "ours" and b["note"] and "\n" not in b["note"] for b in (sub, eff, fin)), am)
    check("1h. cred: next (title, why, usd_blocked, due, next_step, url) and counts (overdue, due_14, open)",
          sorted(cr) == ["at", "counts", "next", "schema", "stamp"] and sorted(cr["next"]) == sorted(["title", "why", "usd_blocked", "due", "next_step", "url"])
          and sorted(cr["counts"]) == ["due_14", "open", "overdue"] and cr["next"]["url"] == md.CRED_URL, cr)

    # ---- 2. the three charts -----------------------------------------------------------------------------------------------------------
    def col(name, day): return days[name][at(days, day)]
    check("2a. dedupe: the skip an entered retry replaced does not count, the same row in two batches is one visit and goes to the newer batch, 'already' never outranks 'entered'",
          (col("pulled", "2026-11-30"), col("pulled", "2026-12-02"), col("pulled_not", "2026-11-30"), col("dos", "2026-11-28"), col("dos", "2026-11-29")) == (1, 2, 1, 2, 1),
          [(d, days["pulled"][i], days["pulled_not"][i], days["dos"][i]) for i, d in enumerate(days["d"]) if days["pulled"][i] or days["pulled_not"][i] or days["dos"][i]])
    check("2b. statuses: a bar counts 'entered' only; the amber part counts every status AdvancedMD did not get, an unknown spelling included; 'already' and 'voided' are in neither",
          (col("pulled", "2026-12-06"), col("pulled_not", "2026-12-06"), col("dos", "2026-12-05"), col("dos_not", "2026-12-05"), col("dos_not", "2026-12-04"), col("dos_not", "2026-11-29"), col("dos_not", "2026-12-03"))
          == (1, 2, 1, 1, 1, 1, 1) and sum(days["pulled"]) == 6 and sum(days["pulled_not"]) == 4 and sum(days["dos"]) == 6 and sum(days["dos_not"]) == 4,
          (sum(days["pulled"]), sum(days["pulled_not"]), sum(days["dos"]), sum(days["dos_not"])))
    check("2c. the pull day is Eastern: a batch built 03:20Z belongs to the evening before, a batch with no time takes its stamp's (03:30Z -> the day before), an MMDD stamp takes this year",
          (col("pulled", "2026-11-30"), col("pulled", "2026-12-01"), col("pulled", "2026-12-04"), col("pulled", "2026-12-05"), col("pulled", "2026-10-28")) == (1, 0, 1, 0, 1), days["pulled"])
    check("2d. hospital visits are the entered ones whose place of service is 21, by date of service; days without rows are 0, not null",
          (col("dos_hosp", "2026-11-28"), col("dos_hosp", "2026-11-29"), col("dos_hosp", "2026-12-05"), col("dos_hosp", "2026-12-03"), col("dos_hosp", "2026-10-27")) == (1, 0, 1, 1, 1)
          and sum(days["dos_hosp"]) == 4 and all(v is not None for k in ("pulled", "pulled_not", "dos", "dos_not", "dos_hosp") for v in days[k]), days["dos_hosp"])
    casc = lambda day: (col("casc_checked", day), col("casc_changed", day), col("casc_dollars", day))
    check("2e. cascade: a night with no document is null, a recorded zero is 0, the later of two documents of one night wins, a document without a date takes the Eastern day of its time",
          (casc("2026-12-01"), casc("2026-12-02"), casc("2026-12-03"), casc("2026-12-04"), casc("2026-12-05"), casc("2026-12-06"), casc("2026-12-07"))
          == ((5, 1, 160), (None, None, None), (26, 0, 0), (20, 3, 470), (0, 0, 0), (None, None, None), (None, None, None)), [casc(d) for d in days["d"][-8:]])
    check("2f. claims submitted come from the claim runs by day: a number on a day with a listed run, null on every other day",
          (col("sub_n", "2026-11-20"), col("sub_usd", "2026-11-20"), col("sub_n", "2026-11-27"), col("sub_usd", "2026-11-27"), col("sub_n", "2026-12-04"), col("sub_usd", "2026-12-04"), col("sub_n", "2026-12-05"))
          == (10, 1000.0, 120, 20000.5, 30, 6000.0, None) and sum(1 for v in days["sub_n"] if v is not None) == 3, days["sub_n"])
    rows5 = md.encounters(md.read_batches(repo)[0])
    check("2g. the rules themselves: 15 feed rows are 12 encounters; the page's day of a time text (a bare date is the evening before, no zone is the day as written, summer time is 4 hours)",
          len(rows5) == 12 and md.page_day("2026-12-07") == "2026-12-06" and md.page_day("2026-12-07T05:51:57") == "2026-12-07" and md.page_day("2026-12-07T03:00:00Z") == "2026-12-06"
          and md.page_day("2026-07-01T03:30:00Z") == "2026-06-30" and md.page_day("2026-07-01T04:30:00Z") == "2026-07-01" and md.page_day("2026-12-07 05:51:57.948271+00") == "2026-12-07"
          and md.page_day("2026-12-06T23:30:00-05:00") == "2026-12-06" and md.page_day("no time") is None and md.page_day(None) is None, len(rows5))
    t0 = datetime.datetime(2025, 1, 1, tzinfo=UTC); hours = [t0 + datetime.timedelta(hours=h) for h in range(0, 24 * 365 * 4, 1)]
    zone_ok = md.NEW_YORK is None or all(md.eastern(t) == md.eastern_rule(t) for t in hours)
    keep = md.NEW_YORK; md.NEW_YORK = None
    try: rule_day = (md.et_day(datetime.datetime(2026, 3, 8, 6, 59, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 3, 8, 7, 0, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 11, 1, 5, 59, tzinfo=UTC)),
                         md.et_day(datetime.datetime(2026, 11, 1, 6, 0, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 12, 7, 4, 59, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 7, 1, 3, 59, tzinfo=UTC)))
    finally: md.NEW_YORK = keep
    check("2h. Eastern time without a time zone database (the US rule) agrees with the database for every hour of four years, and turns at 07:00Z in March and 06:00Z in November",
          zone_ok and rule_day == ("2026-03-08", "2026-03-08", "2026-11-01", "2026-11-01", "2026-12-06", "2026-06-30"), (zone_ok, rule_day))

    # ---- 3. the four columns -----------------------------------------------------------------------------------------------------------
    c4 = st["columns"]
    check("3a. THE TRAP: reports/button/latest.json (9/9/9/9) is ignored and so is the cascade's newer report with empty columns - the newest reading that scanned them is used, at the time of the columns step",
          [c4[k] for k in md.COLS] == [0, 1, 2, 4] and c4["at"] == "2026-12-06T18:47:00Z" and 9 not in [v for k in md.COLS for v in c4["trend"][k]], c4)
    check("3b. the trend lists every reading oldest first (a suffixed report name and a dry run included, a broken file skipped), one time per reading",
          c4["trend"]["at"] == ["2026-11-06T01:00:00Z", "2026-12-02T01:00:00Z", "2026-12-03T15:40:00Z", "2026-12-04T06:50:00Z", "2026-12-05T00:50:00Z", "2026-12-06T18:47:00Z"]
          and c4["trend"]["exclusions"] == [2, 5, 7, 6, 5, 4] and c4["trend"]["charge_review"] == [0, 5, 7, 0, 1, 0], c4["trend"])
    check("3c. at most four lines, the largest first, each a column key, a fixed phrase and a visit COUNT: an unknown kind reads 'other', a kind of '?' reads 'reason not recorded', a line without a column is left out",
          c4["lines"] == [{"column": "exclusions", "text": "other", "visits": 4}, {"column": "exclusions", "text": "returned as unprocessable", "visits": 3},
                          {"column": "unbilled", "text": "insurance order missing on the visit", "visits": 2}, {"column": "claim_inspector", "text": "missing data or diagnosis", "visits": 1}], c4["lines"])
    kinds = {"Insurance order is missing on visit": "insurance order missing on the visit", "One or more charges within this visit have errors. Charges with errors": "charge errors on the visit",
             "Unresolved Claim Inspector errors": "unresolved Claim Inspector errors", "A payment from the prior payor is required before another claim can be": "waiting for the prior payer's payment",
             "Facility is missing NPI information": "facility NPI missing", "Date of service is outside insurance coverage effective dates": "service date outside the coverage dates",
             "Payment reason codes are missing or do not balance.": "payment reason codes missing or out of balance", "MSP code required": "Medicare secondary payer code missing",
             "Subscriber sex is invalid for insurance coverage": "subscriber details invalid", 'Bill Insurance = "No" at charge level': "charge set not to bill insurance",
             "missing data / dx": "missing data or diagnosis", "advisory": "advisory only", "future DOS from the feed": "date of service in the future",
             "AAA01 CH FH  PREF0288:INVALID PAYER ID/CPID": "payer ID rejected by the clearinghouse", "AAA01 PA CATEGORY: RETURNED AS UNPROCESSABLE CLAIM": "returned as unprocessable",
             "AAA01 CH EC  MISSING PAYER CITY": "payer address incomplete", "AAA01 CH FH  PREF0283:MISSING PAYER DOC CONTROL NUM": "claim control number missing",
             "AAA01 CH AM  PREF0201:MISSING ORIGINAL REF NUMBER": "original claim number missing", "AAA01 PA  REJCTD FOR INVAL INFO": "rejected for invalid information",
             "AAA01 PA  ACCEPTANCE INTO ADJUDICATION": "accepted, waiting to clear", "AAA01 PA SUBSCRIBER ID IS EIGHT NUMERIC CHARACTERS": "subscriber ID rejected",
             "AAA01 CH FI  PSBR0134:INVALID PAYER RESP SEQ NUM CODE": "payer order code invalid", None: "reason not recorded", "": "reason not recorded", "brand new words": "other"}
    wrong = {k: md.kind_phrase(k) for k, v in kinds.items() if md.kind_phrase(k) != v}
    check("3d. every kind of line seen in real reports maps to its fixed phrase, and the column names to the four keys",
          not wrong and [md.column_key(x) for x in ("unbilled", "claim inspector", "claim_inspector", "CI", "exclusions run 1700001", "exclusions", "EXC", "Charge Review", "feed", None)]
          == ["unbilled", "claim_inspector", "claim_inspector", "claim_inspector", "exclusions", "exclusions", "exclusions", "charge_review", None, None], wrong)

    # ---- 4. the back-end processes -----------------------------------------------------------------------------------------------------
    P = {p["key"]: p for p in st["processes"]}
    check("4a. seven processes, each with its last proven time and a headline composed from numbers; the Billing Button is on demand (never late)",
          list(P) == ["columns", "cascade", "feed", "db_copy", "facesheets", "scorecard", "button"]
          and (P["columns"]["last_at"], P["columns"]["headline"], P["columns"]["expect_every_h"]) == ("2026-12-06T18:47:00Z", "0 / 1 / 2 / 4 after the run", 6)
          and (P["cascade"]["last_at"], P["cascade"]["headline"], P["cascade"]["expect_every_h"]) == ("2026-12-05T06:00:00Z", "0 checked, 0 changed", 24)
          and (P["feed"]["last_at"], P["feed"]["headline"], P["feed"]["last_ok"]) == ("2026-12-07T01:35:40Z", "nothing new; newest file 12/06", True)
          and (P["db_copy"]["last_at"], P["db_copy"]["headline"]) == ("2026-12-06T08:39:49Z", "2 pages checked, 1 changed")
          and (P["facesheets"]["last_at"], P["facesheets"]["headline"]) == ("2026-12-07T01:02:00Z", "6 cards on your turn: 2 face sheets, 4 decisions")
          and (P["scorecard"]["last_at"], P["scorecard"]["headline"], P["scorecard"]["expect_every_h"]) == ("2026-12-07T05:50:00Z", "week of 11/30 to 12/06", 168)
          and (P["button"]["last_at"], P["button"]["headline"], P["button"]["expect_every_h"]) == ("2026-12-03T15:40:00Z", "7 / 7 / 7 / 7 after the press", None)
          and all(p["last_ok"] is True for p in P.values()), st["processes"])
    f4 = st["feed"]
    check("4b. the feed block: the newest file's date only (never the rest of a file name), the last ingest and what it entered, the last check - a swept row keeps its own time - and the newest date of service",
          f4 == {"newest_file": "20261206", "last_ingest_at": "2026-12-06T13:02:01Z", "last_ingest_entered": 1, "last_check_at": "2026-12-07T01:35:40Z", "last_check_result": "nothing_new",
                 "newest_dos": "2026-12-05"}, f4)
    seen = {}
    for routine, stamp in (("columns", "20261206T1839Z"), ("columns", STAMP), ("cascade", "20261205T0535Z"), ("cascade", STAMP), ("feed", STAMP), ("button", "20261203T1500Z"), ("button", STAMP)):
        o = os.path.join(tmp, "out_r_%s_%s" % (routine, stamp)); c2, l2, e2 = full(repo, ws, o, "--routine", routine, stamp=stamp); printed += [l2, e2]
        d2 = docs(o, stamp)["status"]; seen[(routine, stamp == STAMP)] = (c2, {p["key"]: p for p in d2["processes"]}[routine], d2["by"], d2["feed"])
    check("4c. the routine named by --routine has just run: its time is now and it is ok; its headline is its own numbers when its own record is on hand, else 'finished just now'",
          all(v[0] == 0 and v[1]["last_at"] == NOW_S and v[1]["last_ok"] is True for v in seen.values())
          and seen[("columns", False)][1]["headline"] == "0 / 1 / 2 / 4 after the run" and seen[("columns", True)][1]["headline"] == "finished just now; last reading 0 / 1 / 2 / 4"
          and seen[("cascade", False)][1]["headline"] == "0 checked, 0 changed" and seen[("cascade", True)][1]["headline"] == "finished just now; last night on record: 0 checked, 0 changed"
          and seen[("feed", True)][1]["headline"] == "nothing new; newest file 12/06" and seen[("feed", True)][3]["last_check_at"] == NOW_S
          and seen[("button", False)][1]["headline"] == "7 / 7 / 7 / 7 after the press" and seen[("button", True)][1]["headline"] == "finished just now"
          and [seen[k][2] for k in (("columns", True), ("cascade", True), ("feed", True), ("button", True))] == ["columns run", "nightly cascade", "feed check", "Billing Button"],
          {k: (v[1]["last_at"], v[1]["headline"]) for k, v in seen.items()})
    put(os.path.join(ws, "outbox", "practice_db", STAMP, "docs", "feed_checks__%s.json" % STAMP), {"schema": "practice-feed-check/1", "stamp": STAMP, "at": ago(0.1), "result": "blocked", "line": PLANT})
    o = os.path.join(tmp, "out_blocked"); c2, l2, e2 = full(repo, ws, o, "--routine", "feed"); printed += [l2, e2]; d2 = docs(o)["status"]; pf = {p["key"]: p for p in d2["processes"]}["feed"]
    shutil.rmtree(os.path.join(ws, "outbox", "practice_db"))
    check("4d. a feed check that was blocked says so (the run's own Practice Database row is the one file that knows): result 'blocked', not ok, a fixed headline",
          c2 == 0 and d2["feed"]["last_check_result"] == "blocked" and pf["last_ok"] is False and pf["headline"] == "the last check was blocked; newest file 12/06" and pf["last_at"] == NOW_S, (d2["feed"], pf))

    # ---- 5. the list rule --------------------------------------------------------------------------------------------------------------
    cats_file = get(os.path.join(ROOT, "boards", "templates", "irb_categories.json")); cats = md.load_categories(ROOT)
    def where(cid, need, ask=None, c=None): return md.category({"id": cid, "label": md.leading_label(need), "ask": ask}, c or cats)[0]
    bad = [k for k, v in cats_file["by_label"].items() if where("fakecard-1", k + ": fake text") != v or where("fakecard-1", "  " + k + " ($12, v1, DOS 2026-11-28, 99232): fake text") != v
           or where("denial-12345-678901", k + ": fake text") != "denials" or where("fakecard-1", k.lower() + ": fake text", "facesheet") != "insurance"]
    spec = {"insurance": ["INSURANCE LOOK-UP", "CARRIER NEEDED", "EMPLOYER PLAN CARD NEEDED", "AUTHORIZATION"],
            "denials": ["DENIAL", "APPEAL", "APPEAL FOLLOW-UP", "RECORDS", "CREDENTIALING", "PLACE OF SERVICE", "CORRECTED CLAIM", "HOSPICE AFTER GV", "RE-DATE NOT FINISHED", "ASK THE PAYER", "ASK THE SECONDARY"],
            "questions": ["WHICH SECONDARY", "PLAN IN FORCE", "ONE DECISION", "DECIDE", "YOUR CALL", "PAST 12 MONTHS"]}
    check("5a. every label of the category file lands in its list - before a colon or before the work queue's '($..., v..., DOS ...)' - and the file holds exactly the 21 labels of the rule",
          not bad and cats_file["by_label"] == {k: lst for lst, ks in spec.items() for k in ks} and cats_file["order"] == ["insurance", "denials", "questions"]
          and cats_file["by_ask"] == {"facesheet": "insurance", "carrier": "insurance", "decision": "questions"} and cats_file["default"] == "questions"
          and cats_file["denial_id"] == "^denial-[0-9x]+-[0-9]+$" and sorted(cats_file["top_labels"]) == sorted(cats_file["by_label"]) and cats_file["label_pattern"] == md.LABEL_PATTERN
          and cats_file["rule_order"] == list(md.RULE_ORDER), bad)
    check("5b. the order of the rule: a denial card id first (whatever its label says), then the label, then the ask (facesheet, carrier -> insurance; decision -> questions), then questions",
          [where("denial-12345-678901", "AUTHORIZATION: x"), where("denial-1234x-678902", "", "facesheet"), where("denial-abc-1", "", "facesheet"), where("xdenial-1-1", ""), where("denial-1-2-3", ""),
           where("fakecard-1", "AUTHORIZATION: x", "decision"), where("fakecard-1", "no label", "facesheet"), where("fakecard-1", "no label", "carrier"), where("fakecard-1", "no label", "decision"),
           where("fakecard-1", "WILLIAM: x"), where("fakecard-1", "", "something else"), where("fakecard-1", None)]
          == ["denials", "denials", "insurance", "questions", "questions", "insurance", "insurance", "insurance", "questions", "questions", "questions", "questions"])
    alt = dict(cats, rule=["by_label", "denial_id", "by_ask"])
    check("5c. the file's rule_order is honoured: with the label asked first, an AUTHORIZATION card with a denial id goes to insurance; a broken category file gives no lists rather than a guess",
          where("denial-12345-678901", "AUTHORIZATION: x", c=alt) == "insurance" and where("denial-12345-678901", "no label", c=alt) == "denials" and md.load_categories(os.path.join(tmp, "nowhere")) is None)
    check("5d. the lists: William's cards by list with count, dollars (a number or the number a text starts with), the cards whose turn began in the last 24 hours, and the sub-groups largest first",
          li["insurance"] == {"n": 2, "usd": 1450.5, "new": 1, "url": md.BOARD_URL + "#insurance", "top": [{"label": "Carrier needed", "n": 1, "usd": 1250.5}, {"label": "Insurance look-up", "n": 1, "usd": 200.0}]}
          and li["denials"] == {"n": 2, "usd": 200.5, "new": 1, "url": md.BOARD_URL + "#denials", "top": [{"label": "Denial", "n": 1, "usd": 120.0}, {"label": "Authorization", "n": 1, "usd": 80.5}]}
          and li["questions"] == {"n": 3, "usd": 100.0, "new": 1, "url": md.BOARD_URL + "#questions",
                                  "top": [{"label": "One decision", "n": 1, "usd": 60.0}, {"label": "Decision", "n": 1, "usd": 40.0}, {"label": "Other", "n": 1, "usd": 0.0}]}, li)
    summ = get(os.path.join(out1, "summary.json"))
    check("5e. cards waiting on a run are only counted (claude), a done card is nowhere, and the summary keeps only the COUNT of labels the map does not cover",
          li["claude"] == {"n": 2, "usd": 510.0} and summ["headline"]["facts"]["lists"] == {"source": "board read", "cards": 10, "unmapped_labels": 1}, (li["claude"], summ["headline"]["facts"]))
    o = os.path.join(tmp, "out_neon_items"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon.json")); printed += [l2, e2]; d2 = docs(o)
    check("5f. without a board read the newest copy in the database is used: as_of is the time of that copy",
          c2 == 0 and d2["lists"]["as_of"] == "2026-12-06T08:30:00Z" and (d2["lists"]["denials"]["n"], d2["lists"]["denials"]["usd"], d2["lists"]["denials"]["new"]) == (1, 75.0, 1)
          and d2["lists"]["claude"] == {"n": 1, "usd": 12.5} and d2["lists"]["insurance"]["n"] == 0, d2.get("lists"))
    r2 = copy_world(tmp, "short"); bt = os.path.join(r2, "practices", "ehpa", "registers", "board_turn_2026-12-07T0039Z.json"); j = get(bt); j["cards_read"] = 100; put(bt, j)
    o = os.path.join(tmp, "out_short"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; d2 = docs(o)
    check("5g. a board read far shorter than the last full one (10 cards against 100) is not used: the database copy is, and a fixed note says so",
          c2 == 0 and d2["lists"]["as_of"] == "2026-12-06T08:30:00Z" and md.NOTES["lists_short"] in d2["status"]["notes"], (d2.get("lists"), d2["status"]["notes"]))
    one = os.path.join(tmp, "items_one.json"); put(one, {"items": cards()}); lst = os.path.join(tmp, "items_list.json"); put(lst, [dict(c, id=k) for k, c in cards().items()])
    ids = lambda path: sorted(c["id"] for c in md.read_board_files(path)[0])
    check("5h. a board read is taken in the shapes facesheets_needed.py takes: a folder (or its items/ sub-folder), {card id: card}, {'items': ...}, a list of cards with an id",
          ids(os.path.join(ws, "board_read")) == ids(os.path.join(ws, "board_read", "items")) == ids(one) == ids(lst) == sorted(cards())
          == sorted(fn.load_items(os.path.join(ws, "board_read"), None)) == sorted(fn.load_items(None, one)))

    # ---- 6. the AdvancedMD stand-ins ---------------------------------------------------------------------------------------------------
    check("6a. submissions: the last 14 Eastern days, a number per day with a listed run and null otherwise, the totals, half of the dollars as expected, what the runs posted in the same days",
          (sub["from"], sub["to"], len(sub["days"]["d"]), sub["claims"], sub["dollars"], sub["expected"], sub["posted"], sub["as_of"]) == ("2026-11-24", "2026-12-07", 14, 150, 26000.5, 13000.25, 175.0, "2026-12-07T05:40:00Z")
          and sub["days"]["n"] == [None, None, None, 120, None, None, None, None, None, None, 30, None, None, None] and sub["days"]["usd"][3] == 20000.5 and sub["days"]["usd"][10] == 6000.0, sub)
    check("6b. efficiency: the previous and the current month by the month a visit was entered; only the cells our records can give (service to feed file, service to entered, feed file to entered)",
          eff["months"] == [{"label": "Nov", "service_received": 2.0, "service_posted": 2.0, "service_billed": None, "received_posted": 0.0, "posted_billed": None},
                            {"label": "Dec", "service_received": 2.0, "service_posted": 2.2, "service_billed": None, "received_posted": 0.7, "posted_billed": None}]
          and eff["as_of"] == "2026-12-06T13:02:01Z", eff)
    F = {r["key"]: (r["cur"], r["pct"]) for r in fin["rows"]}
    check("6c. financial: the open balance the runs record, the two column counts, feed visits entered and their fees this month, payments the live runs posted (a dry run and latest.json never count), "
          "days in A/R by the formula; each against the same days of the month before where both sides exist; adjustments empty",
          F == {"days_in_ar": (73.3, None), "total_ar": (1100.0, 22.2), "unbilled": (2, -50.0), "excluded": (4, 100.0), "encounters": (4, None), "charges": (430.0, None), "payments": (175.0, 1650.0),
                "adjustments": (None, None)} and (fin["thru"], fin["prev_label"], fin["cur_label"]) == ("2026-12-07", "Nov", "Dec"), F)
    check("6d. the day one month earlier keeps its number, or the month's last day when that month is shorter",
          [md.prev_month_day(datetime.date(*d)).isoformat() for d in ((2026, 12, 7), (2026, 3, 31), (2028, 3, 30), (2027, 1, 15), (2026, 10, 31))]
          == ["2026-11-07", "2026-02-28", "2028-02-29", "2026-12-15", "2026-09-30"])

    # ---- 7. the next credentialing task ------------------------------------------------------------------------------------------------
    nx = cr["next"]; cf = summ["headline"]["facts"]["cred"]
    check("7a. William's rule: a task due within 14 days or overdue jumps ahead, earliest deadline first - but never one the skip file names, Florida Community Care today, and never a card whose name looks like patient data",
          (nx["title"], nx["due"], nx["usd_blocked"], nx["why"]) == ("Fake Payer B revalidation", "2026-11-30", 260.75, "Overdue by 7 days (due 11/30/2026). $261 billed and unpaid for 45 days or more. William's turn.")
          and cr["counts"] == {"overdue": 3, "due_14": 1, "open": 6} and (cf["withheld"], cf["skipped_by_rule"], cf["source"], cf["dollars"]) == (1, 1, "card list", "payer tracker"), (cr, cf))
    check("7b. a card's own step text is NEVER copied (on the live board it holds names and sign-in hints): the next step is one of two fixed sentences, each within 160 characters",
          nx["next_step"] == md.NEXT_STEP_PAYER and len(md.NEXT_STEP_PAYER) <= 160 and len(md.NEXT_STEP_BOARD) <= 160 and len(nx["why"]) <= 160 and len(nx["title"]) <= 160
          and "fake line" not in all_text(out1) and "fake form" not in all_text(out1) and "need" not in md.SQL["cred_cards"], nx)
    check("7c. dollars blocked come from the live payer tracker through the card of each payer code: CARD_FOR of run_alerts.py (read, never run), else the card that carries the code itself; "
          "a payer with no card and a payer with nothing unpaid add nothing",
          (cf["payer_codes"], cf["card_map"], cf["cards_with_dollars"], cf["codes_without_card"]) == (6, 3, 4, 1) and "run_alerts" not in sys.modules
          and md.card_map(repo) == {"FAKE1": "fake-e", "FLO99": "fake-c", "FAKE3": "fake-b"} and len(md.card_map(ROOT)) >= 20 and md.card_map(os.path.join(tmp, "nowhere")) == {}, cf)
    put(os.path.join(ws, "cred_far.json"), [r for r in CRED_ROWS if r["id"] in ("fake-e", "fake-g")] + [{"id": "fake-c", "name": "Florida Community Care ERA", "due": "2027-01-15", "turn": "william"},
                                                                                                         {"id": "fake-h", "name": "Fake Payer H", "due": "2027-01-10", "turn": "william"}])
    o = os.path.join(tmp, "out_cred_far"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon.json"), "--cred-rows", os.path.join(ws, "cred_far.json")); printed += [l2, e2]; n2 = docs(o)["cred"]
    check("7d. with no deadline within 14 days the most dollars blocked comes first - before a nearer deadline with no dollars, and never the skipped card with its larger dollars",
          c2 == 0 and (n2["next"]["title"], n2["next"]["usd_blocked"], n2["next"]["due"], n2["next"]["why"], n2["next"]["next_step"])
          == ("Fake Payer E", 5000.0, "2027-03-01", "The most dollars blocked; no deadline within 14 days. $5,000 billed and unpaid for 45 days or more. Claude's turn.", md.NEXT_STEP_PAYER)
          and n2["counts"] == {"overdue": 0, "due_14": 0, "open": 4}, n2)
    o = os.path.join(tmp, "out_cred_neon"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon.json")); printed += [l2, e2]; n3 = docs(o)["cred"]
    check("7e. without the cascade's rows the cards come from the database: the card due in 3 days is next; a done card is not open; a card with no payer alert gets the plain sentence",
          c2 == 0 and (n3["next"]["title"], n3["next"]["due"], n3["next"]["usd_blocked"], n3["next"]["why"], n3["next"]["next_step"])
          == ("Fake Neon card one", "2026-12-10", None, "Due in 3 days (12/10/2026). Claude's turn.", md.NEXT_STEP_BOARD) and n3["counts"] == {"overdue": 0, "due_14": 1, "open": 1}, n3)
    tie = [{"id": "t1", "name": "Fake tie B", "due": "2026-12-09", "turn": "claude", "need": "x", "payment_alert": {"FAKE5": "WARNING fake reason"}}, {"id": "t2", "name": "Fake tie A", "due": "2026-12-09", "turn": "claude", "need": "y"},
           {"id": "t3", "name": "Fake day fourteen", "due": "2026-12-21", "turn": "william", "need": "z"}, {"id": "t4", "name": "Fake day fifteen", "due": "2026-12-22", "turn": "william", "need": "z"}]
    put(os.path.join(ws, "cred_tie.json"), {"rows": tie}); put(os.path.join(ws, "neon_tie.json"), dict(NEON, payer_stuck=[["FAKE5", "300", "WARNING"]]))
    o = os.path.join(tmp, "out_cred_tie"); c2, l2, e2 = build(repo, ws, o, "--no-neon", "--cred-rows", os.path.join(ws, "cred_tie.json")); printed += [l2, e2]; n4 = docs(o)["cred"]
    o = os.path.join(tmp, "out_cred_tie2"); c3, l3, e3 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon_tie.json"), "--cred-rows", os.path.join(ws, "cred_tie.json")); printed += [l3, e3]; n5 = docs(o)["cred"]
    check("7f. the same deadline twice: the most dollars blocked goes first; with no dollars on record (the database not asked) the title decides, so the pick never flips between two calls; "
          "day 14 still counts as within 14 days, day 15 does not",
          (c2, c3) == (0, 0) and (n4["next"]["title"], n4["next"]["usd_blocked"], n4["next"]["why"]) == ("Fake tie A", None, "Due in 2 days (12/9/2026). Claude's turn.")
          and n4["counts"] == {"overdue": 0, "due_14": 3, "open": 4} and n4["next"]["next_step"] == md.NEXT_STEP_BOARD
          and (n5["next"]["title"], n5["next"]["usd_blocked"], n5["next"]["why"]) == ("Fake tie B", 300.0, "Due in 2 days (12/9/2026). $300 billed and unpaid for 45 days or more. Claude's turn."), (n4, n5))
    r2 = copy_world(tmp, "nomap"); os.unlink(os.path.join(r2, "scripts", "helpers", "run_alerts.py")); o = os.path.join(tmp, "out_cred_nomap"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]
    n6 = docs(o)["cred"]; f6 = get(os.path.join(o, "summary.json"))["headline"]["facts"]["cred"]
    put(os.path.join(tmp, "oddmap", "scripts", "helpers", "run_alerts.py"), "import os\nCARD_FOR = dict(FAKE1=os.sep)\n")
    check("7g. without the card map (the helper missing, or its table not a plain one) the task is still picked by its deadline; dollars then reach only a card that carries the payer code itself",
          c2 == 0 and (n6["next"]["title"], n6["next"]["usd_blocked"], n6["next"]["why"], n6["next"]["next_step"])
          == ("Fake Payer B revalidation", None, "Overdue by 7 days (due 11/30/2026). William's turn.", md.NEXT_STEP_BOARD)
          and (f6["card_map"], f6["cards_with_dollars"], f6["codes_without_card"]) == (0, 1, 4) and md.card_map(os.path.join(tmp, "oddmap")) == {}, (n6, f6))

    # ---- 8. no patient data anywhere ---------------------------------------------------------------------------------------------------
    outs = [os.path.join(tmp, d) for d in os.listdir(tmp) if d.startswith("out")]
    text = "\n".join(all_text(o) for o in outs); leaks = sorted({s for s in SECRETS if s in text or any(s in p for p in printed)})
    check("8a. the planted name, birth date, Medicare number, member id, chart and visit numbers are in NO output file of any call above (%d folders) and in no printed line" % len(outs),
          len(outs) >= 14 and not leaks and PLANT not in text, leaks)
    check("8b. every note in status.notes is one of the fixed sentences; no document carries a text that looks like patient data",
          all(n in md.NOTES.values() for o in outs for n in (docs(o).get("status") or {}).get("notes", [])) and not any(md.unsafe_text(d) for o in outs for d in docs(o).values()))
    check("8c. the test for patient-like text is the Monday scorecard's own, pattern for pattern, and the planted text trips it",
          md.VOCAB == wsc.VOCAB and [r.pattern for r in md.PATIENT_LIKE] == [r.pattern for r in wsc.PATIENT_LIKE] and md.LASTFIRST.pattern == wsc.LASTFIRST.pattern
          and all(md.patient_like(s) == wsc.patient_like(s) for s in (PLANT, NAME_S, "born " + DOB_S, MBI_S, "chart " + CHART_S, "CAQH, PECOS and NPI", "Fake Payer B revalidation", ""))
          and md.patient_like(PLANT) and md.patient_like(NAME_S) and not md.patient_like("Fake Payer B revalidation"))
    check("8d. amounts and turns are read as the board reads them (board_apply.py), and the refusal test is the scorecard's",
          all(md.amount_of(v) == ba.amount_of(v) for v in (0, 12, 12.5, "80.50", "$1,250.50", "x", None, True, float("nan"), "-3", " 7 "))
          and all(md.inside_checkout(p) == wsc.inside_checkout(p) for p in (repo, os.path.join(repo, "a", "b"), tmp, ws, os.path.join(ws, "outbox"))))

    # ---- 9. refusals, usage errors, soft failures --------------------------------------------------------------------------------------
    inside = os.path.join(repo, "outbox", "dash"); c2, l2, e2 = full(repo, ws, inside)
    link = os.path.join(tmp, "link_into_clone"); os.symlink(os.path.join(repo, "reports"), link); c3, l3, e3 = full(repo, ws, os.path.join(link, "dash"))
    check("9a. an output folder inside a git checkout is REFUSED - exit 2, one clear line, nothing written - also when a link leads into the checkout",
          (c2, c3) == (2, 2) and l2.startswith("main_dashboard: REFUSED - ") and "inside a git checkout" in l2 and l2.count("\n") == 1 and l3.startswith("main_dashboard: REFUSED - ")
          and not os.path.exists(inside) and not os.path.exists(os.path.join(repo, "reports", "dash")), (c2, l2, c3, l3))
    usage = [run("build"), run("build", "--run", "12/07/2026"), run("build", "--run", STAMP, "--now", "yesterday"), run("build", "--run", STAMP, "--no-neon", "--neon-json", "x"),
             run("build", "--run", STAMP, "--routine", "nightly"), run(), run("build", "--run", STAMP, "--url", "ftp://fake"), run("build", "--run", STAMP, "--neon-json", os.path.join(tmp, "missing.json")),
             run("build", "--run", "20261340T0639Z")]
    check("9b. a usage error exits 2 with ONE line that starts 'main_dashboard: usage error' (no stamp, a bad stamp or time, both database switches, an unknown routine, no command, a bad link, a missing answers file)",
          all(c == 2 and l.startswith("main_dashboard: usage error - ") and l.count("\n") == 1 for c, l, _e in usage), [(c, l) for c, l, _e in usage])
    c2, l2, e2 = run("build", "--run", "2026-12-07T0639Z", "--repo", repo, "--ws", ws, "--no-neon", "--now", NOW_S)
    dflt = os.path.join(ws, "outbox", "main_dashboard", STAMP)
    check("9c. the default output folder is <workspace>/outbox/main_dashboard/<run stamp>/ and a stamp with dashes names the same documents",
          c2 == 0 and os.path.isfile(os.path.join(dflt, "writes_1.json")) and os.path.isfile(os.path.join(dflt, "docs", "status", STAMP + ".json")) and dflt in l2, (c2, l2))

    def broken(name, change, *extra):
        r3 = copy_world(tmp, "soft_" + name); change(r3); o3 = os.path.join(tmp, "out_soft_" + name); c3, l3, e3 = full(r3, ws, o3, *extra)
        printed.extend([l3, e3]); return c3, l3, docs(o3)
    regdir = lambda r: os.path.join(r, "practices", "ehpa", "registers")
    def no_feed(r):
        for f in os.listdir(regdir(r)):
            if f.startswith("feed_recon_"): os.unlink(os.path.join(regdir(r), f))
    soft = {
        "feed": broken("feed", no_feed), "reports": broken("reports", lambda r: shutil.rmtree(os.path.join(r, "reports", "button"))),
        "cascade": broken("cascade", lambda r: shutil.rmtree(os.path.join(regdir(r), "cascade_runs"))),
        "cats": broken("cats", lambda r: os.unlink(os.path.join(r, "boards", "templates", "irb_categories.json"))),
        "skip": broken("skip", lambda r: put(os.path.join(r, "practices", "ehpa", "dashboard_skip.json"), "{ broken")),
        "ingest": broken("ingest", lambda r: [put(os.path.join(regdir(r), "claimocity_ingest.json"), "not json"), put(os.path.join(regdir(r), "practice_db_written.jsonl"), "\x00\x01 not json"),
                                              put(os.path.join(regdir(r), "feed_recon_20261206T1239Z.json"), "[1, 2"), put(os.path.join(regdir(r), "practice_db_copies.json"), "[]"),
                                              put(os.path.join(regdir(r), "board_turn_2026-12-07T0039Z.json"), "{"), put(os.path.join(r, "reports", "button", "outstanding_latest.json"), "null")]),
        "all": broken("all", lambda r: [shutil.rmtree(os.path.join(r, "practices", "ehpa", "registers")), shutil.rmtree(os.path.join(r, "reports"))]),
    }
    ok_exit = all(v[0] == 0 and v[1].startswith("main_dashboard: ") and v[1].count("\n") == 1 and "status" in v[2] for v in soft.values())
    notes = {k: v[2]["status"]["notes"] for k, v in soft.items()}
    check("9d. each input removed or broken in turn: exit 0, one line, status still written", ok_exit, {k: (v[0], v[1]) for k, v in soft.items()})
    sf = soft["feed"][2]
    check("9e. no feed registers: the census arrays are null with a fixed note, the cascade and the columns are untouched, the feed block falls back to the ingest register and the feed monitor",
          md.NOTES["series_feed"] in notes["feed"] and all(v is None for k in ("pulled", "pulled_not", "dos", "dos_hosp", "dos_not") for v in sf["series"]["days"][k])
          and sf["series"]["days"]["casc_checked"][-3:] == [0, None, None] and [sf["status"]["columns"][k] for k in md.COLS] == [0, 1, 2, 4]
          and sf["status"]["feed"]["newest_file"] == "20261206" and sf["status"]["feed"]["newest_dos"] == "2026-12-05" and sf["status"]["feed"]["last_ingest_at"] is None
          and sorted(sf) == sorted(md.COLLECTIONS) and sf["amd"]["efficiency"] is None and sf["amd"]["financial"]["rows"][4]["cur"] is None, (notes["feed"], sf["status"]["feed"]))
    sr = soft["reports"][2]
    check("9f. no run reports: the four columns are null with a fixed note and empty lists, the columns run and the Billing Button are left out of the processes, the other sections are written",
          md.NOTES["columns"] in notes["reports"] and [sr["status"]["columns"][k] for k in md.COLS] == [None] * 4 and sr["status"]["columns"]["lines"] == [] and sr["status"]["columns"]["trend"]["at"] == []
          and [p["key"] for p in sr["status"]["processes"]] == ["cascade", "feed", "db_copy", "facesheets", "scorecard"] and sorted(sr) == sorted(md.COLLECTIONS)
          and sr["series"]["days"]["pulled"] == days["pulled"] and sr["amd"]["submissions"]["posted"] is None, (notes["reports"], sr["status"]["columns"]))
    sc = soft["cascade"][2]
    check("9g. no cascade registers: the cascade arrays are null with a fixed note, the cascade is left out of the processes, the census arrays are unchanged",
          md.NOTES["series_cascade"] in notes["cascade"] and all(v is None for v in sc["series"]["days"]["casc_checked"]) and sc["series"]["days"]["dos"] == days["dos"]
          and "cascade" not in [p["key"] for p in sc["status"]["processes"]], notes["cascade"])
    check("9h. no category file: the lists are skipped with a fixed note, named in the line; a broken skip file: the credentialing task is skipped the same way; the other four documents are written",
          md.NOTES["lists_map"] in notes["cats"] and sorted(soft["cats"][2]) == ["amd", "cred", "series", "status"] and "skipped lists (could not be built)" in soft["cats"][1]
          and md.NOTES["cred_skip"] in notes["skip"] and sorted(soft["skip"][2]) == ["amd", "lists", "series", "status"] and "skipped cred (could not be built)" in soft["skip"][1], (soft["cats"][1], soft["skip"][1]))
    si = soft["ingest"][2]
    check("9i. broken registers (not JSON, or the wrong shape) are skipped one by one: the broken batch drops out, the other batches still count, the processes without a record are left out",
          si["series"]["days"]["pulled"][at(si["series"]["days"], "2026-12-06")] == 0 and si["series"]["days"]["pulled"][at(si["series"]["days"], "2026-12-02")] == 2
          and si["status"]["feed"]["newest_file"] == "20261206" and si["status"]["feed"]["last_check_at"] is None
          and [p["key"] for p in si["status"]["processes"]] == ["columns", "cascade", "facesheets", "scorecard", "button"]
          and {p["key"]: p for p in si["status"]["processes"]}["facesheets"]["last_at"] == "2026-12-05T01:02:00Z" and si["amd"]["financial"]["rows"][1]["cur"] == 1100.0, (si["status"]["feed"], si["status"]["processes"]))
    sa = soft["all"][2]
    check("9j. nothing to read at all: still exit 0 - status with its links, targets and notes; lists and the credentialing task from what the run handed over; the series skipped by name",
          sorted(sa) == ["amd", "cred", "lists", "status"] and "skipped series (could not be built)" in soft["all"][1] and len(sa["status"]["pages"]) == 14 and sa["status"]["targets"]["column_max"] == 20
          and {md.NOTES["feed"], md.NOTES["columns"], md.NOTES["series_feed"], md.NOTES["series_cascade"], md.NOTES["amd_part"]} <= set(notes["all"])
          and [p["key"] for p in sa["status"]["processes"]] == ["scorecard"] and sa["amd"]["efficiency"] is None and sa["amd"]["submissions"]["claims"] == 150, (soft["all"][1], notes["all"]))
    keep = md.read_inputs; md.read_inputs = lambda c: 1 / 0
    try: c2, l2, e2 = full(repo, ws, os.path.join(tmp, "out_crash"))
    finally: md.read_inputs = keep
    check("9k. even a fault in the step itself never reaches the run: exit 0 and one line 'nothing written'", c2 == 0 and l2.startswith("main_dashboard: nothing written (") and l2.count("\n") == 1, (c2, l2))

    # ---- 10. the database switches, change detection, determinism, the writes file -----------------------------------------------------
    o = os.path.join(tmp, "out_noneon"); c2, l2, e2 = build(repo, ws, o, "--no-neon", "--board-items", os.path.join(ws, "board_read"), "--cred-rows", os.path.join(ws, "cred_board_rows.json")); d2 = docs(o)
    s2 = get(os.path.join(o, "summary.json")); printed += [l2, e2]
    check("10a. --no-neon: no question is asked; the series keep their census and cascade numbers with null submissions, the scorecard is left out, the claim submissions are empty, a fixed note says why",
          c2 == 0 and sorted(d2) == sorted(md.COLLECTIONS) and all(v is None for v in d2["series"]["days"]["sub_n"] + d2["series"]["days"]["sub_usd"]) and d2["series"]["days"]["pulled"] == days["pulled"]
          and d2["amd"]["submissions"] is None and d2["amd"]["financial"] == fin and "scorecard" not in [p["key"] for p in d2["status"]["processes"]]
          and md.NOTES["neon_unused"] in d2["status"]["notes"] and s2["neon"] == {"state": "off", "reads": {k: "not asked" for k in md.SQL}} and d2["lists"] == li, (l2, s2["neon"]))
    o = os.path.join(tmp, "out_nosource"); c2, l2, e2 = build(repo, ws, o, "--no-neon"); printed += [l2, e2]
    check("10b. --no-neon with nothing handed over: lists and the credentialing task are skipped as 'no source', named in the line and in status.notes; three documents are written",
          c2 == 0 and l2.startswith("main_dashboard: 3 document(s) [status, series, amd] -> ") and "skipped lists (no source), cred (no source)" in l2
          and {md.NOTES["lists_none"], md.NOTES["cred_none"]} <= set(docs(o)["status"]["notes"]), l2)

    def stored_from(folder, when=None):
        rows = []
        for k in ("series", "lists", "amd", "cred"):
            b = get(os.path.join(folder, "docs", k, STAMP + ".json"))
            if when: b["at"] = when
            rows.append([k, json.dumps(b)])
        return rows

    def answers(name, stored):
        p = os.path.join(ws, name); put(p, dict(NEON, stored=stored)); return p
    later = "2026-12-07T07:39:00Z"; args2 = ("--board-items", os.path.join(ws, "board_read"), "--cred-rows", os.path.join(ws, "cred_board_rows.json"))
    o = os.path.join(tmp, "out_same"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    check("10c. change detection: an hour later with nothing changed only status is written; the line names the four unchanged documents and no stale file is left",
          c2 == 0 and l2.startswith("main_dashboard: 1 document(s) [status] -> ") and "skipped series (unchanged), lists (unchanged), amd (unchanged), cred (unchanged)" in l2
          and sorted(os.listdir(os.path.join(o, "docs"))) == ["status"] and [e["collection"] for e in get(os.path.join(o, "writes_1.json"))] == ["status"], l2)
    r2 = copy_world(tmp, "changed")
    put(os.path.join(r2, "practices", "ehpa", "registers", "cascade_runs", "2026-12-07T0535Z.json"), {"at": "2026-12-07T05:35:00Z", "date": "2026-12-07", "checked": 17, "changed": 0, "dollars": 0, "finished": "2026-12-07T06:20:00Z"})
    o = os.path.join(tmp, "out_changed"); c2, l2, e2 = build(r2, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    check("10d. one new cascade night: the series are written again (tonight's bar is 17 / 0 / 0), the three unchanged documents are not",
          c2 == 0 and l2.startswith("main_dashboard: 2 document(s) [status, series] -> ") and "skipped lists (unchanged), amd (unchanged), cred (unchanged)" in l2
          and docs(o, "20261207T0739Z")["series"]["days"]["casc_checked"][-1] == 17, l2)
    o = os.path.join(tmp, "out_old"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_old.json", stored_from(out1, "2026-12-06T06:00:00Z")), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    o2 = os.path.join(tmp, "out_force"); c3, l3, e3 = build(repo, ws, o2, "--neon-json", answers("neon_same.json", stored_from(out1)), "--force-all", *args2, stamp="20261207T0739Z", now=later); printed += [l3, e3]
    check("10e. a stored copy older than 24 hours is written again even when nothing changed, and --force-all writes everything",
          c2 == 0 and c3 == 0 and l2.startswith("main_dashboard: 5 document(s)") and l3.startswith("main_dashboard: 5 document(s)") and "skipped" not in l2 + l3, (l2, l3))
    o = os.path.join(tmp, "out_back"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), stamp="20261207T0739Z", now=later); printed += [l2, e2]
    check("10e2. never back in time: a call with no board read of its own would take the database's older daily copy - the stored lists (built from a newer read) and the stored credentialing task "
          "(built today from the cascade's own rows) are left alone, and the line says why",
          c2 == 0 and l2.startswith("main_dashboard: 1 document(s) [status] -> ") and "skipped series (unchanged), lists (stored copy is newer), amd (unchanged), cred (stored copy is newer)" in l2
          and sorted(os.listdir(os.path.join(o, "docs"))) == ["status"], l2)
    older = [[k, json.dumps(dict(json.loads(b), as_of="2026-12-05T00:00:00Z"))] if k == "lists" else [k, b] for k, b in stored_from(out1)]
    put(os.path.join(ws, "neon_fwd.json"), dict(NEON, stored=older, cred_cards=[[r[0], r[1], r[2], r[3], "2026-12-07 07:00:00+00"] for r in NEON["cred_cards"]]))
    o = os.path.join(tmp, "out_fwd"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon_fwd.json"), stamp="20261207T0739Z", now=later); printed += [l2, e2]; d2 = docs(o, "20261207T0739Z")
    check("10e3. ... and forward it goes: a database copy NEWER than what the stored document was built from is used and written",
          c2 == 0 and l2.startswith("main_dashboard: 3 document(s) [status, lists, cred] -> ") and "skipped series (unchanged), amd (unchanged)" in l2
          and d2["lists"]["as_of"] == "2026-12-06T08:30:00Z" and d2["cred"]["next"]["title"] == "Fake Neon card one", l2)
    o = os.path.join(tmp, "out_dayroll"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), stamp="20261208T0600Z", now="2026-12-08T06:00:00Z"); printed += [l2, e2]
    d2 = docs(o, "20261208T0600Z")
    check("10e4. the credentialing task counts days, so a stored one from YESTERDAY (Eastern) is rebuilt from the database copy all the same; the lists still never go back",
          c2 == 0 and l2.startswith("main_dashboard: 4 document(s) [status, series, amd, cred] -> ") and "skipped lists (stored copy is newer)" in l2
          and d2["cred"]["next"]["why"] == "Due in 2 days (12/10/2026). Claude's turn." and d2["series"]["days"]["d"][-1] == "2026-12-08", l2)
    put(os.path.join(ws, "neon_bad.json"), dict(NEON, stored="not a row list")); o = os.path.join(tmp, "out_neon_bad")
    c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon_bad.json"), *args2); s2 = get(os.path.join(o, "summary.json")); d2 = docs(o); printed += [l2, e2]
    check("10f. ONE failed database question turns the database off for the whole call: nothing else is asked, everything that needs no database is still written (when in doubt, write), a fixed note says so",
          c2 == 0 and s2["neon"]["state"] == "failed" and s2["neon"]["reads"] == dict({k: "not asked" for k in md.SQL}, stored="failed") and sorted(d2) == sorted(md.COLLECTIONS)
          and md.NOTES["neon_off"] in d2["status"]["notes"] and d2["amd"]["submissions"] is None and d2["lists"] == li, (l2, s2["neon"]))
    log = os.path.join(tmp, "tool_calls.log"); fake = os.path.join(tmp, "fake_neon_tool.py")
    put(fake, "import json, sys\nopen(%r, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\nsys.stderr.write('postgres://fake-user:fake-word@fake-host/db')\nsys.exit(1)\n" % log)
    keep = md.Neon.TOOL; md.Neon.TOOL = fake
    try: c2, l2, e2 = build(repo, ws, os.path.join(tmp, "out_tool_down"), *args2)
    finally: md.Neon.TOOL = keep
    calls = [json.loads(x) for x in open(log, encoding="utf-8").read().splitlines()]; printed += [l2, e2]
    check("10g. the real route: tools/db/neon_db.py is run with 'sql' and ONE read-only statement; when it fails it is asked ONCE, its own words are never printed, the call still exits 0 with five documents",
          c2 == 0 and len(calls) == 1 and calls[0][0] == "sql" and calls[0][1] == md.SQL["stored"] and calls[0][2:] == ["--repo", repo, "--ws", ws] and "fake-word" not in l2 + e2
          and l2.startswith("main_dashboard: 5 document(s)") and md.Neon.TOOL == os.path.join(ROOT, "tools", "db", "neon_db.py"), (c2, l2, e2, calls))
    put(fake, "import json, sys\nq = sys.argv[2]\nrows = json.load(open(%r))\nname = [k for k, v in %r.items() if q.split(' where ')[0] == v.split(' where ')[0]][0]\nprint(json.dumps(rows[name]))\n"
        % (os.path.join(ws, "neon.json"), dict(md.SQL)))
    md.Neon.TOOL = fake
    try: c2, l2, e2 = build(repo, ws, os.path.join(tmp, "out_tool_up"), *args2)
    finally: md.Neon.TOOL = keep
    printed += [l2, e2]
    check("10h. answered through the tool, the documents are the same as with the canned answers", c2 == 0 and docs(os.path.join(tmp, "out_tool_up")) == D, (c2, l2, e2))
    oa, ob = os.path.join(tmp, "out_det_a"), os.path.join(tmp, "out_det_b"); full(repo, ws, oa); full(repo, ws, ob); full(repo, ws, oa)
    same = all(open(os.path.join(oa, "docs", k, STAMP + ".json"), "rb").read() == open(os.path.join(ob, "docs", k, STAMP + ".json"), "rb").read() == open(os.path.join(out1, "docs", k, STAMP + ".json"), "rb").read()
               for k in md.COLLECTIONS)
    raw = open(os.path.join(out1, "docs", "status", STAMP + ".json"), encoding="utf-8").read()
    check("10i. the same inputs and the same --now give byte-identical documents, in another folder and on a second call into the same folder; a document is compact JSON with sorted keys",
          same and raw == json.dumps(json.loads(raw), sort_keys=True, separators=(",", ":")) and get(os.path.join(oa, "summary.json"))["written"] == list(md.COLLECTIONS), same)
    w = get(os.path.join(out1, "writes_1.json"))
    check("10j. writes_1.json is a JSON array in the order status, series, lists, amd, cred; each entry has exactly the four keys op, collection, doc_id, file_path, the op is 'set', the id is the run stamp, "
          "the path is absolute and the file exists and is the document",
          isinstance(w, list) and [e["collection"] for e in w] == list(md.COLLECTIONS) and all(sorted(e) == FOUR_KEYS and e["op"] == "set" and e["doc_id"] == STAMP and os.path.isabs(e["file_path"])
          and os.path.isfile(e["file_path"]) and get(e["file_path"]) == D[e["collection"]] for e in w) and line.split(" -> ")[1].split(" ; ")[0] == os.path.join(out1, "writes_1.json"), w)
    layout = sorted(os.path.relpath(os.path.join(r, f), os.path.join(out1, "docs")) for r, _d, fs in os.walk(os.path.join(out1, "docs")) for f in fs)
    check("10k. the documents lie as <out>/docs/<collection>/<run stamp>.json - what neon_db.py load-docs reads - and summary.json names the load command, what was written and why",
          layout == sorted("%s/%s.json" % (k, STAMP) for k in md.COLLECTIONS) and summ["written"] == list(md.COLLECTIONS) and summ["skipped"] == {} and summ["neon"]["state"] == "on"
          and summ["neon_copy"] == "python3 tools/db/neon_db.py load-docs --src %s --source main_dashboard" % os.path.join(out1, "docs") and summ["headline"]["columns"]["exclusions"] == 4
          and summ["headline"]["facts"]["written_because"] == {k: "first copy" for k in ("series", "lists", "amd", "cred")}, (layout, summ["written"]))
    c2, l2, e2 = full(repo, ws, os.path.join(tmp, "out_url"), "--url", "https://claude.ai/artifact/FAKEFAKEFAKE"); printed += [l2, e2]
    check("10l. the page's link is one constant (empty until the page is published) that --url overrides; the line and the summary name it",
          md.DASHBOARD_URL == "" and l2.rstrip().endswith(" ; page https://claude.ai/artifact/FAKEFAKEFAKE") and get(os.path.join(tmp, "out_url", "summary.json"))["url"] == "https://claude.ai/artifact/FAKEFAKEFAKE", l2)
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "db", "main_dashboard.py"), "build", "--run", STAMP, "--repo", repo, "--ws", ws, "--out", os.path.join(tmp, "out_cli"), "--now", NOW_S, "--no-neon",
                        "--routine", "cascade", "--cred-rows", os.path.join(ws, "cred_board_rows.json")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    q = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "db", "main_dashboard.py"), "build", "--run", STAMP, "--repo", repo, "--ws", ws, "--out", os.path.join(repo, "x")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    check("10m. as a command: exit 0 and exactly one line on stdout; a refused folder exits 2",
          p.returncode == 0 and p.stdout.decode().count("\n") == 1 and p.stdout.decode().startswith("main_dashboard: 4 document(s) [status, series, amd, cred] -> ") and q.returncode == 2
          and q.stdout.decode().startswith("main_dashboard: REFUSED - "), (p.returncode, p.stdout, p.stderr, q.returncode, q.stdout))

    # ---- 11. what the step is made of --------------------------------------------------------------------------------------------------
    check("11a. after every call above the clone is byte for byte what it was: the step writes nothing into a repository", tree(repo) == before, sorted(set(tree(repo)) ^ set(before)))
    src = open(os.path.join(ROOT, "tools", "db", "main_dashboard.py"), encoding="utf-8").read()
    parsed = ast.parse(src)
    imports = sorted({a.name.split(".")[0] for n in ast.walk(parsed) if isinstance(n, ast.Import) for a in n.names} | {n.module.split(".")[0] for n in ast.walk(parsed) if isinstance(n, ast.ImportFrom) and n.module})
    code_only = "\n".join(ln.split("  #")[0] for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    check("11b. standard library only, no web or mail module, one place that starts another program (the database tool), no connection string read anywhere",
          imports == ["argparse", "ast", "datetime", "glob", "json", "os", "re", "subprocess", "sys", "tempfile", "zoneinfo"] and code_only.count("subprocess.run(") == 1
          and not re.search(r"urllib|http\.client|requests|socket|smtplib|NEON_DATABASE_URL|DATABASE_URL|password", code_only), imports)
    check("11c. every database question is ONE read-only statement neon_db.py's sql accepts (it starts with select, has no semicolon), and the board question fetches no name, note or free text",
          all(re.match(r"^(select|with)\b", q, re.I) and ";" not in q and not re.search(r"\b(insert|update|delete|drop|alter|create|truncate|grant)\b", q, re.I) for q in md.SQL.values())
          and not re.search(r"patient|'dob'|'mbi'|'why'|'text'|insid|amdid", md.SQL["items"]) and md.SQL["items"].count("body->>'need'") == 1 and "substring(body->>'need' from" in md.SQL["items"])
    news = ("tools/db/main_dashboard.py", "tools/selftest/test_main_dashboard.py", "nightly/main_dashboard_step.md", "boards/templates/irb_categories.json", "practices/ehpa/dashboard_skip.json")
    gate = {}
    for rel in news:
        fp = os.path.join(ROOT, rel)
        if not os.path.isfile(fp): gate[rel] = "missing"; continue
        t = open(fp, encoding="utf-8").read(); ext = os.path.splitext(fp)[1]
        if phi_gate.redact(t, {}, code=(ext in phi_gate.CODE_EXT) or None) != t: gate[rel] = "the gate would rewrite it"
        elif phi_gate.check(t): gate[rel] = "the gate finds an id pattern"
        elif phi_gate.warn_names(t, {}): gate[rel] = "the gate warns about a name"
        elif phi_gate.DRIVE_ONLY.search(os.path.basename(fp)) and ext not in phi_gate.CODE_EXT: gate[rel] = "the gate would drop the file"
    check("11d. the five new files pass the repository's privacy gate unchanged (tools/mirror/phi_gate.py): nothing to scrub, no id pattern, no name warning", not gate, gate)
    skipf = get(os.path.join(ROOT, "practices", "ehpa", "dashboard_skip.json"))
    check("11e. the skip file names Florida Community Care with William's reason, and the runbook paragraph names the one command, the one batch call and the Neon copy",
          [x["match"] for x in skipf["cred_skip"]] == ["florida community care"] and all("why" in x for x in skipf["cred_skip"]) and md.load_skips(ROOT) == ["florida community care"]
          and all(s in open(os.path.join(ROOT, "nightly", "main_dashboard_step.md"), encoding="utf-8").read()
                  for s in ("tools/db/main_dashboard.py build --run", "ArtifactData", "batch", "load-docs --src", "--source main_dashboard", "never retry")))
    printed += [x.decode("utf-8", "replace") for x in (p.stdout, p.stderr, q.stdout, q.stderr)]
    outs = [os.path.join(tmp, d) for d in sorted(os.listdir(tmp)) if d.startswith("out")] + [os.path.join(ws, "outbox")]
    text = "\n".join(all_text(o) for o in outs); leaks = sorted({s for s in SECRETS if s in text or any(s in x for x in printed)})
    check("11f. and once more at the very end: the planted patient-like text is in NO output file of ANY call of this test (%d folders, %d printed texts)" % (len(outs), len(printed)),
          len(outs) >= 30 and len(printed) >= 60 and not leaks and "fake line" not in text and PLANT not in text, leaks)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failure(s)" % len(FAILS) if FAILS else "\nall checks passed")
sys.exit(1 if FAILS else 0)
