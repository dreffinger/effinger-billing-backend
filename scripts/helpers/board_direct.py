#!/usr/bin/env python3
# PLAIN ENGLISH (board_direct - the billing run puts its own board updates on the Insurance Refresh Board, 12/5/2026)
# Why: since 9/12 every run dropped its board changes into Drive 'board inbox' as board_updates_<stamp>.json and only the board
#   PAGE applied them - when William opened it. Unopened from 11/28 to 12/5, 22 files (436 changes, 123 new cards, about 28 thousand
#   dollars on cards for William) waited a week, and the morning 'face sheets needed' e-mail (read from the board) could not list
#   them. The page also skips any file older than 10 days, so a long gap loses changes for good.
# What it does: the same apply rules as the page (scripts/helpers/board_apply.py, proved by tools/selftest/test_facesheets_needed.py
#   and test_board_direct.py) are run HERE on the cards the run read, and the result is packed as ArtifactData batch files the run
#   sends to the board itself. Each changed card is written as an `update` of only the fields that changed, pinned to the version
#   the run read (if William touched the card since, the write is refused and the file stays for the page). New cards are `set`.
#   The board's registry (meta/drive_sync) records each file as applied, exactly as the page does, so the page never applies it
#   again and the next run trashes it.
# Never: touches AMD, Drive or the board itself (the run sends the batch files); applies a file the page would refuse; writes
#   `lastCheck` (that stays the page's own "last opened" stamp). Prints counts only - no names.
# Stops, leaving the rest for the page, at the first waiting file that carries something only the page decides: a charge-facility
#   badge (chargefac), a collection other than items, or an op that fails. Files are applied oldest first, so nothing is skipped over.
# Usage:
#   python3 board_direct.py plan --inbox DIR --manifest inbox.json --rows ROWS --registry REG.json --out OUTDIR [--now ISO] [--source TEXT]
#     inbox.json  = [{"id": "<drive file id>", "title": "board_updates_....json", "createdTime": "<iso>"}, ...] (the Drive listing)
#     DIR         = the waiting files, each saved under its title
#     ROWS        = the current cards the files touch: a JSON file {"<id>": {"data": {...}, "version": N}} or a folder of <id>.json
#                   (either shape per card: {"data":..., "version":...} or the bare card); a card not given is treated as new
#     REG.json    = the board's meta/drive_sync document: {"data": {...}, "version": N} (or the bare document)
#   It writes OUTDIR/writes_board_N.json (cards) and OUTDIR/writes_board_registry.json (send LAST, only after every card batch
#   answered ok), OUTDIR/plan.json, and prints one line.
import argparse, copy, datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_apply as ba

MAX_AGE_DAYS = 10            # the page's own limit (boards/templates/tracker.html)
BATCH_MAX = 50
PAGE_ONLY_KEYS = ("chargefac",)


def _unwrap(v):
    if isinstance(v, dict) and isinstance(v.get("data"), dict) and set(v) <= {"data", "version", "id", "updatedAt", "exists"}:
        return v["data"], v.get("version")
    return v, None


def load_rows(path):
    rows, vers = {}, {}
    if not path:
        return rows, vers
    if os.path.isdir(path):
        for root, _, files in os.walk(path):
            for f in files:
                if f.endswith(".json"):
                    d, v = _unwrap(json.load(open(os.path.join(root, f), encoding="utf-8")))
                    rid = (d or {}).get("id") or f[:-5]
                    rows[rid] = d; vers[rid] = v
    else:
        for rid, raw in json.load(open(path, encoding="utf-8")).items():
            d, v = _unwrap(raw); rows[rid] = d; vers[rid] = v
    return rows, vers


def file_ok_for_direct(body):
    if not isinstance(body, dict) or not str(body.get("schema") or "").startswith("irb-board-updates/") or not isinstance(body.get("ops"), list):
        return "not an irb-board-updates file"
    for op in body["ops"]:
        if not isinstance(op, dict):
            return "an op is not an object"
        if str(op.get("collection") or "items") != "items":
            return "an op for collection " + str(op.get("collection"))
        for part in (op.get("set"), op.get("data")):
            if isinstance(part, dict) and any(k in part for k in PAGE_ONLY_KEYS):
                return "a charge-facility badge (the page decides those)"
    return None


def plan(inbox_dir, manifest, rows, vers, registry, now, source):
    reg = copy.deepcopy(registry or {})
    applied = reg.get("applied") if isinstance(reg.get("applied"), dict) else {}
    cutoff = ba.tms(now) - MAX_AGE_DAYS * 864e5
    before = copy.deepcopy(rows)
    files = sorted([m for m in manifest if str(m.get("title", "")).startswith("board_updates_") and str(m.get("title", "")).endswith(".json")],
                   key=lambda m: (str(m.get("createdTime") or ""), str(m.get("title") or "")))
    done, expired, left, stop_reason, totals = [], [], [], "", {"ops": 0, "kept": 0, "stale": 0, "new": 0, "failed": 0}
    for m in files:
        fid = m["id"]
        if fid in applied:
            continue
        if stop_reason:
            left.append(m["title"]); continue
        t = ba.tms(m.get("createdTime"))
        if t and t < cutoff:
            applied[fid] = {"title": m["title"], "at": now, "ops": 0, "failed": 0,
                            "error": "skipped - older than %d days, so it cannot speak for a row now" % MAX_AGE_DAYS, "by": source}
            expired.append(m["title"]); continue
        try:
            body = json.load(open(os.path.join(inbox_dir, m["title"]), encoding="utf-8"))
        except Exception as e:
            stop_reason = "%s unreadable (%s)" % (m["title"], str(e)[:60]); left.append(m["title"]); continue
        why = file_ok_for_direct(body)
        if why:
            stop_reason = "%s: %s" % (m["title"], why); left.append(m["title"]); continue
        trial = copy.deepcopy(rows)
        r = ba.apply_file(trial, body, now, m.get("createdTime"))
        if r["failed"]:
            stop_reason = "%s: %d op(s) failed (%s)" % (m["title"], r["failed"], "; ".join(r["errors"][:2])); left.append(m["title"]); continue
        rows.clear(); rows.update(trial)
        entry = {"title": m["title"], "at": now, "ops": r["ops"], "failed": 0, "by": source}
        for k in ("kept", "stale"):
            if r[k]:
                entry[k] = r[k]
        applied[fid] = entry
        done.append(m["title"])
        for k in totals:
            totals[k] += r.get(k, 0)
    writes, new_ids, changed_ids = [], [], []
    for rid in sorted(rows):
        after, prev = rows[rid], before.get(rid)
        if prev is None:
            writes.append(({"op": "set", "collection": "items", "doc_id": rid}, after)); new_ids.append(rid); continue
        diff = {k: v for k, v in after.items() if ba.canon(prev.get(k)) != ba.canon(v)}
        if not diff:
            continue
        w = {"op": "update", "collection": "items", "doc_id": rid}
        if vers.get(rid) is not None:
            w["if_version"] = vers[rid]
        writes.append((w, diff)); changed_ids.append(rid)
    reg["applied"] = applied
    reg["lastDirect"] = now
    reg_write = None
    if done or expired:
        reg_write = ({"op": "update" if registry else "set", "collection": "meta", "doc_id": "drive_sync"}, {"applied": applied, "lastDirect": now})
        if registry and registry.get("__version") is not None:
            reg_write[0]["if_version"] = registry["__version"]
    summary = {"files_applied": len(done), "files_expired": len(expired), "files_left_for_page": len(left), "stop_reason": stop_reason,
               "cards_new": len(new_ids), "cards_changed": len(changed_ids), "ops": totals["ops"], "kept": totals["kept"],
               "held_for_newer_word": totals["stale"],
               "on_williams_turn_after": sum(1 for rid in set(new_ids) | set(changed_ids) if ba.turn_of(rows[rid]) == "william"),
               "dollars_on_his_turn_touched": round(sum(ba.amount_of(rows[rid].get("amount")) for rid in set(new_ids) | set(changed_ids)
                                                        if ba.turn_of(rows[rid]) == "william"), 2)}
    return writes, reg_write, summary, done, left


def pack(writes, reg_write, out):
    os.makedirs(os.path.join(out, "docs"), exist_ok=True)
    for f in os.listdir(out):
        if f.startswith("writes_board_") and f.endswith(".json"):
            os.remove(os.path.join(out, f))
    names, cur, n = [], [], 0
    def flush():
        nonlocal cur, n
        if cur:
            n += 1; name = "writes_board_%d.json" % n
            json.dump(cur, open(os.path.join(out, name), "w", encoding="utf-8"), indent=0); names.append(name); cur = []
    for w, body in writes:
        fn = os.path.join(out, "docs", "%s__%s.json" % (w["collection"], w["doc_id"]))
        json.dump(body, open(fn, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
        e = dict(w); e["file_path"] = fn; cur.append(e)
        if len(cur) >= BATCH_MAX:
            flush()
    flush()
    if reg_write:
        w, body = reg_write
        fn = os.path.join(out, "docs", "meta__drive_sync.json")
        json.dump(body, open(fn, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
        e = dict(w); e["file_path"] = fn
        json.dump([e], open(os.path.join(out, "writes_board_registry.json"), "w", encoding="utf-8"), indent=0)
        names.append("writes_board_registry.json")
    return names


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan"])
    ap.add_argument("--inbox", required=True); ap.add_argument("--manifest", required=True)
    ap.add_argument("--rows"); ap.add_argument("--registry")
    ap.add_argument("--out", required=True); ap.add_argument("--now"); ap.add_argument("--source", default="backend run (direct)")
    a = ap.parse_args(argv)
    now = a.now or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = json.load(open(a.manifest, encoding="utf-8"))
    rows, vers = load_rows(a.rows)
    registry = None
    if a.registry and os.path.exists(a.registry):
        d, v = _unwrap(json.load(open(a.registry, encoding="utf-8")))
        registry = dict(d or {}); registry["__version"] = v
    writes, reg_write, summary, done, left = plan(a.inbox, manifest, rows, vers, {k: v for k, v in (registry or {}).items() if k != "__version"} if registry else None, now, a.source)
    if registry and reg_write and registry.get("__version") is not None:
        reg_write[0]["if_version"] = registry["__version"]
    names = pack(writes, reg_write, a.out)
    summary["batch_files"] = names
    json.dump(summary, open(os.path.join(a.out, "plan.json"), "w", encoding="utf-8"), indent=1)
    print("BOARD DIRECT: %(files_applied)d file(s) to apply, %(files_expired)d expired, %(files_left_for_page)d left for the page; "
          "%(cards_new)d new card(s), %(cards_changed)d changed, %(held_for_newer_word)d held for William's newer word; "
          "%(on_williams_turn_after)d on his turn ($%(dollars_on_his_turn_touched).2f)" % summary
          + (" | stopped at " + summary["stop_reason"] if summary["stop_reason"] else "")
          + (" | batches: " + ", ".join(names) if names else " | nothing to write"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
