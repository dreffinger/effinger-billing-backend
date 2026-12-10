#!/usr/bin/env python3
# PLAIN ENGLISH (self-test, 11/25/2026) - proves offline, with invented cards only, that
#   (1) board_apply.py applies a run file by the board page's own rules: of several waiting files the NEWEST one's status / need /
#       why win; William's action after a file was written still wins (measured against `asof`, the time the run read the board);
#       a chat's direct write is respected; notes / checks / api only ever grow, even when a file sends a whole card again; an op
#       that changes nothing changes nothing; an amount typed as text is read as its number;
#   (2) facesheets_needed.py writes the evening 'current face sheets needed' email from exactly the cards that will be on William's
#       turn once the board has applied the run's file - same count, same dollars as the board's "Your turn" tile - and says
#       'none needed today' when there are none;
#   (3) it names what the run must settle first: an answer of William's nobody replied to, a chart the feed sweep says cannot be
#       claimed with no card on his turn, and an ask whose chart has nothing waiting any more;
#   (4) a hand-back is ONE op that sets status 'william', rewrites the need and carries the reply note;
#   (5) the register it writes for the repository holds no name and no birth date;
#   (6) the mirror refuses an older copy of either helper (their version lines are in tools/mirror/mirror.py);
#   (8) the email numbers ITEMS, not cards (12/10/2026): the cards on his turn of one patient with one problem are ONE numbered line -
#       never across another payer, another denial code, another patient or an appeal; the first line still gives the tile's cards
#       and dollars; a number stays with its item from evening to evening and is never used again; the register keeps one row per
#       card and no name; a grouping that does not hold every card exactly once falls back to one item per card;
#   (9) one answer settles an item: `answer` puts his words on every card of the item as HIS note, stamped with the time the board
#       was read - by item number, by card, or from his own note that begins with the word ALL - names every card it does not
#       answer, and `build` keeps each answered card named until a run has replied on it.
#   Run: python3 tools/selftest/test_facesheets_needed.py
import contextlib, io, json, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers"))
import board_apply as ba
import facesheets_needed as fn

FAILS = []
# Every sample LAST,FIRST and the sample birth date are assembled at run time: the privacy gate scrubs every file a mirror commit
# carries, this one included - written out, the names would become [name] and the checks that look for them would prove nothing (11/25/2026).
DOB_S = "01/02/" + "1940"


def lf(last, first):
    return last + "," + first


def check(n, c, detail=None):
    print(("ok   " if c else "FAIL ") + n + ("" if c or detail is None else "  -> %r" % (detail,)))
    (c or FAILS.append(n))


def card(**kw):
    r = {"patient": lf("TESTCARD", "ONE"), "dob": "", "facility": "", "amdid": "", "mbi": "", "need": "old need", "why": "", "amount": 0,
         "status": "claude", "notes": [], "created": "2026-10-01T00:00:00Z", "updated": "2026-10-01T00:00:00Z"}
    r.update(kw); return r


def f(created, ops, **kw):
    d = {"schema": "irb-board-updates/1", "source": "test", "created": created, "ops": ops}
    d.update(kw); return d


NOW = "2026-11-25T03:00:00.000Z"

# ---------- (1) the apply rules
rows = {"x": card(notes=[{"who": "William", "text": "my answer", "at": "2026-11-10T00:00:00Z"}], updated="2026-11-10T00:00:00Z")}
ba.apply_files(rows, [
    ("2026-11-20T00:00:00Z", "a", f("2026-11-20T00:00:00Z", [{"op": "upsert", "id": "x", "set": {}, "append": {"checks": [{"ok": "no", "src": "a", "result": "r", "when": "1"}]}}])),
    ("2026-11-21T00:00:00Z", "b", f("2026-11-21T00:00:00Z", [{"op": "upsert", "id": "x", "set": {"status": "william", "need": "N2"}, "append": {"notes": [{"who": "Claude", "text": "still needed", "at": "2026-11-21T00:00:00Z"}]}}])),
    ("2026-11-22T00:00:00Z", "c", f("2026-11-22T00:00:00Z", [{"op": "upsert", "id": "x", "set": {"why": "because c"}}])),
], NOW)
check("1. of three waiting files the later one hands the card back and the newest one's why lands",
      rows["x"]["status"] == "william" and rows["x"]["need"] == "N2" and rows["x"]["why"] == "because c", rows["x"])
check("1. every file's checks and notes landed", len(rows["x"]["checks"]) == 1 and len(rows["x"]["notes"]) == 2)
check("1. the card carries the state time of the newest file and the page's own stamp", rows["x"]["stateAt"] == "2026-11-22T00:00:00Z" and rows["x"]["syncAt"] == rows["x"]["updated"] == NOW, rows["x"])

ans = lambda: card(status="claude", need="his answer is here", notes=[{"who": "William", "text": "answer", "at": "2026-11-24T12:00:00Z"}], updated="2026-11-24T12:00:00Z")
rows = {"y": ans(), "z": ans(), "v": ans()}
ba.apply_file(rows, f("2026-11-24T11:00:00Z", [{"op": "upsert", "id": "y", "set": {"status": "william", "need": "old ask"}, "append": {"notes": [{"who": "Claude", "text": "late note", "at": "2026-11-24T11:00:00Z"}]}}]), NOW)
ba.apply_file(rows, f("2026-11-24T13:00:00Z", [{"op": "upsert", "id": "z", "set": {"status": "william", "need": "asked before he answered"}}], asof="2026-11-24T11:00:00Z"), NOW)
ba.apply_file(rows, f("2026-11-24T15:00:00Z", [{"op": "upsert", "id": "v", "set": {"status": "william", "need": "body time later than the upload"}}]), NOW, drive_created="2026-11-24T11:30:00Z")
check("1. a file written before his answer does not take the card back, but its note lands",
      rows["y"]["status"] == "claude" and rows["y"]["need"] == "his answer is here" and any(n["text"] == "late note" for n in rows["y"]["notes"]), rows["y"])
check("1. a file uploaded after his answer but READ before it (asof) does not take the card back", rows["z"]["status"] == "claude", rows["z"]["status"])
check("1. a body time later than the real upload is not trusted over the upload time", rows["v"]["status"] == "claude", rows["v"]["status"])

whole = {"patient": lf("WHOLECARD", "TWO"), "amdid": "1234567", "status": "william", "need": "number needed",
         "notes": [{"who": "Claude", "text": "created by the run", "at": "2026-11-24T06:00:00Z"}],
         "checks": [{"ok": "human", "src": "William", "result": "number", "when": "1/1"}]}
rows = {"w": card(patient=lf("WHOLECARD", "TWO"), amdid="1234567", status="claude", need="number needed", updated="2026-11-24T07:00:00Z",
                  notes=[{"who": "Claude", "text": "created by the run", "at": "2026-11-24T06:00:00Z"}, {"who": "William", "text": "HIS ANSWER", "at": "2026-11-24T07:00:00Z"}],
                  checks=[{"ok": "human", "src": "William", "result": "number", "when": "1/1"}, {"ok": "ok", "src": "later run", "result": "kept", "when": "1/2"}]),
        "r": card(patient=lf("REPLACEDCARD", "THREE"), notes=[{"who": "Claude", "text": "old", "at": "2026-11-01T00:00:00Z"}, {"who": "William", "text": "HIS OLD WORD", "at": "2026-11-02T00:00:00Z"}], updated="2026-11-02T00:00:00Z")}
r1 = ba.apply_file(rows, f("2026-11-24T06:00:00Z", [{"op": "upsert", "id": "w", "set": whole}]), NOW)
ba.apply_file(rows, f("2026-11-24T08:00:00Z", [{"op": "replace", "id": "r", "data": {"patient": lf("REPLACEDCARD", "THREE"), "status": "claude", "need": "rewritten", "notes": [{"who": "Claude", "text": "new", "at": "2026-11-24T08:00:00Z"}]}}]), NOW)
check("1. a whole card sent again cannot wipe his answer or a later check, and doubles nothing",
      [n["text"] for n in rows["w"]["notes"]] == ["created by the run", "HIS ANSWER"] and len(rows["w"]["checks"]) == 2 and rows["w"]["status"] == "claude", rows["w"])
check("1. an op that changes nothing is counted as kept or held back, never as a change", r1["ops"] - r1["stale"] == 0 and rows["w"]["updated"] == "2026-11-24T07:00:00Z", r1)
check("1. a replace keeps William's own notes", rows["r"]["need"] == "rewritten" and [n["text"] for n in rows["r"]["notes"]] == ["HIS OLD WORD", "new"], rows["r"]["notes"])

rows = {"d": card(status="done", need="closed by a chat", stateAt="2026-11-01T00:00:00Z", syncAt="2026-11-01T00:00:00Z", updated="2026-11-24T10:00:00Z"),
        "e": card(status="claude", stateAt="2026-11-01T00:00:00Z", syncAt="2026-11-01T00:00:00Z", updated="2026-11-24T10:00:00Z")}
ba.apply_file(rows, f("2026-11-24T09:00:00Z", [{"op": "upsert", "id": "d", "set": {"status": "william", "need": "written before the chat closed it"}}]), NOW)
ba.apply_file(rows, f("2026-11-24T11:00:00Z", [{"op": "upsert", "id": "e", "set": {"status": "william", "need": "newer than the chat write"}}]), NOW)
check("1. a card a chat closed after the file was written stays closed; a newer file applies", rows["d"]["status"] == "done" and rows["e"]["status"] == "william", (rows["d"]["status"], rows["e"]["status"]))
check("1. amounts typed as text are read as their number", [ba.amount_of(v) for v in (100, "$315.00", "$0 open (visit 19456964 settled)", "", "1,250.50", None)] == [100.0, 315.0, 0.0, 0.0, 1250.5, 0.0])
check("1. times compare by the clock, not by their spelling", ba.tms("2026-11-19T09:35:00Z") > ba.tms("2026-11-19T09:34:59.999Z") and ba.tms("2026-11-19T04:35:00-05:00") == ba.tms("2026-11-19T09:35:00Z"))

# ---------- (2) + (3) the email and the checks
board = {
    "alpha-17470001": card(patient=lf("ALPHATEST", "ANN"), dob=DOB_S, amdid="17470001", facility="HCA TEST HOSPITAL", status="william", amount=421,
                           need="HCA FACESHEET OR CARD NEEDED ($421): no plan anywhere. More detail here."),
    "bravo-17470002": card(patient=lf("BRAVOTEST", "BOB"), amdid="17470002", status="william", amount="$315.00", need="CONFIRM OR VOID: $315 written off after the date of death."),
    "charlie-17470003": card(patient=lf("CHARLIETEST", "CY"), amdid="17470003", status="claude", amount=639, need="CHP member number needed",
                             notes=[{"who": "Claude", "text": "asked", "at": "2026-11-12T00:00:00Z"}, {"who": "William", "text": "same number as before", "at": "2026-11-19T07:39:00Z"}], updated="2026-11-19T07:39:00Z"),
    "delta-17470004": card(patient=lf("DELTATEST", "DEE"), amdid="17470004", status="claude", amount=100, need="watching",
                           notes=[{"who": "William", "text": "an answer nobody replied to", "at": "2026-10-11T03:20:00Z"}], updated="2026-10-11T03:20:00Z"),
    "echo-17470005": card(patient=lf("ECHOTEST", "ED"), amdid="17470005", status="william", amount=901, need="FACESHEET OR CARD NEEDED ($901): five hospital visits."),
    "foxtrot-done": card(patient=lf("FOXTROTTEST", "FAY"), amdid="17470006", status="done", amount=50, need="done"),
}
run_file = f("2026-11-25T00:50:00Z", [fn.handback_op("charlie-17470003", "CHP MEMBER NUMBER NEEDED ($639): CHP will not answer to the Medicare number.",
                                                     "The number you gave is the one already on the chart; CHP refuses it. Still needed: the CHP member number.", amount=639, at="2026-11-25T00:50:00Z")],
             asof="2026-11-25T00:40:00Z")
sweep = {"visits": [{"visit": "vst1", "chart": "pat17470001", "state": "EMPTY insurance order", "next": "for William: the chart has 0 open medical plans now", "save": None},
                    {"visit": "vst2", "chart": "pat17470009", "state": "EMPTY insurance order", "next": "the owner's approved file", "save": "for William: Medicare names another primary payer"},
                    {"visit": "vst3", "chart": "pat17470010", "state": "EMPTY insurance order", "next": "waits for the clinician move", "save": "a chat session"}]}
outstanding = {"rows": [{"patientid": 17470003, "insbalance": 639.0, "visitid": 1}]}
r = fn.build(board, run_file, sweep=sweep, outstanding=outstanding, stamp="2026-11-25T0040Z", when="7:39 PM ET 11/24", now=NOW)
email = r["email"]
check("2. the email counts the cards that will be on his turn after the file is applied (3 already there + 1 handed back)", r["register"]["your_turn"] == 4, r["register"]["your_turn"])
check("2. its dollars are the same cards' dollars, text amounts included", r["register"]["dollars"] == 421 + 315 + 639 + 901, r["register"]["dollars"])
check("2. the email says so in its first line", "4 cards on your turn, $2,276 waiting" in email.split("\n")[0], email.split("\n")[0])
check("2. face sheets first, decisions after", email.index("FACE SHEET / CARD / NUMBER NEEDED (3, $1,961)") < email.index("DECISIONS WAITING ON YOU (1, $315)"), email)
check("2. each line carries the patient, the chart and the one thing needed", lf("ALPHATEST", "ANN") + " - DOB " + DOB_S + " - chart 17470001 - HCA TEST HOSPITAL - HCA FACESHEET OR CARD NEEDED ($421): no plan anywhere. - $421" in email, email)
check("2. the card this run handed back is marked new and carries the rewritten need", lf("CHARLIETEST", "CY") + " - chart 17470003 - CHP MEMBER NUMBER NEEDED ($639): CHP will not answer to the Medicare number. - $639  [new on your turn]" in email, email)
check("2. a card on Claude's turn or done is not in the email", "DELTATEST" not in email and "FOXTROTTEST" not in email)
check("2. the board read is not changed by building", board["charlie-17470003"]["status"] == "claude")
check("3. an answer of William's nobody replied to is named", [x["card"] for x in r["checks"]["unanswered"]] == ["delta-17470004"], r["checks"]["unanswered"])
check("3. a chart the sweep says cannot be claimed, with no card on his turn, is named - the clinician-move one is not his",
      [x["chart"] for x in r["checks"]["sweep_missing"]] == ["17470009"], r["checks"]["sweep_missing"])
check("3. an ask whose chart has nothing waiting any more is named (already billed)", [x["card"] for x in r["checks"]["nothing_waiting"]] == ["echo-17470005"], r["checks"]["nothing_waiting"])
r0 = fn.build({"foxtrot-done": board["foxtrot-done"]}, f("2026-11-25T00:50:00Z", []), stamp="s", now=NOW)
check("2. nothing on his turn -> 'none needed today'", "none needed today" in r0["email"] and r0["register"]["your_turn"] == 0, r0["email"])

# ---------- (4) the hand-back op, and the command line end to end
op = run_file["ops"][0]
check("4. a hand-back is ONE op: status william + the need + the reply note", op["set"]["status"] == "william" and op["set"]["need"].startswith("CHP MEMBER NUMBER NEEDED") and op["append"]["notes"][0]["who"] == "Claude" and "updated" not in op["set"], op)
try:
    fn.handback_op("x", "need", ""); check("4. a hand-back without a reply note is refused", False)
except ValueError:
    check("4. a hand-back without a reply note is refused", True)
with tempfile.TemporaryDirectory() as d:
    items = os.path.join(d, "items"); os.makedirs(items)
    for k, v in board.items():
        json.dump(v, open(os.path.join(items, k + ".json"), "w"))
    bf = os.path.join(d, "outbox", "board_updates_T.json")
    py = [sys.executable, os.path.join(ROOT, "scripts", "helpers", "facesheets_needed.py")]
    p1 = subprocess.run(py + ["handback", "--file", bf, "--card", "charlie-17470003", "--need", "CHP MEMBER NUMBER NEEDED ($639): still needed.", "--note", "Still needed: the CHP member number.", "--amount", "639", "--asof", "2026-11-25T00:40:00Z", "--source", "test run"], capture_output=True, text=True, cwd=d)
    p2 = subprocess.run(py + ["handback", "--file", bf, "--card", "delta-17470004", "--need", "WILLIAM: which plan?", "--note", "Read your 10/11 note; which plan should it go to?", "--ask", "decision"], capture_output=True, text=True, cwd=d)
    sw = os.path.join(d, "sweep.json"); json.dump({"visits": sweep["visits"][:1]}, open(sw, "w"))
    p3 = subprocess.run(py + ["build", "--items-dir", items, "--file", bf, "--stamp", "T", "--sweep", sw, "--out-dir", os.path.join(d, "outbox"), "--register-dir", os.path.join(d, "registers")], capture_output=True, text=True, cwd=d)
    doc = json.load(open(bf)); reg = json.load(open(os.path.join(d, "registers", "board_turn_T.json"))); mail = open(os.path.join(d, "outbox", "facesheets_email_T.txt")).read()
    check("4. the command line writes the hand-backs into the run's file and keeps asof", p1.returncode == 0 and p2.returncode == 0 and len(doc["ops"]) == 2 and doc["asof"] == "2026-11-25T00:40:00Z", (p1.stderr, p2.stderr))
    check("4. build then reports the board in step with the email (exit 0, SYNC OK)", p3.returncode == 0 and "SYNC OK" in p3.stdout and reg["your_turn"] == 5, p3.stdout[-400:] + p3.stderr[-300:])
    check("4. the email file is what build printed it would send", "5 cards on your turn" in mail and lf("DELTATEST", "DEE") in mail, mail[:200])
    # ---------- (5) the register is safe for the repository
    blob = json.dumps(reg)
    check("5. the register holds no patient name, no birth date and no card id", not any(s in blob for s in ("ALPHATEST", "BRAVOTEST", "CHARLIETEST", DOB_S, "alpha-", "charlie-")), blob[:300])
    check("5. it does hold the chart numbers, kinds and dollars",
          any(all(x.get(k) == v for k, v in {"charts": ["17470001"], "kind": "facesheet", "amount": 421.0, "new": False}.items()) for x in reg["rows"]), reg["rows"])
    # ---------- (7) the board read itself (11/25/2026 - four defects an audit found before the first evening run used this helper)
    def run_build(stamp, *args, regdir="registers"):
        return subprocess.run(py + ["build", "--file", bf, "--stamp", stamp, "--out-dir", os.path.join(d, "outbox"), "--register-dir", os.path.join(d, regdir)] + list(args), capture_output=True, text=True, cwd=d)
    # the tool that saves a board read writes <the folder the run names>/items/<card id>.json - the run's command names the folder
    p4 = run_build("U", "--items-dir", d, "--sweep", sw)
    regU = json.load(open(os.path.join(d, "registers", "board_turn_U.json"))) if os.path.exists(os.path.join(d, "registers", "board_turn_U.json")) else {}
    check("7. the folder the run names is read when the cards lie in its items/ folder (the way the tool saves a board read): same 5 on his turn",
          p4.returncode == 0 and regU.get("your_turn") == 5 and regU.get("cards_read") == len(board), p4.stdout[-300:] + p4.stderr[-300:])
    empty = os.path.join(d, "nothing_here"); os.makedirs(empty)
    p5 = run_build("V", "--items-dir", empty)
    check("7. a read that found no card writes NO email text and no register, and says the board was not read (exit 4) - 'none needed today' is never built from an empty read",
          p5.returncode == 4 and "BOARD NOT READ" in p5.stdout and not os.path.exists(os.path.join(d, "outbox", "facesheets_email_V.txt")) and not os.path.exists(os.path.join(d, "registers", "board_turn_V.json")),
          (p5.returncode, p5.stdout[-300:], p5.stderr[-200:]))
    # the one-file form: most cards carry no id field of their own (465 of 561 on 11/25) - the file is {card id: card}
    noid = {k: {kk: vv for kk, vv in v.items() if kk != "id"} for k, v in board.items()}
    one = os.path.join(d, "items_map.json"); json.dump(noid, open(one, "w"))
    p6 = run_build("W", "--items", one, "--sweep", sw)
    regW = json.load(open(os.path.join(d, "registers", "board_turn_W.json"))) if p6.returncode == 0 else {}
    check("7. the one-file form {card id: card} loses no card that has no id field of its own", p6.returncode == 0 and regW.get("your_turn") == 5 and regW.get("cards_read") == len(board), p6.stdout[-300:] + p6.stderr[-300:])
    wrapped = os.path.join(d, "items_wrapped.json"); json.dump({"items": noid}, open(wrapped, "w"))
    p6b = run_build("W2", "--items", wrapped, "--sweep", sw)
    check("7. ...also when the map is wrapped as {\"items\": {...}}", p6b.returncode == 0 and "5 on William's turn" in p6b.stdout, p6b.stdout[-300:] + p6b.stderr[-300:])
    lst = os.path.join(d, "items_list.json"); json.dump([dict(v, id=k) for k, v in list(board.items())[:4]] + [v for v in list(noid.values())[4:]], open(lst, "w"))
    p7 = run_build("X", "--items", lst)
    check("7. a list in which a card has no id is REFUSED (exit 4, no email text) - never read as a shorter board",
          p7.returncode == 4 and "no id" in p7.stdout and not os.path.exists(os.path.join(d, "outbox", "facesheets_email_X.txt")), (p7.returncode, p7.stdout[-300:], p7.stderr[-200:]))
    lst2 = os.path.join(d, "items_list2.json"); json.dump([dict(v, id=k) for k, v in board.items()], open(lst2, "w"))
    p7b = run_build("X2", "--items", lst2, "--sweep", sw)
    check("7. a list in which every card carries its id is read whole", p7b.returncode == 0 and "5 on William's turn" in p7b.stdout, p7b.stdout[-300:] + p7b.stderr[-300:])
    # a read far shorter than the last run's (a page of 100 out of 561) must not pass for the board
    rd2 = os.path.join(d, "registers2"); os.makedirs(rd2)
    json.dump({"stamp": "S1", "cards_read": 40}, open(os.path.join(rd2, "board_turn_S1.json"), "w"))
    json.dump({"stamp": "S2", "cards_read": 600}, open(os.path.join(rd2, "board_turn_S2.json"), "w"))
    p8 = run_build("Y", "--items-dir", d, "--sweep", sw, regdir="registers2")
    check("7. a read far shorter than the newest earlier run's is named (CHECK short read, exit 3) and the email is not to be sent from it",
          p8.returncode == 3 and "CHECK short read: this run read %d cards, the run before it (S2) read 600" % len(board) in p8.stdout and "do not send" in p8.stdout.lower(), p8.stdout[-500:] + p8.stderr[-200:])
    json.dump({"stamp": "S3", "cards_read": len(board) + 1}, open(os.path.join(rd2, "board_turn_S3.json"), "w"))
    p8b = run_build("Y2", "--items-dir", d, "--sweep", sw, regdir="registers2")
    check("7. a read about as long as the newest earlier run's passes", p8b.returncode == 0 and "CHECK short read" not in p8b.stdout, p8b.stdout[-300:])
    # the hand-back keeps the time the board was read on a file that already exists without one
    bf2 = os.path.join(d, "outbox", "board_updates_NOASOF.json"); json.dump({"schema": "irb-board-updates/1", "source": "t", "created": "2026-11-25T00:50:00Z", "ops": []}, open(bf2, "w"))
    p9 = subprocess.run(py + ["handback", "--file", bf2, "--card", "delta-17470004", "--need", "WILLIAM: which plan?", "--note", "which plan?", "--asof", "2026-11-25T00:41:00Z"], capture_output=True, text=True, cwd=d)
    check("7. a hand-back stamps the time the board was read on a file that had none", p9.returncode == 0 and json.load(open(bf2)).get("asof") == "2026-11-25T00:41:00Z", p9.stderr[-200:])
    # the register must survive the privacy gate's tree mode (the first name, facesheets_needed_<stamp>.json, was DELETED by it: Drive-only by name)
    sys.path.insert(0, os.path.join(ROOT, "tools", "mirror")); import phi_gate
    check("7. the privacy gate keeps the register's file name out of its Drive-only names (the first name was deleted before every commit)",
          not phi_gate.DRIVE_ONLY.search("board_turn_2026-11-25T0040Z.json") and bool(phi_gate.DRIVE_ONLY.search("facesheets_needed_2026-11-25T0040Z.json")))

# ---------- (8) the email numbers ITEMS, not cards (12/10/2026 - William 12/9/2026: "the insurance refresh email has to many numbers in it")
import work_queue_act as act          # the work queue's own card text (Actor.card): a queue card of these checks cannot drift from the actor's wording
import board_ops

DOB_T = "03/04/" + "1941"
D1, D2, D3, D4 = "2026-10-01", "2026-10-02", "2026-10-03", "2026-10-04"
E1, N1, S1 = "2026-12-10T00:40:00Z", "2026-12-10T00:52:00Z", "2026-12-10T0040Z"      # an evening: the board read, the moment its email was built (the register's `at`), the run stamp
E2, N2, S2 = "2026-12-11T00:40:00Z", "2026-12-11T00:52:00Z", "2026-12-11T0040Z"      # the evening after
PA, PB, PC, PD, PQ = lf("ALPHATEST", "ANN"), lf("BRAVOTEST", "BOB"), lf("CHARLIETEST", "CY"), lf("DELTATEST", "DEE"), lf("QUEUETEST", "QUINN")
CLUSTER = "TESTWING CLUSTER"
FS_NEED = "HCA FACESHEET OR CARD NEEDED ($421): no plan anywhere. More detail here."
WHICH = "Your call: which plan is primary for this stay?"


def qcard(pid, visit, rule="OWNER-REVIEW", patient=PQ, row=None, **kw):
    """(card id, card) as the work queue puts it on William's turn: the id denial-<chart>-<visit> (denial-x-<visit> without a chart number) and
    the need in Actor.card's own words."""
    q = {"rule": rule, "visitid": str(visit), "pid": str(pid or ""), "amount": 161, "dos": D1, "cpts": "99308", "payer": "BCBS", "codes": ["PR204"], "source": ["denials"]}
    q.update(row or {})
    c = act.Actor.card(None, q)
    return c["card"], card(patient=patient, amdid=str(pid or ""), need=c["need"], why=c["why"], amount=c["amount"], status="william", ask="decision", **kw)


def hand(patient, chart, need, amount=0, **kw):
    """A card somebody wrote by hand, on William's turn."""
    return card(patient=patient, amdid=str(chart or ""), need=need, amount=amount, status="william", **kw)


def numbers(r):
    return {rid: it["item"] for it in r["items"] for rid in it["cards"]}


def line_of(r, item):
    return next((l for l in r["email"].split("\n") if l.startswith("%d. " % item)), "")


def listed(cards):
    """The cards in the order build lists them (A-Z by patient, largest first)."""
    return sorted(cards, key=lambda x: (str(x[1].get("patient") or "").upper(), -ba.amount_of(x[1].get("amount"))))


def n_items(*cards):
    return len(fn.group_cards(listed(cards)))


def reg_file(folder, reg):
    os.makedirs(folder, exist_ok=True)
    json.dump(reg, open(os.path.join(folder, "board_turn_%s.json" % reg["stamp"]), "w"), indent=1)


def cli(*argv):
    """The helper's command line inside this process: (exit code, everything it printed)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            code = fn.main([str(x) for x in argv])
        except SystemExit as e:
            code = e.code
    return code, buf.getvalue()


b8 = dict([qcard(9000003, 8290001), qcard(9000003, 8290002, row={"dos": D2}), qcard(9000003, 8290003, row={"dos": D3})])
b8["alpha-1"] = hand(PA, 9000001, FS_NEED, 421)
r8 = fn.build(b8, f(E1, [], asof=E1), stamp=S1, when="7:39 PM ET 12/9", now=N1)
num8 = numbers(r8); l0 = r8["email"].split("\n")[0]; q8 = line_of(r8, num8["denial-9000003-8290001"])
check("8a. three queue cards of one chart with one problem are ONE item, the hand-written card another: 2 items for 4 cards",
      len(r8["items"]) == 2 and sorted(len(i["cards"]) for i in r8["items"]) == [1, 3] and len(set(num8.values())) == 2, r8["items"])
check("8a. the first line still gives the tile's cards and dollars and adds the number of items", "4 cards on your turn, $904 waiting - 2 numbered items below." in l0 and r8["register"]["your_turn"] == 4, l0)
check("8a. the decisions heading counts the item and its cards; a section of one-card items keeps its heading",
      "DECISIONS WAITING ON YOU (1 item - 3 cards, $483):" in r8["email"] and "FACE SHEET / CARD / NUMBER NEEDED (1, $421):" in r8["email"], r8["email"])
check("8a. the item's line gives the visits, each date of service, the one ask and the total once - and no visit id",
      "DENIAL (BCBS, PR204) - 3 visits, DOS %s, %s, %s, 99308 - say what to do" % (D1, D2, D3) in q8 and q8.count("$483") == 1 and "chart 9000003" in q8
      and not any(v in q8 for v in ("8290001", "8290002", "8290003")), q8)
check("8a. a one-card item keeps the line it has always had, and the footer says how one answer settles an item",
      "%d. %s - chart 9000001 - HCA FACESHEET OR CARD NEEDED ($421): no plan anywhere. - $421" % (num8["alpha-1"], PA) in r8["email"]
      and "\nONE ANSWER PER ITEM: a number above is one patient" in r8["email"] and r8["email"].rstrip().endswith("sends the claims."), r8["email"][-700:])

apart = [qcard(9000010, 8290010, patient=PA), qcard(9000010, 8290011, patient=PA, row={"payer": "HUM01"}), qcard(9000010, 8290012, patient=PA, row={"codes": ["CO50"]}),
         qcard(9000011, 8290013, patient=PB), qcard(9000012, 8290014, patient=PC, dob=DOB_S), qcard(9000013, 8290015, patient=PC, dob=DOB_T),
         qcard(9000014, 8290016, patient=PD, dob=DOB_S), qcard(9000015, 8290017, patient=PD)]
check("8b. another payer, another denial code, another patient's chart, the same name under two birth dates, a birth date on one card only: each card stays its own item",
      n_items(*apart) == len(apart) == 8, [len(g["cards"]) for g in fn.group_cards(listed(apart))])
check("8b. ... while the digits of a payer code are never read as a number and a day count is (the same ask with another count is the same problem)",
      fn.norm_ask("HUM01 has held this claim (61 days; no answer)") == fn.norm_ask("HUM01 has held this claim (75 days; no answer)") == "hum01 has held this claim (# days; no answer)")
stand = [("hand-21", hand("chart 9000021", 9000021, WHICH)), ("hand-22", hand("chart 9000022", 9000022, WHICH)), ("hand-23", hand("chart", 9000023, WHICH)), ("hand-24", hand("Chart ", 9000024, WHICH))]
check("8b. the stand-in patient text the actor writes when it could read no name ('chart <number>', the bare word 'chart') is no patient field: it joins nothing",
      n_items(*stand) == 4 and bool(fn.STAND_IN.match("CHART 9000021")) and not any(t.startswith("n:") for _, c in stand for t in fn.who_tokens(c)), [fn.who_tokens(c) for _, c in stand])

two = [qcard(9000030, 8290030, patient=PB, dob=DOB_S), qcard(9000031, 8290031, patient=PB, row={"dos": D2}, dob=DOB_S)]
cl = [qcard(9000041, 8290041, patient=CLUSTER), qcard(9000042, 8290042, patient=CLUSTER, row={"dos": D2}), qcard(9000043, 8290043, patient=CLUSTER, row={"dos": D3})]
rc = fn.build(dict(two + cl), f(E1, [], asof=E1), stamp=S1, now=N1); nc = numbers(rc)
check("8c. one patient under two charts (the same patient field and the same birth date) is one item that names both charts",
      nc[two[0][0]] == nc[two[1][0]] and "chart 9000030, 9000031 - " in line_of(rc, nc[two[0][0]]) and "2 visits on 2 charts, DOS %s, %s" % (D1, D2) in line_of(rc, nc[two[0][0]]), line_of(rc, nc[two[0][0]]))
check("8c. the named cluster - three charts, one patient field, no birth date - is one item whose line holds every chart",
      len({nc[c[0]] for c in cl}) == 1 and len(rc["items"]) == 2
      and (CLUSTER + " - chart 9000041, 9000042, 9000043 - DENIAL (BCBS, PR204) - 3 visits on 3 charts, DOS ") in line_of(rc, nc[cl[0][0]]) and "$483" in line_of(rc, nc[cl[0][0]]), line_of(rc, nc[cl[0][0]]))
fn.JOIN_NAME_WITHOUT_DOB = False
try:
    check("8c. with JOIN_NAME_WITHOUT_DOB off the cluster's charts are three items - and the patient with a birth date still joins", n_items(*cl) == 3 and n_items(*two) == 1)
finally:
    fn.JOIN_NAME_WITHOUT_DOB = True

alone = []
for rule in ("OWNER-APPEAL", "OWNER-NO-ICN", "OWNER-LOOKUP-NONE-1205"):
    pair = [qcard(9000050, 8290050, rule), qcard(9000050, 8290051, rule)]
    alone.append((fn.parse_need(pair[0][1]["need"])["head"], n_items(*pair), fn.problem_of(*pair[0])["wq"]))
check("8d. two appeals of one chart are two items; likewise a corrected claim's number and an insurance look-up", alone == [("APPEAL", 2, True), ("CORRECTED CLAIM", 2, True), ("INSURANCE LOOK-UP", 2, True)], alone)
x1 = qcard("", 8290101, patient=PA, row={"amount": 0, "payer": "FLO02", "codes": ["CO16"]})
x2 = ("denial-x-8290102", json.loads(json.dumps(x1[1])))
check("8d. two cards the queue made without a chart number - one patient field, the SAME need text - are two items: alone by rule, not by their text",
      x1[0] == "denial-x-8290101" and n_items(x1, x2) == 2 and fn.problem_of(*x1)["solo"] and not fn.problem_of(*x1)["wq"] and fn.problem_of(*x1)["key"] == fn.problem_of(*x2)["key"],
      (x1[0], fn.problem_of(*x1)))

with tempfile.TemporaryDirectory() as d8:
    check("8e. no earlier register: the first number is 201 and the numbers rise in print order (face sheets, then decisions)",
          [(i["item"], i["kind"]) for i in r8["items"]] == [(201, "facesheet"), (202, "decision")] and r8["register"]["next_item"] == 203, r8["items"])
    old215, old172 = os.path.join(d8, "old215"), os.path.join(d8, "old172")
    reg_file(old215, {"stamp": "2026-12-08T0039Z", "cards_read": 600, "your_turn": 215, "rows": [{"charts": ["9000001"], "kind": "decision", "amount": 1.0, "new": False}]})
    reg_file(old215, {"stamp": "2026-12-07T0039Z", "cards_read": 600, "your_turn": 40})
    reg_file(old172, {"stamp": "2026-12-09T0039Z", "cards_read": 760, "your_turn": 172})
    p215, p172 = fn.prev_items([old215], "X"), fn.prev_items([old172, os.path.join(d8, "no-such-folder")], "X")
    check("8e. the first number stands above every number of the OLD lists (registers without item numbers): 301 after a list of 215 cards, 201 after one of 172",
          p215["next_item"] == 301 and (p215["registers"], p215["with_items"]) == (2, 0) and p172["next_item"] == 201, (p215, p172))
    # two evenings: what keeps its number and what gets a new one
    TA, TB = "Your call: bill the secondary or wait?", "Confirm or void: the second claim of the month."
    b1 = dict([qcard(9000003, 8290001), qcard(9000003, 8290002, row={"dos": D2}), qcard(9000003, 8290003, row={"dos": D3}), qcard(9000004, 8290041, patient=PB),
               qcard("", 8290111, patient="chart", row={"amount": 0}), qcard("", 8290112, patient="chart", row={"amount": 0})])
    b1["alpha-1"] = hand(PA, 9000001, FS_NEED, 421)
    b1["golf-1"] = hand(lf("GOLFTEST", "GUS"), 9000007, TB, 75)
    b1["hotel-1"] = hand(lf("HOTELTEST", "HAL"), 9000005, "FACESHEET OR CARD NEEDED ($300): two hospital visits.", 300)
    b1["tango-1"] = hand(lf("TANGOTEST", "TESS"), 9000006, TA, 50); b1["tango-2"] = hand(lf("TANGOTEST", "TESS"), 9000006, TB, 50)
    regs = os.path.join(d8, "registers")
    r1 = fn.build(b1, f(E1, [], asof=E1), stamp=S1, now=N1, prev=fn.prev_items([regs], S1)); reg_file(regs, r1["register"])
    b2 = json.loads(json.dumps(b1))
    b2["denial-9000003-8290001"]["status"] = "claude"                                    # the item loses a card ...
    b2.update([qcard(9000003, 8290004, row={"dos": D4})])                                 # ... and gains a visit
    b2["golf-1"]["status"] = "claude"                                                    # an item that is gone
    b2["denial-9000004-8290041"]["need"] = qcard(9000004, 8290041, "OWNER-RECORDS")[1]["need"]      # a queue card whose ask changed
    b2["hotel-1"]["stateAt"] = "2026-12-10T12:00:00Z"                                    # a hand-written card that changed after that email
    b2["denial-x-8290112"]["stateAt"] = "2026-12-10T12:00:00Z"                           # ... and the queue's card without a chart number that did
    b2["india-1"] = hand(lf("INDIATEST", "IDA"), 9000009, "FACESHEET OR CARD NEEDED ($210): one hospital visit.", 210)      # a new item
    r2 = fn.build(b2, f(E2, [], asof=E2), stamp=S2, now=N2, prev=fn.prev_items([regs], S2)); reg_file(regs, r2["register"])
    n1, n2, nxt = numbers(r1), numbers(r2), r1["register"]["next_item"]
    fresh = [i["item"] for i in r2["items"] if i["item"] >= nxt]
    check("8e. the next evening an unchanged item keeps its number", n2["alpha-1"] == n1["alpha-1"] and len(r1["items"]) == 9 and nxt == 210, (n1, n2))
    check("8e. an item that lost a card and gained a visit keeps its number",
          {n2["denial-9000003-8290002"], n2["denial-9000003-8290003"], n2["denial-9000003-8290004"]} == {n1["denial-9000003-8290001"]} and "denial-9000003-8290001" not in n2, (n1, n2))
    check("8e. what is new gets the next numbers in print order - the new item, the queue card whose ask changed, the hand-written card whose state is later than that email",
          sorted(fresh) == fresh == list(range(nxt, nxt + 4)) and r2["register"]["next_item"] == nxt + 4
          and all(n2[k] >= nxt for k in ("india-1", "denial-9000004-8290041", "hotel-1")), (fresh, n2))
    check("8e. the number of an item that is gone is not given out again", n1["golf-1"] not in n2.values() and fn.prev_items([regs], "X")["next_item"] == nxt + 4, (n1["golf-1"], n2))
    check("8e. the queue's card without a chart number keeps its number by its id - and gets a new one when its state is later than that email",
          n2["denial-x-8290111"] == n1["denial-x-8290111"] and n2["denial-x-8290112"] >= nxt and n1["denial-x-8290111"] != n1["denial-x-8290112"], (n1, n2))
    check("8f. two hand-written cards with the same chart, kind and dollars in two items keep their two numbers (neither takes the other's)",
          (n2["tango-1"], n2["tango-2"]) == (n1["tango-1"], n1["tango-2"]) and n1["tango-1"] != n1["tango-2"], (n1, n2))

    # ---------- 8g the register: one row per card, the queue's own ids only, no name
    bg = dict([qcard(9000003, 8290001), qcard(9000003, 8290002, row={"dos": D2}), x1])
    bg["alpha-1"] = hand(PA, 9000001, FS_NEED, 421, dob=DOB_S)
    bg["denial-9000001-83a"] = hand(PA, 9000001, "Your call: appeal or write off the second line?", 20)
    bg["denial-x-83a"] = hand(PB, "", "Your call: which chart is this visit on?")
    bg["denial-9000008-8290081"] = hand(PB, 9000008, "Your call: this card was rewritten by hand.", 30)      # the queue's id shape, no longer its text
    rg = fn.build(bg, f(E1, [], asof=E1), stamp=S1, now=N1); reg = rg["register"]; text = json.dumps(reg, indent=1)
    wq_rows = {x["wq"]: x for x in reg["rows"] if "wq" in x}

    def keys_of(v):
        return ({str(k).lower() for k in v} | {k for x in v.values() for k in keys_of(x)}) if isinstance(v, dict) else ({k for x in v for k in keys_of(x)} if isinstance(v, list) else set())
    check("8g. the register keeps one row per card; the items' cards and dollars add up to the tile's",
          len(reg["rows"]) == reg["your_turn"] == len(bg) == 7 and sum(i["cards"] for i in reg["items"]) == reg["your_turn"] and round(sum(i["dollars"] for i in reg["items"]), 2) == reg["dollars"]
          and reg["items_n"] == len(reg["items"]) == reg["facesheet"]["items"] + reg["decision"]["items"] == 6 and reg["facesheet"]["n"] + reg["decision"]["n"] == 7
          and sorted({x["item"] for x in reg["rows"]}) == [i["item"] for i in reg["items"]], (reg["items"], reg["rows"]))
    check("8g. a row carries the card id only for the queue's two id shapes: with the problem key on denial-<chart>-<visit>, without on denial-x-<visit>, never on any other id",
          sorted(wq_rows) == ["denial-9000003-8290001", "denial-9000003-8290002", "denial-x-8290101"] and "pk" not in wq_rows["denial-x-8290101"]
          and all(re.fullmatch(r"k[0-9a-f]{7}", wq_rows[k].get("pk") or "") for k in ("denial-9000003-8290001", "denial-9000003-8290002"))
          and sum(1 for x in reg["rows"] if "wq" not in x and "pk" not in x) == 4, reg["rows"])
    check("8g. the item of queue cards names its problem without a name: key, heading, payer, denial codes, first and last date",
          [(i["cards"], i.get("head"), i.get("payer"), i.get("codes"), i.get("dos"), i.get("pk")) for i in reg["items"] if i.get("pk")]
          == [(2, "DENIAL", "BCBS", ["PR204"], [D1, D2], wq_rows["denial-9000003-8290001"]["pk"])], reg["items"])
    check("8g. no key named patient / name / first / last, and no name, birth date, headline text or hand-made card id in the file",
          not keys_of(reg) & {"patient", "name", "first", "last"}
          and not any(t in text for t in ("ALPHATEST", "BRAVOTEST", "QUEUETEST", DOB_S, "FACESHEET OR CARD", "say what to do", "Your call", "-83a", "alpha-")), text[:400])
    check("8g. the privacy gate has nothing to change and nothing to flag in the register", phi_gate.redact(text, {}) == text and phi_gate.check(text) == [], phi_gate.check(text))

    # ---------- 8h every card stands in exactly one item - else the email falls back to one item per card
    items8 = os.path.join(d8, "items8.json"); json.dump(b8, open(items8, "w"))
    real_group = fn.group_cards
    try:
        for what, stub, found in (("drops a card", lambda mine: real_group(mine[:-1]), 3), ("raises", lambda mine: 1 // 0, 0)):
            fn.group_cards = stub
            rb = fn.build(b8, f(E1, [], asof=E1), stamp=S1, now=N1)
            code, out = cli("build", "--items", items8, "--file", os.path.join(d8, "out8", "board_updates_H.json"), "--stamp", "H", "--asof", E1,
                            "--out-dir", os.path.join(d8, "out8"), "--register-dir", os.path.join(d8, "reg8"))
            check("8h. a grouping that %s: the email still lists every card - one item per card - and says so (CHECK grouping, exit 3)" % what,
                  sorted(c for i in rb["items"] for c in i["cards"]) == sorted(b8) and [len(i["cards"]) for i in rb["items"]] == [1, 1, 1, 1]
                  and rb["checks"]["grouping"] == rb["register"]["checks"]["grouping"] == [{"cards": 4, "in_items": found}]
                  and "4 cards on your turn, $904 waiting - 4 numbered items below." in rb["email"] and "DECISIONS WAITING ON YOU (3, $483):" in rb["email"]
                  and code == 3 and "CHECK grouping: the items did not hold every card exactly once (4 cards, %d in items)" % found in out, (rb["checks"]["grouping"], code, out[-400:]))
    finally:
        fn.group_cards = real_group

    # ---------- 8i the newest register, whichever way its stamp is spelled
    sp = os.path.join(d8, "spellings"); KEY = "9000001|facesheet|421.00"
    for st, read, item in (("20261203T0040Z", 500, 205), ("2026-12-05T0039Z", 610, 207)):
        reg_file(sp, {"stamp": st, "at": N1, "cards_read": read, "your_turn": 1, "next_item": item + 1, "rows": [{"charts": ["9000001"], "kind": "facesheet", "amount": 421.0, "new": False, "item": item}]})
    check("8i. the newest register is the one of 12/05, not the one of 12/03 that sorts above it as plain text - for the short-read check and for the numbers",
          "20261203T0040Z" > "2026-12-05T0039Z" and fn.last_read(sp, "X") == fn.last_read([sp], "X") == ("2026-12-05T0039Z", 610)
          and fn.prev_items([sp], "X")["keys"][KEY][0] == [207] and fn.prev_items([sp], "X")["next_item"] == 208, (fn.last_read(sp, "X"), fn.prev_items([sp], "X")))

    # ---------- 8j the line about the cards the stale-card sweep took off his turn
    swept = f(E1, [{"op": "update", "collection": "items", "id": "denial-9000003-8290001", "set": {"status": "claude"},
                    "append": {"notes": [{"who": "Claude", "text": fn.SWEEP_BACK + "the claim is back with the payer.", "at": E1}]}},
                   {"op": "update", "collection": "items", "id": "denial-9000003-8290002", "set": {"status": "done"},
                    "append": {"notes": [{"who": "Claude", "text": fn.SWEEP_DONE + "the run wrote this visit off.", "at": E1}]}}], asof=E1)
    rj = fn.build(b8, swept, stamp=S1, now=N1); lj = rj["email"].split("\n")
    check("8j. cards the sweep took off his turn are counted in ONE second line of the email and in the register",
          lj[1] == "Not listed any more: 2 cards ($322) the work queue took off your turn - 1 closed, 1 now with Claude (the back end has the next step). Press Reopen on a card if that is wrong."
          and lj[2] == "" and "2 cards on your turn, $582 waiting - 2 numbered items below." in lj[0] and rj["register"]["left"] == {"n": 2, "dollars": 322.0, "claude": 1, "done": 1}, lj[:3])
    check("8j. without such ops there is no such line: line 1 is empty and the register counts none",
          r8["email"].split("\n")[1] == "" and "Not listed any more" not in r8["email"] and r8["register"]["left"] == {"n": 0, "dollars": 0.0, "claude": 0, "done": 0}, r8["email"].split("\n")[:2])
    only = {k: v for k, v in b8.items() if k in ("denial-9000003-8290001", "denial-9000003-8290002")}
    check("8j. when the sweep took the last cards, 'none needed today' is followed by that line",
          fn.build(only, swept, stamp=S1, now=N1)["email"].split("\n")[1:] == [lj[1]] and "none needed today" in fn.build(only, swept, stamp=S1, now=N1)["email"].split("\n")[0])

    # ---------- 8k --repo: the registers of the workspace AND of the clone, a file name found in both read once
    ws, clone = os.path.join(d8, "ws", "registers"), os.path.join(d8, "clone")
    in_clone = os.path.join(clone, "practices", "ehpa", "registers")
    reg_file(in_clone, {"stamp": "R0", "at": N1, "cards_read": 4, "your_turn": 1, "next_item": 241, "rows": [{"charts": ["9000001"], "kind": "facesheet", "amount": 421.0, "new": False, "item": 240}]})
    reg_file(in_clone, {"stamp": "R1", "at": N1, "cards_read": 4, "your_turn": 0, "next_item": 999, "rows": []})
    reg_file(ws, {"stamp": "R1", "at": N1, "cards_read": 4, "your_turn": 0, "next_item": 260, "rows": []})
    pk_ = fn.prev_items(fn.reg_dirs(ws, clone), "Z")
    check("8k. --repo reads the registers of both folders, a file name found in both once (the run's own folder wins)",
          fn.reg_dirs(ws, clone) == [ws, in_clone] and fn.reg_dirs(ws, None) == [ws] and fn.reg_dirs(ws, d8) == [ws] and (pk_["registers"], pk_["with_items"], pk_["next_item"]) == (2, 1, 260)
          and pk_["keys"] == {KEY: ([240], N1)}, pk_)
    pk8 = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "helpers", "facesheets_needed.py"), "build", "--items", items8, "--file", os.path.join(d8, "ws", "outbox", "board_updates_K.json"),
                          "--stamp", "K", "--asof", E1, "--out-dir", os.path.join(d8, "ws", "outbox"), "--register-dir", ws, "--repo", clone], capture_output=True, text=True, cwd=d8)
    regK = json.load(open(os.path.join(ws, "board_turn_K.json"))) if pk8.returncode == 0 else {}
    check("8k. ... on the command line too: the card the clone's register numbered keeps 240, the new item gets the next free number, and nothing is written in the clone",
          pk8.returncode == 0 and "4 on William's turn in 2 items, $904" in pk8.stdout and "NOTE no earlier" not in pk8.stdout
          and sorted({x["item"] for x in regK.get("rows", [])}) == [240, 260] and regK.get("next_item") == 261 and sorted(os.listdir(in_clone)) == ["board_turn_R0.json", "board_turn_R1.json"],
          pk8.stdout[-400:] + pk8.stderr[-300:])
    pn8 = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "helpers", "facesheets_needed.py"), "build", "--items", items8, "--file", os.path.join(d8, "new", "board_updates_N.json"),
                          "--stamp", "N", "--asof", E1, "--out-dir", os.path.join(d8, "new"), "--register-dir", os.path.join(d8, "new", "registers")], capture_output=True, text=True, cwd=d8)
    check("8k. with no earlier register at all the run says where the numbers start (a NOTE, not a CHECK: exit 0)",
          pn8.returncode == 0 and "NOTE no earlier board_turn register was found - item numbers start at 201" in pn8.stdout and "SYNC OK" in pn8.stdout, pn8.stdout[-400:] + pn8.stderr[-300:])

# ---------- (9) one answer settles an item: answer (by number, by card, from his ALL note) and groups (12/10/2026)
HELPER = os.path.abspath(fn.__file__)
E0, N0, S0 = "2026-12-09T00:40:00Z", "2026-12-09T00:52:00Z", "2026-12-09T0040Z"      # the evening before E1
T0 = "2026-12-10T09:00:00Z"                                    # the morning after E1's email: he writes a note on the board
C1, C2 = "2026-12-10T14:00:00Z", "2026-12-10T18:00:00Z"        # that afternoon a chat session reads the board (its file's asof); a later read
NOW9 = "2026-12-10T14:30:00Z"
Q1, Q2, Q3 = "denial-9000003-8290001", "denial-9000003-8290002", "denial-9000003-8290003"
SAID = "write off - too old to chase"
ALLTXT = "ALL write off - not worth chasing"
TWIN = "Twin card denial-9000003-8290099 added on the same AMD chart (a different work item)."      # board_ops.plan_new_row's note on every other card of the chart
DEN = "write off / appeal / correct and send (say what to change) / leave for now"


def nt(who, text, at):
    return {"who": who, "text": text, "at": at}


def answer_op(rid, text, at):
    """The ONE op `answer` writes for a card: the card to Claude and his note - nothing else."""
    return {"op": "update", "collection": "items", "id": rid, "set": {"status": "claude"}, "append": {"notes": [nt("William", text, at)]}}


def applied(board, *docs):
    """The board once it has applied the files, in the order given."""
    out = json.loads(json.dumps(board))
    for doc in docs:
        ba.apply_file(out, doc, NOW9)
    return out


def ids(doc):
    return [o["id"] for o in (doc or {}).get("ops") or []]


with tempfile.TemporaryDirectory() as d9:
    regs9, empty = os.path.join(d9, "registers"), os.path.join(d9, "no_registers")
    os.makedirs(os.path.join(d9, "chat"))
    chat = lambda name: os.path.join(d9, "chat", name + ".json")

    def read_as(name, board):
        p = os.path.join(d9, name + ".json"); json.dump(board, open(p, "w")); return p

    def ans(board, bf, *argv, asof=C1, regs=None):
        """`answer` on the command line (inside this process) over a board read -> (exit code, what it printed, the file as it then stands or None)."""
        code, out = cli("answer", "--items", read_as("read", board), "--file", bf, "--asof", asof, "--register-dir", regs or regs9, *argv)
        return code, out, (json.load(open(bf)) if os.path.exists(bf) else None)

    b9 = dict([qcard(9000003, 8290001), qcard(9000003, 8290002, row={"dos": D2}), qcard(9000003, 8290003, row={"dos": D3})])
    b9["alpha-1"] = hand(PA, 9000001, FS_NEED, 421)
    e9 = fn.build(b9, f(E1, [], asof=E1), stamp=S1, now=N1); reg_file(regs9, e9["register"]); n9 = numbers(e9)      # the email of E1: alpha-1 is 201, the three queue cards are 202
    TAG_A = "  [his answer to item %d of the e-mail of run %s - one answer for 3 card(s)]" % (n9[Q1], S1)

    # ---------- 9a by item number, 9b the time on his note
    bf = chat("board_updates_chat")
    pa = subprocess.run([sys.executable, HELPER, "answer", "--item", str(n9[Q1]), "--text", SAID, "--items", read_as("read9", b9), "--file", bf, "--asof", C1, "--register-dir", regs9],
                        capture_output=True, text=True, cwd=d9)
    doc = json.load(open(bf)) if os.path.exists(bf) else {"ops": []}
    check("9a. answer --item: ONE update op per card of the item - the card to Claude and ONE note, his: his words and the tag, stamped with the time the board was read",
          pa.returncode == 0 and (n9["alpha-1"], n9[Q1]) == (201, 202) and doc.get("asof") == C1 and doc["ops"] == [answer_op(q, SAID + TAG_A, C1) for q in (Q1, Q2, Q3)]
          and bool(fn.BATCH_TAG.search(SAID + TAG_A)), (pa.returncode, pa.stdout[-600:], pa.stderr[-300:], doc.get("ops")))
    check("9a. it prints the item, each card and the count - ids, codes and dollars; never his words, never a name",
          "ITEM 202 (e-mail of run %s): decision - DENIAL BCBS PR204 - chart 9000003 - 3 cards, $483\n" % S1 in pa.stdout
          and all("ANSWER %s $161 -> Claude's turn, his words on the card\n" % q in pa.stdout for q in (Q1, Q2, Q3))
          and ("RESULT answer: 3 card(s), $483 handed to Claude with William's words in %s (3 ops). Act on EACH answered card (one visit each) and reply on each; "
               "add no note of your own before you have acted." % bf) in pa.stdout and "too old" not in pa.stdout and "QUEUETEST" not in pa.stdout, pa.stdout)
    after9 = applied(b9, doc); rb9 = fn.build(b9, doc, stamp=S2, now=N2)
    check("9a. once the board has applied the file every card is on Claude's turn and his note is its only note; build names each as unanswered until a run has replied",
          all(ba.turn_of(after9[q]) == "claude" and [n["who"] for n in after9[q]["notes"]] == ["William"] for q in (Q1, Q2, Q3))
          and sorted(x["card"] for x in rb9["checks"]["unanswered"]) == [Q1, Q2, Q3] and rb9["register"]["your_turn"] == 1, rb9["checks"]["unanswered"])
    later = json.loads(json.dumps(doc)); later["ops"].append(fn.handback_op(Q1, "DENIAL ($161): the payer wants the write-off code.", "Wrote off two; this one needs the code.", at="2026-12-10T15:00:00Z"))
    clock = json.loads(json.dumps(later)); clock["ops"][0]["append"]["notes"][0]["at"] = "2026-12-10T14:20:00Z"      # the trap: his note stamped with the clock - later than the read
    check("9b. his note carries the time of the board read, so a hand-back for the card later in the same file still applies - stamped with the clock it would be held back",
          ba.turn_of(applied(b9, later)[Q1]) == "william" and applied(b9, later)[Q1]["need"].startswith("DENIAL ($161): the payer wants") and ba.turn_of(applied(b9, later)[Q2]) == "claude"
          and ba.turn_of(applied(b9, clock)[Q1]) == "claude", (applied(b9, later)[Q1]["status"], applied(b9, clock)[Q1]["status"]))

    # ---------- 9c the cards one answer does not cover, 9c2 twin notes
    regs_c = os.path.join(d9, "regs_c")
    bc = dict(qcard(9000003, 8290001 + i, row={"dos": "2026-10-%02d" % (i + 1)}) for i in range(7))
    reg_file(regs_c, fn.build(bc, f(E1, [], asof=E1), stamp=S1, now=N1)["register"])              # ONE item of seven cards: 201
    qs = sorted(bc); Q8 = "denial-9000003-8290008"
    live = json.loads(json.dumps(bc))
    live[qs[1]]["need"] = qcard(9000003, 8290002, "OWNER-RECORDS")[1]["need"]                     # its ask changed since the email: another problem now
    live[qs[2]]["stateAt"] = "2026-12-10T10:00:00Z"                                              # its ask or status changed after the email was built
    live[qs[3]]["notes"] = [nt("Claude", "Asked.", "2026-12-01T00:00:00Z"), nt("William", "see what I wrote on the other one", T0)]       # he wrote on it last (plain Post)
    live[qs[4]]["notes"] = [nt("William", "is this the same stay?", "2026-12-09T20:00:00Z"), nt("Claude", TWIN, "2026-12-10T08:00:00Z")]    # ... a twin note after his is no reply
    live[qs[5]]["notes"] = [nt("Claude", "Looked at it again.", C1)]                             # a reply at the board read
    live[qs[6]]["status"] = "claude"                                                             # already off his turn
    live.update([qcard(9000003, 8290008, row={"dos": D4})])                                       # a visit carded since: the same problem, not in the email's item
    code, out, docc = ans(live, chat("c"), "--item", 201, "--text", SAID, regs=regs_c)
    check("9c. a card of the item that cannot take his answer is named with the reason and left alone - its ask changed, its state is later than the email, he wrote on it last "
          "(a twin note after his is no reply), a reply at the board read; exit 3 when some were answered",
          code == 3 and ids(docc) == [qs[0]] and all(line + "\n" in out for line in (
              "NOT ANSWERED %s: CHANGED" % qs[1], "NOT ANSWERED %s: CHANGED" % qs[2], "NOT ANSWERED %s: HIS NOTE" % qs[3], "NOT ANSWERED %s: HIS NOTE" % qs[4],
              "NOT ANSWERED %s: REPLY AT OR AFTER THE READ" % qs[5]))
          and "(1 ops); not answered 5 (CHANGED 2, HIS NOTE 2, REPLY AT OR AFTER THE READ 1); off his turn 1; new since the e-mail 1. Act on EACH" in out, (code, out))
    check("9c. a card already on Claude's turn is named OFF HIS TURN and a same-problem card that was not in the email's item NEW SINCE - neither is written",
          "OFF HIS TURN %s\n" % qs[6] in out and "NEW SINCE %s $161\n" % Q8 in out and not {qs[6], Q8} & set(ids(docc)), out)
    none = json.loads(json.dumps(live)); none[qs[0]]["stateAt"] = "2026-12-10T10:00:00Z"
    json.dump(f(C1, [{"op": "update", "collection": "items", "id": qs[6], "set": {}, "append": {"notes": [nt("Claude", "Rebilled.", C1)]}}], asof=C1), open(chat("none"), "w"))
    was = open(chat("none"), "rb").read()
    code0, out0, _ = ans(none, chat("none"), "--item", 201, "--text", SAID, regs=regs_c)
    code1, out1, new1 = ans(none, chat("never"), "--item", 201, "--text", SAID, regs=regs_c)
    check("9c. when no card can take it: exit 5, the file byte for byte as it was, and no file is begun",
          code0 == 5 and open(chat("none"), "rb").read() == was and "RESULT answer: nothing answered, nothing written; not answered 6 (CHANGED 3, HIS NOTE 2, " in out0
          and code1 == 5 and new1 is None, (code0, out0, code1, out1))
    bt = json.loads(json.dumps(b9)); bt[Q1]["notes"] = [nt("Claude", TWIN, "2026-12-10T14:05:00Z")]      # a card was added on the chart after the board read: its twin note
    bt["oscar-1"] = card(patient=lf("OSCARTEST", "OLA"), amdid="9000016", status="claude", need="watching", amount=80, updated=T0,
                         notes=[nt("William", "same number as before", T0), nt("Claude", TWIN, "2026-12-10T09:30:00Z")])
    codet, outt, doct = ans(bt, chat("t"), "--item", 202, "--text", SAID)
    at9 = applied(bt, doct or {}); rt = fn.build(at9, f(C2, [], asof=C2), stamp=S2, now=N2)
    seen9 = json.loads(json.dumps(at9)); seen9[Q1]["notes"].append(nt("Claude", "Wrote it off with the code.", "2026-12-10T16:00:00Z"))
    rt2 = fn.build(seen9, f(C2, [], asof=C2), stamp=S2, now=N2)
    check("9c2. a card whose only note at or after the read is a twin note IS answered; the twin note is then newer than his note, and build still names the card - until a note of Claude's follows",
          codet == 0 and ids(doct) == [Q1, Q2, Q3] and ba.tms(ba.last_other_at(at9[Q1])) > ba.tms(ba.last_william_at(at9[Q1])) > 0
          and sorted(x["card"] for x in rt["checks"]["unanswered"]) == [Q1, Q2, Q3] and sorted(x["card"] for x in rt2["checks"]["unanswered"]) == [Q2, Q3], (codet, outt, rt["checks"]["unanswered"]))
    check("9c2. an ordinary (untagged) answer of his with a newer twin note is not named - as before this change",
          ba.turn_of(at9["oscar-1"]) == "claude" and fn.last_note(at9["oscar-1"])["who"] == "William" and "oscar-1" not in [x["card"] for x in rt["checks"]["unanswered"]])

    # ---------- 9d the number
    code7, out7, new7 = ans(b9, chat("seven"), "--item", 7, "--text", SAID)
    code7b, out7b, new7b = ans(b9, chat("seven"), "--item", "202,7", "--text", SAID)
    check("9d. a number no grouped email holds (7 - a number of the old lists) is refused: exit 5 and nothing written, also beside a good number",
          code7 == 5 and "item 7 is not a number of a grouped e-mail - say the patient, the chart or the card" in out7 and new7 is None
          and code7b == 5 and new7b is None and "ANSWER" not in out7b, (code7, out7, code7b, out7b))
    regs_d, regs_s, SB = os.path.join(d9, "regs_d"), os.path.join(d9, "regs_s"), "2026-12-10T0041Z"      # two builds that did not see each other gave 201 to two things
    qonly = {q: b9[q] for q in (Q1, Q2, Q3)}
    other = dict([qcard(9000004, 8290041, "OWNER-RECORDS", patient=PB), qcard(9000004, 8290042, "OWNER-RECORDS", patient=PB, row={"dos": D2})])      # another problem
    same = dict([qcard(9000005, 8290051, patient=PB), qcard(9000005, 8290052, patient=PB, row={"dos": D2})])                                          # the SAME problem of another patient
    for folder, second in ((regs_d, other), (regs_s, same)):
        reg_file(folder, fn.build(qonly, f(E1, [], asof=E1), stamp=S1, now=N1)["register"]); reg_file(folder, fn.build(second, f(E1, [], asof=E1), stamp=SB, now=N1)["register"])
    coded, outd, newd = ans(dict(qonly, **other), chat("d"), "--item", 201, "--text", SAID, regs=regs_d)
    coder, outr, docr = ans(dict(qonly, **other), chat("d"), "--item", 201, "--run", S1, "--text", SAID, regs=regs_d)
    check("9d. a number that stood for two problems in two emails is refused without --run (exit 5, nothing written) and answered with it",
          coded == 5 and "item 201 stood for two different things (runs %s, %s) - say which e-mail (--run) or the card" % (S1, SB) in outd and newd is None
          and coder == 0 and ids(docr) == [Q1, Q2, Q3], (coded, outd, coder, outr))
    codes, outs, news = ans(dict(qonly, **same), chat("s"), "--item", 201, "--text", SAID, regs=regs_s)
    check("9d. ... and so is a number two emails gave to the same problem of two patients: one problem key, no card and no chart in common",
          codes == 5 and "item 201 stood for two different things (runs %s, %s)" % (S1, SB) in outs and news is None
          and fn.problem_of(Q1, b9[Q1])["pk"] == fn.problem_of(*sorted(same.items())[0])["pk"], (codes, outs))
    regs_x = os.path.join(d9, "regs_x"); reg_file(regs_x, e9["register"])
    b9b = {k: v for k, v in b9.items() if k != Q1}; b9b.update([qcard(9000003, 8290004, row={"dos": D4})])
    reg_file(regs_x, fn.build(b9b, f(E2, [], asof=E2), stamp=S2, now=N2, prev=fn.prev_items([regs_x], S2))["register"])
    reg_x, rows_x = fn.find_item([regs_x], 202)
    check("9d. two emails in which the item lost a card and gained a visit agree: the number is read from the newer one, or from the one --run names",
          reg_x["stamp"] == S2 and sorted(x["wq"] for x in rows_x) == [Q2, Q3, "denial-9000003-8290004"] and fn.find_item([regs_x], 202, S1)[0]["stamp"] == S1, reg_x["stamp"])

    # ---------- 9e by card, 9f more than one chart
    codee, oute, doce = ans(b9, chat("e"), "--card", Q2, "--text", "appeal it", regs=empty)
    codeh, outh, doch = ans(b9, chat("e3"), "--card", "alpha-1", "--text", "the sheet is in the folder", regs=empty)
    check("9e. answer --card: every card of that card's item as it stands gets the note - no email and no register is needed",
          codee == 0 and (doce or {}).get("ops") == [answer_op(q, "appeal it  [his one answer for the 3 card(s) of this patient and problem]", C1) for q in (Q1, Q2, Q3)]
          and "CARD %s (its item as it stands): decision - DENIAL BCBS PR204 - chart 9000003 - 3 cards, $483\n" % Q2 in oute
          and codeh == 0 and (doch or {}).get("ops") == [answer_op("alpha-1", "the sheet is in the folder  [his one answer for the 1 card(s) of this patient and problem]", C1)], (codee, oute, codeh, outh))
    off9 = json.loads(json.dumps(b9)); off9[Q2]["status"] = "claude"
    codeo, outo, newo = ans(off9, chat("e2"), "--card", Q2, "--text", "appeal it", regs=empty)
    check("9e. a card that is not on his turn is not answered: exit 5, nothing written", codeo == 5 and "OFF HIS TURN %s\n" % Q2 in outo and newo is None, (codeo, outo))
    regs_f = os.path.join(d9, "regs_f"); b2c = dict(two)                                          # `two` (8c): one patient under two charts - one item
    reg_file(regs_f, fn.build(b2c, f(E1, [], asof=E1), stamp=S1, now=N1)["register"])
    codef, outf, newf = ans(b2c, chat("f"), "--item", 201, "--text", SAID, regs=regs_f)
    codec, outc, newc = ans(b2c, chat("f"), "--card", two[0][0], "--text", SAID, regs=regs_f)
    codeg, outg, docg = ans(b2c, chat("f"), "--item", 201, "--text", SAID, "--charts-ok", regs=regs_f)
    check("9f. an item of two charts is answered only with --charts-ok: without it exit 5 and nothing written, by number and by card",
          codef == 5 == codec and newf is None and newc is None
          and "this answer would cover 2 charts (9000030, 9000031): repeat with --charts-ok when his words are meant for all of them" in outf and "this answer would cover 2 charts" in outc
          and codeg == 0 and ids(docg) == [two[0][0], two[1][0]], (codef, outf, codec, outc, codeg, outg))

    # ---------- 9g his own note that begins with the word ALL, 9g2 which note counts
    def all_board(status="claude", notes=None, extra=()):
        """Three queue cards of one item; the first carries his note (Post -> Claude: that card is on Claude's turn)."""
        b = json.loads(json.dumps(qonly))
        b[Q1].update(status=status, notes=[nt("William", ALLTXT, T0)] if notes is None else notes, updated=T0)
        b.update(extra); return b

    COPY = "write off - not worth chasing  [copied from his ALL note of %s on card %s - one answer for 3 cards]" % (T0, Q1)
    codeg1, outg1, docg1 = ans(all_board(), chat("g"), "--card", Q1, "--from-note", regs=empty)
    g_was = open(chat("g"), "rb").read() if docg1 else b""
    check("9g. his own note that begins with the word ALL on one card of the item: answer --card --from-note copies it - without the ALL - to every OTHER card of the item, "
          "at the time of the board read; the card that carries it is not written, and the output holds none of his words",
          codeg1 == 0 and (docg1 or {}).get("ops") == [answer_op(q, COPY, C1) for q in (Q2, Q3)] and not COPY.upper().startswith("ALL")
          and fn.all_note({"notes": [nt("William", COPY, C1)]}) is None and "not worth" not in outg1
          and "CARD %s (his ALL note of %s): decision - DENIAL BCBS PR204 - chart 9000003 - 3 cards, $483\n" % (Q1, T0) in outg1, (codeg1, outg1, docg1))
    sib = [qcard(9000003, 8290004, row={"dos": D4}, created="2026-12-10T10:00:00Z"), qcard(9000003, 8290005, row={"dos": D4}, stateAt="2026-12-10T10:00:00Z"),
           qcard(9000003, 8290006, row={"dos": D4}, notes=[nt("William", "wait on this one", "2026-12-10T11:00:00Z")])]
    codeg2, outg2, docg2 = ans(all_board(extra=sib), chat("g2"), "--card", Q1, "--from-note", regs=empty)
    check("9g. a card of the item that was made after his note, changed after it, or that he wrote on after it is named AFTER HIS NOTE and not written (exit 3)",
          codeg2 == 3 and ids(docg2) == [Q2, Q3] and all("NOT ANSWERED %s: AFTER HIS NOTE\n" % s[0] in outg2 for s in sib)
          and docg2["ops"][0]["append"]["notes"][0]["text"] == COPY and "not answered 3 (AFTER HIS NOTE 3)" in outg2, (codeg2, outg2))
    codeg3, outg3, docg3 = ans(all_board(status="william"), chat("g3"), "--card", Q1, "--from-note", regs=empty)
    ag3 = applied(all_board(status="william"), docg3 or {})
    check("9g. when he pressed plain Post - that card is still on his turn and his note is the last word on it - one more op moves it to Claude, with no note",
          codeg3 == 0 and (docg3 or {}).get("ops") == [answer_op(q, COPY, C1) for q in (Q2, Q3)] + [{"op": "update", "collection": "items", "id": Q1, "set": {"status": "claude"}}]
          and all(ba.turn_of(ag3[q]) == "claude" for q in (Q1, Q2, Q3)) and [n["text"] for n in ag3[Q1]["notes"]] == [ALLTXT]
          and "ALSO %s -> Claude's turn, no note added" % Q1 in outg3 and "(3 ops)" in outg3, (codeg3, outg3))
    not_all = [ans(all_board(notes=[nt("William", t, T0)]), chat("g4"), "--card", Q1, "--from-note", regs=empty)
               for t in ("All set, thanks", "All I need is the EOB", "Allow the claim again", "write off all of it", "ALL")]
    check("9g. 'All set, thanks', 'All I need is the EOB' and a note that does not begin with the word (or says nothing after it) are no batch answers: exit 5, nothing written",
          all(c == 5 and "card %s carries no ALL note of his" % Q1 in o and d is None for c, o, d in not_all), not_all)
    replied = all_board(status="william", notes=[nt("William", ALLTXT, T0), nt("Claude", "Wrote this one off; the others next.", "2026-12-10T10:00:00Z")])
    codeh1, outh1, doch1 = ans(replied, chat("h1"), "--card", Q1, "--from-note", regs=empty)
    cancelled = all_board(notes=[nt("William", ALLTXT, T0), nt("William", "wait - not yet", "2026-12-10T11:00:00Z")])
    codeh2, outh2, newh2 = ans(cancelled, chat("h2"), "--card", Q1, "--from-note", regs=empty)
    twinned = all_board(status="william", notes=[nt("William", ALLTXT, T0), nt("Claude", TWIN, "2026-12-10T10:00:00Z")])
    codeh3, outh3, doch3 = ans(twinned, chat("h3"), "--card", Q1, "--from-note", regs=empty)
    check("9g2. a reply of Claude's after his ALL note does not cancel it - the other cards are answered and that card gets no status op; a later note of his own cancels it (exit 5); "
          "a twin note after it changes nothing",
          codeh1 == 0 and ids(doch1) == [Q2, Q3] and codeh2 == 5 and newh2 is None and "carries no ALL note of his" in outh2
          and codeh3 == 0 and ids(doch3) == [Q2, Q3, Q1] and "append" not in doch3["ops"][2], (codeh1, outh1, codeh2, outh2, codeh3, outh3))
    check("9g2. a note `answer` wrote for him is never an ALL note, even when his words begin with 'all'; the ALL note is his NEWEST note, whatever Claude wrote after it",
          fn.all_note({"notes": [nt("William", "all write off" + TAG_A, C1)]}) is None and fn.all_note({"notes": [nt("William", "all write off", C1)]}) is not None
          and fn.all_note({"notes": [nt("William", "ALL: write off", T0), nt("Claude", "Done.", C1)]})["at"] == T0 and fn.all_note({"notes": [nt("Claude", "ALL write off", T0)]}) is None)
    again = ans(all_board(), chat("g"), "--card", Q1, "--from-note", regs=empty)                   # the same command over the same read and the same file
    nextday = applied(all_board(), docg1 or {}); nextday[Q2]["status"] = "william"                # one of them is handed back later: its state time is the board read - later than his note, for good
    check("9g2. run twice, the second run answers nothing (exit 5, the file as it was) - and a card handed back later is never covered by that old note again",
          again[0] == 5 and open(chat("g"), "rb").read() == g_was != b"" and fn.all_targets(nextday, Q1, E2)[1:] == ([], [(Q2, "AFTER HIS NOTE")]), (again[0], again[1], fn.all_targets(nextday, Q1, E2)[1:]))

    # ---------- 9h build names an ALL note that was not carried out
    bh = all_board(notes=[nt("William", ALLTXT, T0), nt("Claude", TWIN, "2026-12-10T10:00:00Z")])      # Post -> Claude, and a twin note newer than his
    bh["solo-1"] = card(patient=lf("SOLOTEST", "SAM"), amdid="9000017", status="claude", need="Your call: one card only.", amount=40, updated=T0,
                        notes=[nt("William", "ALL of it can go - write off", T0)])
    ih, bfh, run_h = read_as("read_h", bh), os.path.join(d9, "run_h", "board_updates_H.json"), os.path.join(d9, "run_h")
    build_h = lambda stamp: cli("build", "--items", ih, "--file", bfh, "--stamp", stamp, "--asof", C1, "--out-dir", run_h, "--register-dir", os.path.join(run_h, "registers"))
    codeb1, outb1 = build_h("H1")
    regh = json.load(open(os.path.join(run_h, "registers", "board_turn_H1.json"))) if os.path.exists(os.path.join(run_h, "registers", "board_turn_H1.json")) else {"checks": {}}
    CMD = "`python3 %s answer --card %s --from-note --items %s --file %s --asof %s`" % (HELPER, Q1, ih, bfh, C1)
    check("9h. build names an ALL note that was not carried out - before its CHECK unanswered lines, with the command to run - and exits 3; an ALL note on a one-card item raises nothing",
          codeb1 == 3 and outb1.count("CHECK ALL not applied") == 1
          and ("CHECK ALL not applied: card %s - William's note of %s begins with ALL and 2 other card(s) of the same item are still on his turn: BEFORE you reply on that card run %s, "
               "then act on every card it lists and build again\n" % (Q1, T0, CMD)) in outb1
          and 0 < outb1.find("CHECK ALL not applied") < outb1.find("CHECK unanswered: card %s " % Q1) and "CHECK unanswered: card solo-1 " in outb1
          and regh["checks"].get("all_note") == [{"charts": ["9000003"], "noted": T0, "others": 2}], (codeb1, outb1))
    codea, outa = cli("answer", "--card", Q1, "--from-note", "--items", ih, "--file", bfh, "--asof", C1)      # the command build printed
    codeb2, outb2 = build_h("H2"); doc_h = json.load(open(bfh))
    seen_h = applied(bh, doc_h); seen_h[Q1]["notes"].append(nt("Claude", "Wrote off all three with the code.", "2026-12-10T16:00:00Z"))
    rh3 = fn.build(seen_h, f(C2, [], asof=C2), stamp="H3", now=N2)
    check("9h. after the command ran the file holds its ops and that CHECK is gone; the card with the ALL note stays under CHECK unanswered - a twin note newer than his on it - "
          "until a note of Claude's follows",
          codea == 0 and ids(doc_h) == [Q2, Q3] and codeb2 == 3 and "CHECK ALL not applied" not in outb2 and all("CHECK unanswered: card %s " % q in outb2 for q in (Q1, Q2, Q3))
          and sorted(x["card"] for x in rh3["checks"]["unanswered"]) == [Q2, Q3, "solo-1"] and rh3["checks"]["all_note"] == [], (codea, outa, codeb2, outb2, rh3["checks"]))

    # ---------- 9n a run file the board has not loaded yet (--waiting)
    regs_n = os.path.join(d9, "regs_n")
    b0 = {q: json.loads(json.dumps(b9[q])) for q in (Q1, Q2)}
    reg_file(regs_n, fn.build(b0, f(E0, [], asof=E0), stamp=S0, now=N0)["register"])               # the evening before: item 201 = two cards
    made = board_ops.plan_new_row([dict(c, id=k) for k, c in b0.items()], dict(b9[Q3], id=Q3), now="2026-12-10T00:45:00Z")      # this evening's run cards a third visit ...
    F1 = f("2026-12-10T00:50:00Z", made + [{"op": "update", "collection": "items", "id": Q1, "set": {"status": "claude"},
                                              "append": {"notes": [nt("Claude", fn.SWEEP_BACK + "the claim is back with the payer.", E1)]}}], asof=E1)      # ... and takes one off his turn
    reg_file(regs_n, fn.build(b0, F1, stamp=S1, now=N1, prev=fn.prev_items([regs_n], S1))["register"])      # its email: item 201 = the card that stayed and the new one
    f1 = os.path.join(d9, "inbox", "board_updates_%s.json" % S1); os.makedirs(os.path.dirname(f1)); json.dump(F1, open(f1, "w")); f1_was = open(f1, "rb").read()
    coden1, outn1, newn1 = ans(b0, chat("n"), "--item", 201, "--text", SAID, "--dry", regs=regs_n)          # the board has not loaded that file: the read is still b0
    check("9n. a card that exists only in an earlier run's file the board has not loaded is named NOT IN THIS READ, with the hint to name that file",
          coden1 == 3 and "NOT ANSWERED %s: NOT IN THIS READ\n" % Q3 in outn1 and fn.WAITING_HINT + "\n" in outn1 and "--waiting <file>" in fn.WAITING_HINT and newn1 is None, (coden1, outn1))
    coden2, outn2, docn = ans(b0, chat("n"), "--item", 201, "--text", SAID, "--waiting", f1, regs=regs_n)
    brd = json.loads(json.dumps(b0)); ba.apply_files(brd, [("2026-12-10T00:50:00Z", "the run's file", F1), ("2026-12-10T14:10:00Z", "the chat's file", docn or {})], NOW9)
    check("9n. with --waiting <that file> the card is answered by an update op; applied in the board's own order - that file, then this one - it ends on Claude's turn with his note; "
          "the waiting file is not rewritten",
          coden2 == 0 and (docn or {}).get("ops") == [answer_op(q, SAID + "  [his answer to item 201 of the e-mail of run %s - one answer for 2 card(s)]" % S1, C1) for q in (Q2, Q3)]
          and ba.turn_of(brd[Q3]) == "claude" and fn.last_note(brd[Q3])["who"] == "William" and ba.turn_of(brd[Q2]) == "claude" and open(f1, "rb").read() == f1_was
          and "NOT IN THIS READ" not in outn2 and "NEW SINCE" not in outn2, (coden2, outn2))
    coden3, outn3, _ = ans(b0, chat("n3"), "--item", 201, "--run", S0, "--text", SAID, "--waiting", f1, "--dry", regs=regs_n)
    check("9n. a card that waiting file took off his turn is OFF HIS TURN, and the card it made is NEW SINCE for the email of the evening before",
          coden3 == 0 and "OFF HIS TURN %s\n" % Q1 in outn3 and "ANSWER %s " % Q2 in outn3 and "NEW SINCE %s $161\n" % Q3 in outn3, (coden3, outn3))
    codew, outw = cli("groups", "--items", read_as("read_n", b0), "--waiting", f1, "--register-dir", regs_n)
    codew0, outw0 = cli("groups", "--items", read_as("read_n", b0), "--register-dir", regs_n)
    check("9n. groups --waiting lists the card that file made and not the one it took off his turn",
          codew == 0 == codew0 and "ITEM 201 | decision | 2 cards $322 | chart 9000003 | DENIAL BCBS PR204 | DOS %s..%s | cards: %s %s | choices: %s\n" % (D2, D3, Q2, Q3, DEN) in outw
          and "| cards: %s %s |" % (Q1, Q2) in outw0 and open(f1, "rb").read() == f1_was, (outw, outw0))

    # ---------- 9i an old read, 9j dry
    codei, outi, newi = ans(b9, chat("i"), "--item", 202, "--text", SAID, asof="2026-12-10T00:45:00Z")
    codei2, outi2 = cli("answer", "--item", 202, "--text", SAID, "--items", read_as("read", b9), "--file", chat("i"), "--register-dir", regs9)
    check("9i. a board read older than the email the number is read from is refused (exit 5) - and so is a file that carries no time of the board read",
          codei == 5 and "is older than the e-mail of run %s" % S1 in outi and newi is None and codei2 == 5 and "pass --asof <iso time of the board read>" in outi2
          and not os.path.exists(chat("i")), (codei, outi, codei2, outi2))
    codej, outj, newj = ans(b9, chat("j"), "--item", 202, "--text", SAID, "--dry")
    check("9j. --dry prints what it would do and writes no file",
          codej == 0 and newj is None and outj.count("ANSWER ") == 3 and "RESULT answer (--dry: nothing written): 3 card(s), $483 would be handed to Claude" in outj, (codej, outj))
    codej2, outj2 = cli("answer", "--item", 202, "--text", SAID, "--items", read_as("no_cards", {}), "--file", chat("j"), "--asof", C1, "--register-dir", regs9)
    codej3, outj3 = cli("groups", "--items", read_as("no_cards", {}), "--register-dir", regs9)
    check("9j. a board read with no card in it ends BOARD NOT READ (exit 4) for answer and for groups, and nothing is written",
          codej2 == 4 == codej3 and "RESULT answer: BOARD NOT READ" in outj2 and "RESULT groups: BOARD NOT READ" in outj3 and not os.path.exists(chat("j")), (codej2, outj2, codej3, outj3))

    # ---------- 9k cards written by hand, and the queue's card without a chart number
    regs_k = os.path.join(d9, "regs_k"); X2 = "denial-x-8290112"
    bk = dict(qcard("", v, patient="chart", row={"amount": 0}) for v in (8290111, 8290112, 8290113))
    bk["alpha-1"] = hand(PA, 9000001, FS_NEED, 421)
    bk["tango-1"] = hand(lf("TANGOTEST", "TESS"), 9000006, TA, 50); bk["tango-2"] = hand(lf("TANGOTEST", "TESS"), 9000006, TB, 50)      # two items with one chart, kind and dollars
    ek = fn.build(bk, f(E0, [], asof=E0), stamp=S0, now=N0); reg_file(regs_k, ek["register"]); nk = numbers(ek)
    reg_file(regs_k, fn.build(bk, f(E1, [], asof=E1), stamp=S1, now=N1, prev=fn.prev_items([regs_k], S1))["register"])       # two emails hold every number
    codek1, outk1, dock1 = ans(bk, chat("k1"), "--item", nk["alpha-1"], "--text", SAID, regs=regs_k)
    codek2, outk2, newk2 = ans(bk, chat("k2"), "--item", nk["tango-1"], "--text", SAID, regs=regs_k)
    check("9k. a card written by hand is found by its charts, kind and dollars; two live cards for one row are AMBIGUOUS and not written",
          codek1 == 0 and ids(dock1) == ["alpha-1"] and len(set(nk.values())) == 6 and codek2 == 5 and newk2 is None
          and "NOT ANSWERED tango-1: AMBIGUOUS\n" in outk2 and "NOT ANSWERED tango-2: AMBIGUOUS\n" in outk2, (codek1, outk1, codek2, outk2))
    gone = json.loads(json.dumps(bk)); gone["tango-2"]["status"] = "claude"
    codek3, outk3, newk3 = ans(gone, chat("k3"), "--item", nk["tango-2"], "--text", SAID, regs=regs_k)
    check("9k. ... and so is the one that is left when its twin of another item has gone: the number of the card that left never answers the card that stayed",
          codek3 == 5 and newk3 is None and "NOT ANSWERED tango-1: AMBIGUOUS\n" in outk3, (codek3, outk3))
    codek4, outk4, dock4 = ans(bk, chat("k4"), "--item", nk[X2], "--text", SAID, regs=regs_k)
    check("9k. the queue's card without a chart number is found by its own id: its number answers that card only, never AMBIGUOUS, and two emails that both hold it agree",
          codek4 == 0 and ids(dock4) == [X2] and "AMBIGUOUS" not in outk4 and "ITEM %d (e-mail of run %s): decision - chart - - 1 card, $0\n" % (nk[X2], S1) in outk4, (codek4, outk4))

    # ---------- 9l a wrong id creates nothing, 9m groups
    brd_l = {"alpha-1": json.loads(json.dumps(b9["alpha-1"]))}; res_l = ba.apply_file(brd_l, doc, NOW9)
    check("9l. the ops are update ops: on a board without that card each fails alone and no card is created",
          len(doc["ops"]) == 3 and all(o["op"] == "update" for o in doc["ops"]) and res_l["failed"] == 3 and res_l["new"] == 0 and sorted(brd_l) == ["alpha-1"], res_l)
    regs_m = os.path.join(d9, "regs_m"); SMALL, X0 = "denial-9000004-8290041", "denial-x-8290120"
    bm0 = dict(b9); bm0.update([qcard(9000004, 8290041, patient=PB, row={"amount": 12}), qcard("", 8290120, patient="chart", row={"amount": 0})])
    em = fn.build(bm0, f(E1, [], asof=E1), stamp=S1, now=N1); reg_file(regs_m, em["register"]); nm = numbers(em)
    bm = json.loads(json.dumps(bm0)); bm["india-1"] = hand(lf("INDIATEST", "IDA"), 9000009, "FACESHEET OR CARD NEEDED ($210): one hospital visit.", 210)
    bm["golf-1"] = hand(lf("GOLFTEST", "GUS"), 9000007, TB, 20)                                    # two cards no email has listed yet
    im, ghost, m_was = read_as("read_m", bm), chat("m_not_there"), sorted(os.listdir(regs_m))
    pm = subprocess.run([sys.executable, HELPER, "groups", "--items", im, "--file", ghost, "--register-dir", regs_m], capture_output=True, text=True, cwd=d9)
    want_m = ["ITEM %d | facesheet | 1 card $421 | chart 9000001 | cards: alpha-1 | choices: write off / leave for now" % nm["alpha-1"],
              "ITEM new | facesheet | 1 card $210 | chart 9000009 | cards: india-1 | choices: write off / leave for now",
              "ITEM %d | decision | 1 card $12 | chart 9000004 | DENIAL BCBS PR204 | DOS %s | cards: %s | choices: %s" % (nm[SMALL], D1, SMALL, DEN),
              "ITEM %d | decision | 1 card $0 | chart - | cards: %s | choices: write off / leave for now" % (nm[X0], X0),
              "ITEM new | decision | 1 card $20 | chart 9000007 | cards: golf-1 | choices: write off / leave for now",
              "ITEM %d | decision | 3 cards $483 | chart 9000003 | DENIAL BCBS PR204 | DOS %s..%s | cards: %s %s %s | choices: %s" % (nm[Q1], D1, D3, Q1, Q2, Q3, DEN),
              "RESULT groups: 8 cards on his turn in 6 items, $1,146 - 4 carry a number of an e-mail, 2 are new (answer those with --card)"]
    check("9m. groups prints one ITEM line per item - its number or 'new', chart numbers, codes, dollars and the card ids, never a patient name - and writes nothing",
          pm.returncode == 0 and pm.stdout.split("\n")[:7] == want_m and sorted(nm[k] for k in ("alpha-1", SMALL, X0, Q1)) == [201, 202, 203, 204]
          and not any(t in pm.stdout for t in ("ALPHATEST", "BRAVOTEST", "QUEUETEST", "INDIATEST", "GOLFTEST")) and not os.path.exists(ghost) and sorted(os.listdir(regs_m)) == m_was,
          pm.stdout + pm.stderr[-300:])
    codeu, outu = cli("groups", "--items", im, "--register-dir", regs_m, "--under", 25)
    check("9m. --under 25 lists only the decision items under $25, then their numbers in one line",
          codeu == 0 and outu.split("\n")[:5] == [want_m[2], want_m[3], want_m[4],
                                                  "UNDER $25: 3 items, 3 cards, $32 - numbers: %d,%d (and 1 new: answer those with --card)" % (nm[SMALL], nm[X0]), want_m[6]], outu)
    codev, outv, docv = ans(bm, chat("m"), "--item", "%d,%d" % (nm[SMALL], nm[X0]), "--text", SAID, regs=regs_m)
    check("9m. the numbers that line gives are answered in one command - each number on its own, with its own tag",
          codev == 0 and [(o["id"], o["append"]["notes"][0]["text"]) for o in (docv or {}).get("ops") or []]
          == [(k, SAID + "  [his answer to item %d of the e-mail of run %s - one answer for 1 card(s)]" % (nm[k], S1)) for k in (SMALL, X0)], (codev, outv))

# ---------- (6) the mirror's markers
mirror = open(os.path.join(ROOT, "tools", "mirror", "mirror.py")).read()
check("6. the mirror refuses an older copy of facesheets_needed.py", ('FACESHEETS_NEEDED_VERSION = "%s"' % fn.FACESHEETS_NEEDED_VERSION) in mirror)
check("6. the mirror refuses an older copy of board_apply.py", ('BOARD_APPLY_VERSION = "%s"' % ba.BOARD_APPLY_VERSION) in mirror)

print("FAILS: " + (", ".join(FAILS) if FAILS else "none"))
sys.exit(1 if FAILS else 0)
