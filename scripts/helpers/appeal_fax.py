# PLAIN ENGLISH (appeal letters by fax through the practice's RingCentral number - William 12/10/2026: "i want you to be able to send
#   faxes with the appeals that we do for insurance denials").
# His answers of 12/10/2026 (multiple choice, the recommended option each time):
#   1. WHO SENDS: Claude drafts the appeal (Drive 'appeals' + a Gmail draft to him, as since 11/26/2026); he signs it and says "fax it" -
#      the "Fax the signed appeal" button on the Working Denials board, or a `fax` command filed for him from chat. The next run faxes it.
#      NOTHING IS FAXED WITHOUT HIS "fax it": this helper only sends for a `fax` command in the board's queue, by William, still queued.
#   2. FAX NUMBERS: a saved list of each payer's appeals fax number (practices/ehpa/registers/appeal_fax_numbers.json - payers' business
#      numbers, no patient). A number read from a denial letter or a payer's website goes in as PENDING; it is used only after he confirms
#      it the first time (`numbers confirm`). A pending or unknown number holds the fax and asks him on the board.
#   3. AFTER IT GOES THROUGH: the RingCentral record of the fax and the pages RingCentral sent are saved next to the letter
#      (outbox/appeals/<visit>/ - the run copies them to Drive 'appeals'), the command is marked done with "appeal faxed <date>", and the
#      30-day follow-up starts by itself (the same register as his 'sent' note - work_queue_appeals.json - so work_queue.py follows up).
# Decides: whether a queued "fax it" can go now (a confirmed number, the signed letter on hand, not already faxed) and nothing else.
# The cover sheet: one page made here (to the payer's appeals department, from the practice, the claim number, date of service, amount
#   and page count, and a confidentiality notice) - sent as the first page, so the faxed packet and the copy kept for proof are the same.
# Never: faxes a command that is not William's or not queued; faxes to a number he has not confirmed; faxes the same letter (same
#   SHA-256) to the same number twice after it went through (a failed fax is NOT retried by itself - he says "fax it" again); prints a
#   key or a full telephone number of a patient; writes a patient name anywhere (the queue carries ids, codes and dollars only). Dry by
#   default: nothing is sent without --live.
# NOT YET RUN AGAINST THE LIVE ACCOUNT (12/10/2026): RingCentral API access is still waiting on their support (see ringcentral_api.py).
#   Proven on a stand-in: tools/selftest/test_appeal_fax.py.
# Usage (workspace = BILLING_WORKSPACE, else /home/claude/unbilled):
#   python3 appeal_fax.py numbers list
#   python3 appeal_fax.py numbers propose <carrier> <fax number> --payer "<name>" --source "<where it was read>"
#   python3 appeal_fax.py numbers confirm <carrier> [--by William]          his first-time OK of a pending number
#   python3 appeal_fax.py plan  --commands <queued commands .json>           what would go now and what waits (nothing sent)
#   python3 appeal_fax.py run   --commands <queued commands .json> [--live]  fax every ready "fax it" (dry without --live)
#   python3 appeal_fax.py check [--live]                                      read the status of faxes sent; on success the proof + follow-up
#   Every command that reads or sends writes outbox/appeals/appeal_fax_updates_<stamp>.json: {"schema":"wd-board-updates/1", "ops": [...]}
#   for the run to put in its denials_updates file (one op per command: status, result line).
# Exit: 0 done, 2 usage, 3 network closed, 4 no RingCentral key, 5 sign-in refused, 6 RingCentral answered an error.
import os, sys, re, json, glob, hashlib, datetime, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ringcentral_api as rc

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NUMBERS = os.path.join(REPO, "practices", "ehpa", "registers", "appeal_fax_numbers.json")
FAX_PATH = "/restapi/v1.0/account/~/extension/~/fax"
MSG_PATH = "/restapi/v1.0/account/~/extension/~/message-store/%s"
WAIT_DAYS = 30                                  # the follow-up (work_queue.py WAIT_DAYS)
SUCCESS = {"Sent", "Delivered"}                 # RingCentral messageStatus of a fax that went through
FAILED = {"SendingFailed", "DeliveryFailed"}
PRACTICE = {"name": "North Florida Senior Care", "legal": "Effinger Health PA", "npi": "1629515325"}


def _today(): return datetime.date.today()
def _now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def _stamp(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
def _digits(s): return re.sub(r"\D", "", str(s or ""))
def _key(carrier): return re.sub(r"[^A-Z0-9]", "", str(carrier or "").upper())


def _load(p, default):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return default


def _save(p, j):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as f: json.dump(j, f, indent=1, sort_keys=True)
    os.replace(tmp, p)


def _sha(b): return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- the payers' appeals fax numbers
def load_numbers(path=None):
    j = _load(path or NUMBERS, {})
    if not isinstance(j.get("payers"), dict):
        j = {"schema": "appeal-fax-numbers/1", "payers": {}}
    j.setdefault("about", "Each payer's appeals fax number (William 12/10/2026): a number read from a denial letter or a payer's site is "
                          "'pending' until William confirms it the first time; appeal_fax.py faxes only to a 'confirmed' number. "
                          "Payers' business numbers only - no patient.")
    return j


def propose(numbers, carrier, fax, payer="", source=""):
    k = _key(carrier); num = rc.e164(fax)
    if not k or not num: return "numbers: a carrier and a US fax number are needed"
    cur = numbers["payers"].get(k)
    if cur and cur.get("fax") == num: return "numbers: %s already has %s (%s)" % (k, num, cur.get("status"))
    if cur and cur.get("status") == "confirmed":
        cur.setdefault("other_numbers_seen", [])
        if num not in cur["other_numbers_seen"]: cur["other_numbers_seen"].append(num)
        cur["other_seen_at"] = _now(); cur["other_seen_source"] = source[:200]
        return ("numbers: %s keeps its confirmed %s - %s (read from %s) is noted for William; it is used only if he confirms it "
                "with `numbers confirm %s --fax %s`" % (k, cur["fax"], num, source or "?", k, num))
    numbers["payers"][k] = {"payer": payer or (cur or {}).get("payer") or k, "fax": num, "status": "pending", "source": source[:200], "proposed_at": _now()}
    return "numbers: %s %s saved as PENDING - William confirms it the first time it is used" % (k, num)


def confirm(numbers, carrier, by="William", fax=None):
    k = _key(carrier); cur = numbers["payers"].get(k)
    if not cur: return "numbers: no number saved for %s" % k
    if fax:
        num = rc.e164(fax)
        if not num: return "numbers: %s is not a US fax number" % fax
        cur["previous_fax"] = cur.get("fax"); cur["fax"] = num
        cur["other_numbers_seen"] = [n for n in cur.get("other_numbers_seen") or [] if n != num]
    cur.update({"status": "confirmed", "confirmed_by": by, "confirmed_at": _now()})
    return "numbers: %s %s CONFIRMED by %s" % (k, cur["fax"], by)


# ---------------------------------------------------------------- the cover sheet (one PDF page, standard library only)
def _pdf_text(s):
    s = str(s).encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def cover_pdf(lines):
    """a one-page letter-size PDF; lines = [(size, text)] top to bottom"""
    y = 740; ops = ["BT"]
    for size, text in lines:
        if text == "": y -= 10; continue
        ops.append("/F%s %d Tf 1 0 0 1 60 %d Tm (%s) Tj" % ("2" if size >= 14 else "1", size, y, _pdf_text(text)))
        y -= int(size * 1.5)
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"]
    out = b"%PDF-1.4\n"; offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return out


def pdf_pages(b):
    """how many pages a PDF says it has (its /Type /Page objects); 1 when it cannot tell"""
    n = len(re.findall(rb"/Type\s*/Page(?![s\w])", b or b""))
    return n or 1


def cover_lines(cmd, payer, fax, letter_pages):
    total = letter_pages + 1
    amt = cmd.get("amt")
    try: amt = "$%.2f" % float(amt)
    except Exception: amt = str(amt or "-")
    return [(18, "FAX - APPEAL / REQUEST FOR RECONSIDERATION"), (10, ""),
            (12, "To: %s - Appeals / Reconsideration Department" % payer),
            (12, "Fax: %s" % fax), (10, ""),
            (12, "From: %s (%s)" % (PRACTICE["name"], PRACTICE["legal"])),
            (12, "Group NPI: %s" % PRACTICE["npi"]),
            (12, "Date sent: %s" % _today().strftime("%m/%d/%Y")), (10, ""),
            (12, "Claim number (ICN): %s" % (cmd.get("icn") or "see the enclosed letter")),
            (12, "Date of service: %s" % (cmd.get("dos") or "see the enclosed letter")),
            (12, "Billed amount in question: %s" % amt),
            (12, "Practice reference: visit %s" % _digits(cmd.get("visitid"))),
            (12, "Pages, this cover included: %d" % total), (10, ""),
            (11, "Enclosed: the signed appeal letter and its supporting documents."),
            (11, "Please reply to the practice's address on the letter."), (10, ""),
            (9, "CONFIDENTIAL: this fax contains protected health information meant only for the payer named above. If you received it"),
            (9, "in error, please notify the sender by telephone and destroy every page. Any other use or disclosure is prohibited.")]


# ---------------------------------------------------------------- the register of faxes sent (workspace; visit ids and payers only)
def reg_path(): return os.path.join(rc.workspace(), "registers", "appeal_faxes.json")


def load_reg():
    j = _load(reg_path(), {})
    if not isinstance(j.get("faxes"), dict): j = {"schema": "appeal-faxes/1", "faxes": {}}
    j.setdefault("about", "Appeals faxed through RingCentral (appeal_fax.py, William 12/10/2026): visit id -> each fax sent - the command, "
                          "the payer, the last four digits of the number, RingCentral's message id, the letter's SHA-256, the status")
    return j


def letter_for(visit, cmd):
    """the signed letter of a visit: the command's own file, else outbox/appeals/<visit>/ - a PDF whose name says signed (newest)"""
    if cmd.get("file"):
        p = cmd["file"] if os.path.isabs(cmd["file"]) else os.path.join(rc.workspace(), cmd["file"])
        return p if os.path.isfile(p) else None
    d = os.path.join(rc.workspace(), "outbox", "appeals", visit)
    c = [p for p in glob.glob(os.path.join(d, "*.pdf")) if "signed" in os.path.basename(p).lower()
         and not os.path.basename(p).lower().startswith(("fax_", "cover"))]
    return max(c, key=os.path.getmtime) if c else None


def _op(cmd_id, status, result):
    return {"op": "update", "collection": "commands", "id": cmd_id, "set": {"status": status, "result": result, "doneAt": _now()}}


def plan(commands, numbers, reg):
    """each queued 'fax it' -> (cmd, verdict, details); verdicts READY, ASK-NUMBER, NO-NUMBER, NO-LETTER, ALREADY, NOT-WILLIAMS"""
    out = []
    for c in commands:
        if not isinstance(c, dict) or str(c.get("command")) != "fax" or str(c.get("status") or "queued") != "queued": continue
        cid = str(c.get("id") or ""); vid = _digits(c.get("visitid")); k = _key(c.get("carrier"))
        if str(c.get("by") or "") != "William":
            out.append((c, "NOT-WILLIAMS", {"line": "a fax command not filed by William - nothing faxed"})); continue
        if not vid:
            out.append((c, "NO-LETTER", {"line": "the command names no visit"})); continue
        letter = letter_for(vid, c)
        if not letter:
            out.append((c, "NO-LETTER", {"line": "no signed appeal letter found for visit %s (Drive 'appeals' -> outbox/appeals/%s/, a PDF named ...signed...)" % (vid, vid)})); continue
        with open(letter, "rb") as f: data = f.read()
        p = numbers["payers"].get(k)
        if not p:
            out.append((c, "NO-NUMBER", {"line": "no appeals fax number saved for %s - read it from the denial letter or the payer's site, then `appeal_fax.py numbers propose`" % (k or "this payer")})); continue
        if p.get("status") != "confirmed":
            out.append((c, "ASK-NUMBER", {"line": "%s appeals fax %s is not confirmed yet (from %s) - William: confirm this number on the card and the next run faxes it" % (p.get("payer") or k, p.get("fax"), p.get("source") or "?")})); continue
        sha = _sha(data)
        done = [x for x in reg["faxes"].get(vid, []) if x.get("sha256") == sha and x.get("to") == rc.last4(p["fax"]) and x.get("status") in ("faxed", "queued")]
        if done:
            x = done[-1]
            out.append((c, "ALREADY", {"line": "this letter was already %s to %s on %s (RingCentral message %s) - not sent again" % ("faxed" if x["status"] == "faxed" else "sent and is waiting for RingCentral", p.get("payer") or k, (x.get("sent_at") or "")[:10], x.get("message_id"))})); continue
        out.append((c, "READY", {"letter": letter, "data": data, "sha": sha, "fax": p["fax"], "payer": p.get("payer") or k, "carrier": k,
                                 "line": "ready: visit %s to %s appeals fax %s" % (vid, p.get("payer") or k, rc.last4(p["fax"]))}))
    return out


def send_one(client, c, d, reg):
    vid = _digits(c.get("visitid"))
    letter_pages = pdf_pages(d["data"])
    cover = cover_pdf(cover_lines(c, d["payer"], d["fax"], letter_pages))
    folder = os.path.join(rc.workspace(), "outbox", "appeals", vid); os.makedirs(folder, exist_ok=True)
    meta = {"to": [{"phoneNumber": d["fax"]}], "faxResolution": "High", "coverIndex": 0}
    st, ans = client.post_multipart(FAX_PATH, [("json", None, "application/json", json.dumps(meta).encode()),
                                               ("attachment", "cover.pdf", "application/pdf", cover),
                                               ("attachment", os.path.basename(d["letter"]), "application/pdf", d["data"])])
    row = {"command": str(c.get("id") or ""), "carrier": d["carrier"], "payer": d["payer"], "to": rc.last4(d["fax"]), "sha256": d["sha"],
           "letter": os.path.basename(d["letter"]), "pages": letter_pages + 1, "sent_at": _now()}
    if st in (200, 201) and ans.get("id") is not None:
        row.update({"message_id": str(ans["id"]), "status": "queued", "rc_status": str(ans.get("messageStatus") or "")})
        with open(os.path.join(folder, "cover_%s.pdf" % row["message_id"]), "wb") as f: f.write(cover)
        reg["faxes"].setdefault(vid, []).append(row); _save(reg_path(), reg)
        return row, _op(row["command"], "working", "fax handed to RingCentral %s: %s appeals fax %s, %d pages (RingCentral message %s) - the next run confirms it went through"
                        % (row["sent_at"][:10], d["payer"], row["to"], row["pages"], row["message_id"]))
    row.update({"status": "failed", "error": "HTTP %s %s" % (st, rc._safe(ans.get("errorCode") or ans.get("message"), 80))})
    reg["faxes"].setdefault(vid, []).append(row); _save(reg_path(), reg)
    return row, _op(row["command"], "done", "the fax was NOT sent - RingCentral refused it (%s). William: say 'fax it' again, or send it by portal" % row["error"])


def mark_followup(vid, day):
    """the same register as William's 'sent' note (work_queue.py sent): the 30-day follow-up starts"""
    p = os.path.join(rc.workspace(), "registers", "work_queue_appeals.json")
    j = _load(p, {}) or {}
    j.setdefault("about", "Appeals William marked 'sent' on their board cards (visit ids and dates only) - each starts a 30-day follow-up (work_queue.py, William 11/26/2026)")
    j.setdefault("sent", {})[vid] = {"sent": day, "by": "appeal_fax.py - faxed through RingCentral (William 12/10/2026)"}
    _save(p, j)
    return (datetime.date.fromisoformat(day) + datetime.timedelta(days=WAIT_DAYS)).isoformat()


def check(client, reg, live=True):
    """the status of every fax still 'queued' -> board ops; success = proof saved + follow-up started; failure = his card again"""
    ops, lines = [], []
    for vid, rows in sorted(reg["faxes"].items()):
        for row in rows:
            if row.get("status") != "queued" or not row.get("message_id"): continue
            if not live:
                lines.append("would check visit %s RingCentral message %s" % (vid, row["message_id"])); continue
            j = client.get_json(MSG_PATH % row["message_id"], what="the fax's status")
            status = str(j.get("messageStatus") or "")
            errs = sorted({str(t.get("faxErrorCode")) for t in j.get("to") or [] if isinstance(t, dict) and t.get("faxErrorCode")})
            row["checked_at"] = _now(); row["rc_status"] = status
            folder = os.path.join(rc.workspace(), "outbox", "appeals", vid); os.makedirs(folder, exist_ok=True)
            if status in SUCCESS:
                day = (str(j.get("lastModifiedTime") or j.get("creationTime") or "")[:10]) or _today().isoformat()
                with open(os.path.join(folder, "fax_confirmation_%s.json" % row["message_id"]), "w") as f:
                    json.dump(j, f, indent=1, sort_keys=True)
                got = 0
                for a in j.get("attachments") or []:
                    if isinstance(a, dict) and a.get("uri") and "pdf" in str(a.get("contentType") or "").lower():
                        st, ct, data = client.download(a["uri"], "application/pdf")
                        if st == 200 and data:
                            with open(os.path.join(folder, "fax_sent_%s_%d.pdf" % (row["message_id"], got + 1)), "wb") as f: f.write(data)
                            got += 1
                due = mark_followup(vid, day)
                row.update({"status": "faxed", "faxed_at": day, "followup_due": due, "proof_files": got + 1})
                res = ("appeal faxed %s to %s appeals fax %s, %s pages (RingCentral message %s, status %s); the RingCentral record%s saved in Drive "
                       "'appeals' / %s; 30-day follow-up due %s" % (day, row.get("payer"), row.get("to"), row.get("pages"), row["message_id"], status,
                                                                      " and the pages sent are" if got else " is", vid, due))
                ops.append(_op(row.get("command") or "", "done", res)); lines.append("FAXED visit %s: %s" % (vid, res))
            elif status in FAILED:
                row.update({"status": "failed", "error": "%s%s" % (status, (" " + ",".join(errs)) if errs else "")})
                res = ("the appeal fax to %s (fax %s) did NOT go through (%s) - nothing was re-sent. William: say 'fax it' again, or send it by portal"
                       % (row.get("payer"), row.get("to"), row["error"]))
                ops.append(_op(row.get("command") or "", "done", res)); lines.append("FAILED visit %s: %s" % (vid, res))
            else:
                lines.append("still sending: visit %s RingCentral message %s status %s" % (vid, row["message_id"], status or "?"))
    if live: _save(reg_path(), reg)
    return ops, lines


def _updates_file(ops, stamp):
    if not ops: return None
    p = os.path.join(rc.workspace(), "outbox", "appeals", "appeal_fax_updates_%s.json" % stamp)
    _save(p, {"schema": "wd-board-updates/1", "source": "appeal_fax.py %s" % stamp, "created": _now(), "ops": ops})
    return p


def _commands(path):
    j = _load(path, None)
    if isinstance(j, dict): j = j.get("documents") or j.get("results") or j.get("records") or []
    rows = []
    for x in j or []:
        if isinstance(x, dict) and isinstance(x.get("data"), dict):
            d = dict(x["data"]); d.setdefault("id", x.get("id")); rows.append(d)
        elif isinstance(x, dict): rows.append(x)
    return rows


def main(argv, http=None, sleep=None):
    ap = argparse.ArgumentParser(prog="appeal_fax.py")
    ap.add_argument("cmd", choices=["numbers", "plan", "run", "check"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--commands"); ap.add_argument("--live", action="store_true")
    ap.add_argument("--payer", default=""); ap.add_argument("--source", default=""); ap.add_argument("--by", default="William")
    ap.add_argument("--fax", default=None); ap.add_argument("--numbers", default=NUMBERS); ap.add_argument("--stamp", default=None)
    try: a = ap.parse_args(argv)
    except SystemExit: return 2
    stamp = a.stamp or _stamp()
    numbers = load_numbers(a.numbers)
    if a.cmd == "numbers":
        sub = (a.rest or ["list"])[0]
        if sub == "list":
            for k, p in sorted(numbers["payers"].items()):
                print("%-10s %-30s %s %s%s" % (k, (p.get("payer") or "")[:30], p.get("fax"), p.get("status"),
                                               ("  (also seen: %s)" % ", ".join(p["other_numbers_seen"])) if p.get("other_numbers_seen") else ""))
            print("RESULT appeal_fax numbers: %d payer(s), %d confirmed" % (len(numbers["payers"]), sum(1 for p in numbers["payers"].values() if p.get("status") == "confirmed")))
            return 0
        if sub == "propose" and len(a.rest) >= 3: line = propose(numbers, a.rest[1], a.rest[2], a.payer, a.source)
        elif sub == "confirm" and len(a.rest) >= 2: line = confirm(numbers, a.rest[1], a.by, a.fax)
        else: print("usage: appeal_fax.py numbers list | propose <carrier> <fax> --payer .. --source .. | confirm <carrier> [--by William] [--fax N]"); return 2
        if "saved" in line or "CONFIRMED" in line or "noted" in line: _save(a.numbers, numbers)
        print(line); return 0 if line.startswith("numbers: ") and "needed" not in line and "no number" not in line else 2
    reg = load_reg()
    if a.cmd == "check":
        try:
            client = rc.Client(http=http, sleep=sleep)
            if a.live: client.sign_in()
            ops, lines = check(client, reg, live=a.live)
        except rc.RCError as e: print(e.line); return e.code
        for l in lines: print(l)
        p = _updates_file(ops, stamp)
        print("RESULT appeal_fax check: %d fax(es) settled%s%s" % (len(ops), (" -> %s" % p) if p else "", "" if a.live else " [dry - nothing read]"))
        return 0
    if not a.commands: print("usage: appeal_fax.py %s --commands <queued commands .json>" % a.cmd); return 2
    rows = plan(_commands(a.commands), numbers, reg)
    ops = []; sent = 0; counts = {}
    client = None
    for c, verdict, d in rows:
        counts[verdict] = counts.get(verdict, 0) + 1
        cid = str(c.get("id") or "")
        if verdict == "READY" and a.cmd == "run" and a.live:
            try:
                if client is None: client = rc.Client(http=http, sleep=sleep).sign_in()
                row, op = send_one(client, c, d, reg)
            except rc.RCError as e:
                print(e.line); _updates_file(ops, stamp); return e.code
            ops.append(op); sent += row.get("status") == "queued"
            print("%s visit %s: %s" % ("SENT" if row.get("status") == "queued" else "REFUSED", _digits(c.get("visitid")), op["set"]["result"]))
            continue
        print("%s visit %s: %s" % (verdict, _digits(c.get("visitid")), d["line"]))
        if verdict == "ALREADY": ops.append(_op(cid, "done", d["line"]))
        elif verdict == "NOT-WILLIAMS": ops.append(_op(cid, "done", d["line"]))
        elif verdict in ("ASK-NUMBER", "NO-NUMBER", "NO-LETTER") and (a.cmd == "run" and a.live):
            ops.append(_op(cid, "working", "waiting: " + d["line"]))
    p = _updates_file(ops, stamp) if (a.cmd == "run" and a.live) else None
    print("RESULT appeal_fax %s: %d queued fax command(s) - %s%s%s" % (a.cmd, len(rows), ", ".join("%s %d" % kv for kv in sorted(counts.items())) or "none",
          ("; %d handed to RingCentral" % sent) if a.cmd == "run" and a.live else " [dry - nothing sent]", (" -> %s" % p) if p else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
