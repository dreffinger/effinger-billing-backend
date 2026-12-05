#!/usr/bin/env python3
# PLAIN ENGLISH (self-test, 12/5/2026) - proves offline that board_direct packs a run's waiting board files the way the board page
#   would apply them: oldest first, William's newer word kept, notes only added, new cards created, the registry recording each
#   file, old files skipped, and a file the page must decide (a charge-facility badge) stopping the direct apply for it and every
#   later file. Made-up cards only - no patient data.   Run: python3 tools/selftest/test_board_direct.py
import json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers"))
import board_direct as bd
FAILS = []
def check(n, c):
    print(("ok   " if c else "FAIL ") + n); (c or FAILS.append(n))

NOW = "2026-12-05T23:00:00Z"
def f(title, created, ops, asof=None):
    b = {"schema": "irb-board-updates/1", "created": created, "ops": ops}
    if asof: b["asof"] = asof
    return title, created, b

def run(files, rows, vers=None, registry=None, now=NOW):
    d = tempfile.mkdtemp(); man = []
    for i, (title, created, body) in enumerate(files):
        json.dump(body, open(os.path.join(d, title), "w")); man.append({"id": "F%d" % i, "title": title, "createdTime": created})
    return bd.plan(d, man, rows, vers or {}, registry, now, "test")

rows = {"a": {"status": "claude", "need": "old", "notes": [{"who": "Claude", "text": "n1", "at": "2026-12-01T00:00:00Z"}], "stateAt": "2026-12-01T00:00:00Z"},
        "b": {"status": "william", "need": "his", "notes": [{"who": "William", "text": "done it", "at": "2026-12-04T10:00:00Z"}], "stateAt": "2026-12-01T00:00:00Z"}}
files = [f("board_updates_2026-12-03T0040Z.json", "2026-12-03T00:50:00Z", [
            {"op": "upsert", "id": "a", "set": {"status": "william", "need": "new ask"}, "append": {"notes": [{"who": "Claude", "text": "n2", "at": "2026-12-03T00:40:00Z"}]}},
            {"op": "upsert", "id": "b", "set": {"status": "william", "need": "re-ask"}, "append": {"notes": [{"who": "Claude", "text": "nb", "at": "2026-12-03T00:40:00Z"}]}},
            {"op": "upsert", "id": "c", "set": {"patient": "[name]", "status": "william", "need": "face sheet", "amount": 100}}]),
         f("board_updates_2026-12-04T0040Z.json", "2026-12-04T00:50:00Z", [
            {"op": "upsert", "id": "a", "append": {"notes": [{"who": "Claude", "text": "n2", "at": "2026-12-03T00:40:00Z"}]}}])]
writes, reg, s, done, left = run(files, rows, {"a": 3, "b": 7})
w = {x[0]["doc_id"]: x for x in writes}
check("two files applied, none left", s["files_applied"] == 2 and s["files_left_for_page"] == 0)
check("card a: status/need applied, note added once", w["a"][1]["status"] == "william" and w["a"][1]["need"] == "new ask" and [n["text"] for n in w["a"][1]["notes"]] == ["n1", "n2"])
check("card a: update pinned to the version read", w["a"][0] == {"op": "update", "collection": "items", "doc_id": "a", "if_version": 3})
check("card b: William acted after the file - his need kept, the note still lands", "need" not in w["b"][1] and any(n["text"] == "nb" for n in w["b"][1]["notes"]) and s["held_for_newer_word"] == 1)
check("card c: new card is a set with board defaults", w["c"][0]["op"] == "set" and w["c"][1]["status"] == "william" and w["c"][1]["dob"] == "" and w["c"][1]["stateAt"] == "2026-12-03T00:50:00Z")
check("only changed fields travel in an update", "patient" not in w["a"][1] and "updated" in w["a"][1])
check("registry records both files, no lastCheck", set(reg[1]["applied"]) == {"F0", "F1"} and "lastCheck" not in reg[1] and reg[1]["lastDirect"] == NOW)
check("summary counts his turn and dollars", s["on_williams_turn_after"] == 3 and s["dollars_on_his_turn_touched"] == 100.0)

writes2, reg2, s2, _, _ = run(files, rows, registry={"applied": {"F0": {"title": "x"}, "F1": {"title": "y"}}})
check("files already in the registry are not applied again", s2["files_applied"] == 0 and not writes2 and reg2 is None)

old = [f("board_updates_2026-11-20T0040Z.json", "2026-11-20T00:50:00Z", [{"op": "upsert", "id": "a", "set": {"status": "done"}}])]
_, reg3, s3, _, _ = run(old, {"a": dict(rows["a"])})
check("a file older than 10 days is recorded as skipped, never applied", s3["files_expired"] == 1 and s3["cards_changed"] == 0 and "older than" in reg3[1]["applied"]["F0"]["error"])

badge = [f("board_updates_2026-12-03T0040Z.json", "2026-12-03T00:50:00Z", [{"op": "upsert", "id": "a", "set": {"chargefac": {"name": "X"}}}]),
         f("board_updates_2026-12-04T0040Z.json", "2026-12-04T00:50:00Z", [{"op": "upsert", "id": "a", "set": {"status": "done"}}])]
w4, reg4, s4, _, left4 = run(badge, {"a": dict(rows["a"])})
check("a charge-facility file stops the direct apply for it and every later file", s4["files_applied"] == 0 and s4["files_left_for_page"] == 2 and not w4 and reg4 is None)

ask = [f("board_updates_2026-12-03T0040Z.json", "2026-12-03T00:50:00Z", [{"op": "update", "id": "zz", "set": {"status": "done"}}])]
_, _, s5, _, _ = run(ask, {})
check("an op that fails (update of a missing card) leaves the file for the page", s5["files_applied"] == 0 and s5["files_left_for_page"] == 1 and "failed" in s5["stop_reason"])

print("ALL OK" if not FAILS else "FAILED: %d" % len(FAILS)); sys.exit(1 if FAILS else 0)
