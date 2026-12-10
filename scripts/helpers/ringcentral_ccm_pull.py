# PLAIN ENGLISH (everything on the practice's RingCentral account, kept for the CCM notes - William 12/10/2026: "collect all the data on
#   that account for ccm"; 11/12/2026: "find all supporting documentation and add it later as a dated addendum ... once we get records
#   dated back and access to those on ring central").
# Decides: nothing about a note or a charge. Copies the account's communication history out of RingCentral into the workspace, each item
#   once, for every extension of the account:
#   - faxes, received AND sent, with each fax's PDF;
#   - the call log (every call, the account's whole log), with each call's recording when --recordings is given, and RingCentral's AI
#     notes / transcript of a recorded call when --ringsense is given and the account's plan has them (a 403 / 404 is counted, not an error);
#   - voicemail, with the audio and RingCentral's transcription;
#   - text messages (SMS / MMS, with any picture).
#   Why it cannot wait: RingCentral does not keep these for good (its message store keeps the newest faxes - 200 / 30 days on an account
#   with its HIPAA setting on - and recordings and the call log age out too). What is not copied out is lost.
# Then `docs` turns what was copied into database documents for Neon (source 'ccm', collections faxes, calls, voicemails, texts - the
#   ccm.* views in tools/db/ccm_schema.sql), loaded with `neon_db.py load-docs --src <out> --source ccm`. A call, voicemail or text is
#   matched to a chart only by a telephone number that belongs to ONE chart (--phones, a map built from the charts); a fax is never
#   matched by its number (a facility's fax line serves many patients) - faxes are filed by reading them (census_inputs / the hub).
#   Matched items are the candidates for the dated supporting-documents addenda of the CCM notes; this helper writes no note and no addendum.
# Where things go: the workspace only (ccm/ringcentral/<kind>/ - each item's RingCentral record as JSON next to its files) and
#   registers/ringcentral_ccm.json (ids already copied, so each item is fetched once and a run that is cut off keeps what it has).
#   Patient data (names in faxes, numbers, recordings) never goes into the repository; the run copies the folder to Drive and Neon.
# Never: changes anything in RingCentral (every request but the sign-in is a GET - no delete, no "mark as read"); prints a key, a token,
#   a telephone number or a name (counts and message ids only); talks to AdvancedMD.
# Pace: RingCentral limits 'heavy' requests (the call log, recordings, attachments) to about 10 a minute - a pause of --pause seconds
#   (default 6.5) between them; a 429 is waited out. A run stops itself after --max-minutes (default 50) and the next run goes on.
# NOT YET RUN AGAINST THE LIVE ACCOUNT (12/10/2026): RingCentral API access is still waiting on their support (ringcentral_api.py).
#   Proven on a stand-in: tools/selftest/test_ringcentral_ccm_pull.py. The first real run is `list`, which downloads nothing.
# Usage (workspace = BILLING_WORKSPACE, else /home/claude/unbilled):
#   python3 ringcentral_ccm_pull.py list  [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--kinds fax,call,voicemail,sms]   counts only
#   python3 ringcentral_ccm_pull.py fetch [--since ..] [--until ..] [--kinds ..] [--recordings] [--ringsense] [--max-minutes 50]
#   python3 ringcentral_ccm_pull.py docs  --out <dir> [--phones <chart phone map .json>]
# Exit: 0 done, 2 usage, 3 network closed, 4 no RingCentral key, 5 sign-in refused, 6 RingCentral answered an error.
import os, sys, re, json, time, hashlib, datetime, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ringcentral_api as rc

EXT_PATH = "/restapi/v1.0/account/~/extension"
MSG_PATH = "/restapi/v1.0/account/~/extension/%s/message-store"
CALL_PATH = "/restapi/v1.0/account/~/call-log"
RINGSENSE_PATH = "/ai/ringsense/v1/public/accounts/~/domains/pbx/records/%s/insights"
KINDS = ("fax", "call", "voicemail", "sms")
MSG_TYPE = {"fax": "Fax", "voicemail": "VoiceMail", "sms": "SMS"}
FIRST_DAY = "2023-01-01"            # the CCM history in Neon starts January 2023
EXT = {"application/pdf": ".pdf", "audio/mpeg": ".mp3", "audio/wav": ".wav", "audio/x-wav": ".wav", "text/plain": ".txt",
       "image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif", "application/json": ".json"}


def _now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def _digits(s): return re.sub(r"\D", "", str(s or ""))
def _ten(n):
    d = _digits(n)
    return d[1:] if len(d) == 11 and d.startswith("1") else d


def store(): return os.path.join(rc.workspace(), "ccm", "ringcentral")
def reg_path(): return os.path.join(rc.workspace(), "registers", "ringcentral_ccm.json")


def load_reg():
    try:
        with open(reg_path()) as f: j = json.load(f)
    except Exception: j = {}
    if not isinstance(j.get("items"), dict): j = {"schema": "ringcentral-ccm/1", "items": {}}
    for k in KINDS: j["items"].setdefault(k, {})
    j.setdefault("about", "RingCentral items copied for CCM (ringcentral_ccm_pull.py, William 12/10/2026): kind -> message / call id -> "
                          "files and SHA-256 - ids only, no telephone number, no name")
    return j


def save_reg(j):
    p = reg_path(); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f: json.dump(j, f, indent=1, sort_keys=True)
    os.replace(p + ".tmp", p)


def _iso_day(s, default):
    s = s or default
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): raise ValueError(s)
    return s


def extensions(client):
    """every extension of the account (id, type) - message stores are per extension"""
    return [{"id": str(r["id"]), "type": str(r.get("type") or "")} for r in client.pages(EXT_PATH, {"perPage": 1000}, "the account's extensions")
            if r.get("id") is not None]


def _listing(client, kind, exts, since, until):
    """(extension id or None, record) for every item of a kind in the window"""
    if kind == "call":
        for r in client.pages(CALL_PATH, {"view": "Detailed", "dateFrom": since + "T00:00:00Z", "dateTo": until + "T23:59:59Z", "perPage": 1000},
                              "the account's call log"):
            if r.get("id") is not None: yield None, r
        return
    for e in exts:
        try:
            for r in client.pages(MSG_PATH % e["id"], {"messageType": MSG_TYPE[kind], "dateFrom": since + "T00:00:00Z", "dateTo": until + "T23:59:59Z"},
                                  "the %s messages of an extension" % kind):
                if r.get("id") is not None: yield e["id"], r
        except rc.RCError as x:
            # an extension type without a message store (a park location, an IVR menu) answers 403/404: skip it, keep the others
            if " 403" in x.line or " 404" in x.line: continue
            raise


def _save_bytes(folder, name, data):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as f: f.write(data)
    return name


def fetch_item(client, kind, ext, r, opts, sleep, counts):
    """copy one item: its record as JSON and its files -> register row"""
    rid = re.sub(r"[^0-9A-Za-z_\-]", "", str(r["id"]))
    folder = os.path.join(store(), kind); files = []; shas = {}
    for i, a in enumerate(r.get("attachments") or []):
        if not (isinstance(a, dict) and a.get("uri")): continue
        sleep(opts["pause"])
        st, ct, data = client.download(a["uri"])
        if st != 200 or not data: counts["attachment not downloaded"] = counts.get("attachment not downloaded", 0) + 1; continue
        ctype = str(a.get("contentType") or ct or "").split(";")[0].strip().lower()
        name = "%s_%d%s" % (rid, i + 1, EXT.get(ctype, ".bin"))
        files.append(_save_bytes(folder, name, data)); shas[name] = hashlib.sha256(data).hexdigest()
    if kind == "call" and opts["recordings"] and isinstance(r.get("recording"), dict) and r["recording"].get("contentUri"):
        sleep(opts["pause"])
        st, ct, data = client.download(r["recording"]["contentUri"])
        if st == 200 and data:
            name = "%s_recording%s" % (rid, EXT.get(str(ct).split(";")[0].strip().lower(), ".mp3"))
            files.append(_save_bytes(folder, name, data)); shas[name] = hashlib.sha256(data).hexdigest(); counts["recordings"] = counts.get("recordings", 0) + 1
        else: counts["recording not downloaded"] = counts.get("recording not downloaded", 0) + 1
    if kind == "call" and opts["ringsense"] and isinstance(r.get("recording"), dict) and r["recording"].get("id") is not None:
        sleep(opts["pause"])
        st, hd, data = client.request("GET", RINGSENSE_PATH % re.sub(r"\D", "", str(r["recording"]["id"])))
        if st == 200 and data:
            name = "%s_ai_notes.json" % rid
            files.append(_save_bytes(folder, name, data)); shas[name] = hashlib.sha256(data).hexdigest(); counts["AI notes"] = counts.get("AI notes", 0) + 1
        else: counts["AI notes not available (HTTP %s)" % st] = counts.get("AI notes not available (HTTP %s)" % st, 0) + 1
    rec = dict(r); rec["_extension"] = ext; rec["_copied_at"] = _now()
    _save_bytes(folder, "%s.json" % rid, json.dumps(rec, indent=1, sort_keys=True).encode())
    return rid, {"at": str(r.get("creationTime") or r.get("startTime") or ""), "files": files, "sha256": shas, "copied": _now()}


def run_fetch(client, kinds, since, until, opts, sleep, live, clock=time.monotonic):
    reg = load_reg(); counts = {}; start = clock(); stopped = False
    exts = extensions(client) if any(k != "call" for k in kinds) else []
    counts["extensions"] = len(exts)
    for kind in kinds:
        seen = new = 0
        for ext, r in _listing(client, kind, exts, since, until):
            seen += 1
            rid = re.sub(r"[^0-9A-Za-z_\-]", "", str(r["id"]))
            if rid in reg["items"][kind]: continue
            if not live: new += 1; continue
            if clock() - start > opts["max_seconds"]: stopped = True; break
            rid, row = fetch_item(client, kind, ext, r, opts, sleep, counts)
            reg["items"][kind][rid] = row; save_reg(reg); new += 1        # after EVERY item: a run that is cut off keeps what it has
        counts[kind] = {"in window": seen, ("copied" if live else "not yet copied"): new}
        if stopped: break
    return counts, stopped


# ---------------------------------------------------------------- database documents for Neon (source 'ccm')
def load_phones(path):
    """{ten-digit number: chart} for numbers that belong to ONE chart; a number shared by two charts matches nobody"""
    if not path: return {}
    with open(path) as f: j = json.load(f)
    pairs = []
    if isinstance(j, dict): pairs = [(k, v) for k, v in j.items()]
    else: pairs = [(x.get("phone"), x.get("chart")) for x in j if isinstance(x, dict)]
    by = {}
    for ph, chart in pairs:
        t = _ten(ph)
        if len(t) == 10 and chart: by.setdefault(t, set()).add(str(chart))
    return {k: next(iter(v)) for k, v in by.items() if len(v) == 1}


def _party(rec, direction):
    side = rec.get("from") if direction == "Inbound" else ((rec.get("to") or [{}])[0] if isinstance(rec.get("to"), list) else rec.get("to"))
    side = side or {}
    return side.get("phoneNumber") or side.get("extensionNumber") or ""


def _files(row): return ["ccm/ringcentral/%s" % f for f in row.get("files") or []]


def build_docs(reg, phones):
    """-> {collection: {doc_id: body}}"""
    out = {"faxes": {}, "calls": {}, "voicemails": {}, "texts": {}}
    for kind, items in reg["items"].items():
        for rid, row in items.items():
            p = os.path.join(store(), kind, "%s.json" % rid)
            try:
                with open(p) as f: rec = json.load(f)
            except Exception: continue
            direction = str(rec.get("direction") or "")
            other = _party(rec, direction)
            chart = phones.get(_ten(other)) if kind != "fax" else None
            at = str(rec.get("creationTime") or rec.get("startTime") or "")
            base = {"rc_id": rid, "direction": direction, "extension": rec.get("_extension"), "files": [kind + "/" + f for f in row.get("files") or []],
                    "chart": chart, "month": at[:7] or None}
            if kind == "fax":
                pdf = next((f for f in row.get("files") or [] if f.endswith(".pdf")), None)
                tos = rec.get("to") if isinstance(rec.get("to"), list) else []
                out["faxes"][rid] = dict(base, received_at=at, **{"from": (rec.get("from") or {}).get("phoneNumber"),
                                                                   "to": ",".join(str(t.get("phoneNumber") or "") for t in tos if isinstance(t, dict)),
                                                                   "pages": rec.get("faxPageCount"), "sha256": (row.get("sha256") or {}).get(pdf),
                                                                   "file": ("ccm/ringcentral/fax/" + pdf) if pdf else None, "kind": None,
                                                                   "status": rec.get("messageStatus")})
            elif kind == "call":
                rcd = rec.get("recording") if isinstance(rec.get("recording"), dict) else None
                out["calls"][rid] = dict(base, start=at, duration=rec.get("duration"), result=rec.get("result"), type=rec.get("type"),
                                         **{"from": (rec.get("from") or {}).get("phoneNumber"), "to": (rec.get("to") or {}).get("phoneNumber") if isinstance(rec.get("to"), dict) else None},
                                         recorded=bool(rcd), recording_file=next(("ccm/ringcentral/call/" + f for f in row.get("files") or [] if "_recording" in f), None),
                                         ai_notes_file=next(("ccm/ringcentral/call/" + f for f in row.get("files") or [] if f.endswith("_ai_notes.json")), None))
            elif kind == "voicemail":
                txt = None
                for f in row.get("files") or []:
                    if f.endswith(".txt"):
                        try:
                            with open(os.path.join(store(), kind, f), encoding="utf-8", errors="replace") as fh: txt = fh.read()[:20000]
                        except Exception: pass
                out["voicemails"][rid] = dict(base, received_at=at, duration=rec.get("vmDuration"), **{"from": (rec.get("from") or {}).get("phoneNumber")},
                                              transcript=txt, audio_file=next(("ccm/ringcentral/voicemail/" + f for f in row.get("files") or [] if f.endswith((".mp3", ".wav"))), None))
            elif kind == "sms":
                tos = rec.get("to") if isinstance(rec.get("to"), list) else []
                out["texts"][rid] = dict(base, at=at, text=str(rec.get("subject") or "")[:5000], **{"from": (rec.get("from") or {}).get("phoneNumber"),
                                         "to": ",".join(str(t.get("phoneNumber") or "") for t in tos if isinstance(t, dict))})
    return out


def write_docs(docs, out):
    n = 0
    for coll, items in docs.items():
        if not items: continue
        d = os.path.join(out, coll); os.makedirs(d, exist_ok=True)
        for doc_id, body in items.items():
            with open(os.path.join(d, "%s.json" % doc_id), "w") as f: json.dump(body, f, indent=1, sort_keys=True)
            n += 1
    return n


def main(argv, http=None, sleep=None, clock=None):
    ap = argparse.ArgumentParser(prog="ringcentral_ccm_pull.py")
    ap.add_argument("cmd", choices=["list", "fetch", "docs"])
    ap.add_argument("--since"); ap.add_argument("--until"); ap.add_argument("--kinds", default=",".join(KINDS))
    ap.add_argument("--recordings", action="store_true"); ap.add_argument("--ringsense", action="store_true")
    ap.add_argument("--pause", type=float, default=6.5); ap.add_argument("--max-minutes", type=float, default=50)
    ap.add_argument("--out"); ap.add_argument("--phones")
    try: a = ap.parse_args(argv)
    except SystemExit: return 2
    if a.cmd == "docs":
        if not a.out: print("usage: ringcentral_ccm_pull.py docs --out <dir> [--phones <map>]"); return 2
        phones = load_phones(a.phones)
        docs = build_docs(load_reg(), phones)
        n = write_docs(docs, a.out)
        matched = sum(1 for c in docs.values() for b in c.values() if b.get("chart"))
        print("RESULT ringcentral_ccm docs: %d document(s) -> %s (%s); %d matched to a chart by a number of one chart (%d numbers known) - load with: "
              "python3 tools/db/neon_db.py load-docs --src %s --source ccm" % (n, a.out, ", ".join("%s %d" % (k, len(v)) for k, v in docs.items()), matched, len(phones), a.out))
        return 0
    kinds = [k.strip() for k in a.kinds.split(",") if k.strip()]
    if not kinds or any(k not in KINDS for k in kinds): print("ringcentral_ccm: --kinds is a list of %s" % ",".join(KINDS)); return 2
    try:
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        since = _iso_day(a.since, FIRST_DAY); until = _iso_day(a.until, today)
    except ValueError: print("ringcentral_ccm: --since / --until are days written YYYY-MM-DD"); return 2
    sl = sleep or time.sleep
    opts = {"pause": a.pause, "recordings": a.recordings, "ringsense": a.ringsense, "max_seconds": a.max_minutes * 60}
    try:
        client = rc.Client(http=http, sleep=sl).sign_in()
        counts, stopped = run_fetch(client, kinds, since, until, opts, sl, live=(a.cmd == "fetch"), clock=clock or time.monotonic)
    except rc.RCError as e:
        print(e.line); return e.code
    parts = []
    for k in kinds:
        if isinstance(counts.get(k), dict): parts.append("%s %s" % (k, ", ".join("%s %d" % kv for kv in counts[k].items())))
    extra = ["%s %d" % (k, v) for k, v in counts.items() if not isinstance(v, dict) and k != "extensions"]
    print("RESULT ringcentral_ccm %s %s..%s: %d extension(s); %s%s%s" % (a.cmd, since, until, counts.get("extensions", 0), "; ".join(parts) or "nothing",
          ("; " + ", ".join(extra)) if extra else "", "; STOPPED at --max-minutes - the next run goes on" if stopped else ("" if a.cmd == "fetch" else " [list - nothing downloaded]")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
