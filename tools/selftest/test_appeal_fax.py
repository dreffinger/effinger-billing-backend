#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test, 12/10/2026 - rewritten after the review the same day): appeal letters faxed through the practice's
#   RingCentral number (scripts/helpers/appeal_fax.py, with ringcentral_api.py).
# Decides: nothing. Proves, on a stand-in RingCentral and invented visits only, William's three answers of 12/10/2026 and the review's fixes:
#   - nothing is faxed without his "fax it": only a queued `fax` command filed by William, only with --live, and each command once;
#   - the letter faxed is the visit's own signed letter, addressed to the command's payer (the naming rule); its file name goes nowhere;
#   - a payer's number is used only after he confirms those digits; a second number never replaces the first;
#   - every try is on record before RingCentral is asked; a lost answer is found in RingCentral's sent faxes or ruled 'not sent'; the same
#     letter is never faxed twice to a number; a refused or failed fax is never sent again by itself;
#   - a command that waits stays queued and goes out on the run after its reason is gone; the board's lines come from one place, in a file
#     of their own, and come back until the run says it delivered them;
#   - after it goes through: the proof is saved and downloaded again until its copy in Drive is confirmed, the command reads 'appeal faxed
#     <date>' (the Eastern day) and the 30-day follow-up starts;
#   - the page count comes from the letter's page tree (object streams, signed revisions); the record passes the patient-data gate unchanged.
# 12/11/2026 (the review of the merged code - checks marked [1]..[9] by its numbers): William's 'sent' (either register copy) takes a
#   queued fax off the queue; `cancel` takes one back until it is handed to RingCentral; a later fax command for the visit replaces an
#   older one (PAYER-MISMATCH's way out); a payer code missing from carriers.json waits; the commands file's shapes are read and anything
#   else fails loudly; --notes-read bare or split by spaces; the wording before the first sign-in; a fax moves an older 'sent' day.
#   Two older checks got new times only (a later command for the visit now replaces an earlier one): cmd-1733843000001 is made with
#   cmd-note, and cmd-p2 after cmd-p1 (still before its failure).
# 12/11/2026, a second look at those fixes: taking back the newer of two fax commands for a visit takes back the older one it had
#   replaced (it was faxed in the same step before) and names any fax of the visit already with RingCentral; a command he took back
#   still replaces an older one; the two cancel refusals and the Eastern-day claims of [1] are proven by their own words and an evening
#   command; the db tools' summary line is read (count 0 alone = no command; a nextCursor, a count above the docs or a doc too large to
#   show fails the file). [3]'s old check "a later command that has ended (here taken back) ... replaces nothing" is now the opposite.
# 12/11/2026, a third look (its findings F1-F6, C1 in brackets): cancel goes by the time of William's word (--said) - every open fax
#   command of his for the visit made by then is taken back, one made after it is faxed - and records the word, which plan reads, so a
#   command made before it that turns up later is never faxed; the commands file fails on any row that is not a doc (an op row of the
#   commands collection is read as its doc); cancel names only a fax still with RingCentral or handed over since; the PROOF line names
#   its files. Changed on purpose: every cancel carries --said; 'too late' and 'already ended' are parts of an exit-0 answer that records
#   the word; a CANCELLED command no longer replaces an older one - his recorded word closes it instead; the CANCELLED lines name his word.
# Never touches: RingCentral, AdvancedMD, Neon, Drive. The network is closed first; the workspace is a temporary folder.
# Run: python3 tools/selftest/test_appeal_fax.py   (exit 1 on any failure)
import os, sys, re, io, json, glob, zlib, shutil, tempfile, contextlib, datetime, importlib, importlib.util, urllib.parse
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("the self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers"))
FAILS = []; RAN = [0]
HUM_FAX = "+1800555" + "0199"                 # made-up 555-01xx numbers; never spelled as a "phoneNumber": "<digits>" pair, which the PHI gate redacts
def PN(n): return ('"phoneNumber": "%s"' % n).encode()

def check(name, cond, extra=""):
    RAN[0] += 1
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(extra)[:900]))
    if not cond: FAILS.append(name)

WS = tempfile.mkdtemp(prefix="appeal_fax_test_")
os.environ["BILLING_WORKSPACE"] = WS
for k in ("RINGCENTRAL_CLIENT_ID", "RINGCENTRAL_CLIENT_SECRET", "RINGCENTRAL_JWT"): os.environ.pop(k, None)
import ringcentral_api as rc; importlib.reload(rc)
import appeal_fax as af; importlib.reload(af)
UTC = datetime.timezone.utc
CLOCK = [datetime.datetime(2026, 12, 10, 15, 0, tzinfo=UTC)]          # 10:00 Eastern
af.NOW = lambda: CLOCK[0]
def at(y, mo, d, h, mi=0): CLOCK[0] = datetime.datetime(y, mo, d, h, mi, tzinfo=UTC)
def tick(**kw): CLOCK[0] += datetime.timedelta(**kw)
def iso(t=None): return (t or CLOCK[0]).strftime("%Y-%m-%dT%H:%M:%S.000Z")
REG = os.path.join(WS, "reg"); os.makedirs(REG)
NUM = os.path.join(REG, "appeal_fax_numbers.json"); LOG = os.path.join(REG, "appeal_faxes.jsonl")
CARR = os.path.join(WS, "carriers.json")
json.dump({"10": ["HUM01", "HUMANA"], "11": ["FLO02", "FLORIDA MEDICARE"], "12": ["SUN01", "SUNSHINE STATE HEALTH PLAN"], "13": ["PCA 1", "PCA"]}, open(CARR, "w"))
CARRIERS = af.load_carriers(CARR)
SECRET = "S3CRET-jwt-value"
SLEPT = []
APPEALS = os.path.join(WS, "outbox", "appeals")


class FakeRC:
    """a stand-in RingCentral that remembers what it was sent: sign-in, the fax POST (taken, refused, throttled, lost), the list of sent
    faxes, a message's status (sent, failed, gone, unreadable) and the rendered pages (PDF or TIFF)"""
    def __init__(self):
        self.sent = []; self.next_id = 7001; self.status = {}; self.gone = set(); self.broken = set(); self.list_query = {}; self.reset()
    def reset(self):
        self.calls = []; self.posted = []; self.refuse_signin = False; self.fax_mode = "ok"; self.list_status = 200; self.tiff = False
        self.created = None; self.default_status = "Sent"; self.log_at_post = []; self.media_status = 200
    def __call__(self, method, url, headers=None, body=None):
        self.calls.append((method, url))
        if url.endswith("/restapi/oauth/token"):
            if self.refuse_signin: return 400, {}, b'{"error":"invalid_grant"}'
            return 200, {}, json.dumps({"access_token": "TOKEN-abc", "expires_in": 3600}).encode()
        if method == "POST" and url.endswith("/extension/~/fax"):
            self.log_at_post.append(open(LOG).read() if os.path.exists(LOG) else "")
            mode = self.fax_mode
            if mode == "429": return 429, {"Retry-After": "1"}, b""
            if mode == "refuse": return 400, {}, b'{"errorCode":"MSG-246","message":"bad number"}'
            if mode == "500-not-taken": return 500, {}, b"{}"
            self.posted.append((headers, body)); mid = str(self.next_id); self.next_id += 1
            to = re.search(rb'"phoneNumber": "(\+\d+)"', body).group(1).decode()
            self.sent.append({"id": mid, "creationTime": self.created or iso(), "to": [{"phoneNumber": to}], "type": "Fax", "direction": "Outbound"})
            if mode == "break": raise ConnectionResetError("reset by peer")
            if mode == "500": return 500, {}, b"{}"
            if mode == "noid": return 200, {}, b'{"messageStatus":"Queued"}'
            return 200, {}, json.dumps({"id": int(mid), "messageStatus": "Queued"}).encode()
        u = urllib.parse.urlparse(url); q = urllib.parse.parse_qs(u.query)
        if method == "GET" and u.path.endswith("/message-store"):
            if self.list_status != 200: return self.list_status, {}, b'{"errorCode":"CMN-401"}'
            self.list_query = q
            since = af._parse(q["dateFrom"][0])
            return 200, {}, json.dumps({"records": [r for r in self.sent if af._parse(r["creationTime"]) >= since], "navigation": {}}).encode()
        m = re.search(r"/message-store/(\d+)$", u.path)
        if method == "GET" and m:
            mid = m.group(1)
            if mid in self.gone: return 404, {}, b'{"errorCode":"CMN-102"}'
            if mid in self.broken: return 500, {}, b'{"errorCode":"CMN-500"}'
            st = self.status.get(mid, self.default_status)
            rec = next((r for r in self.sent if r["id"] == mid), {"creationTime": iso(), "to": []})
            ct = "image/tiff" if self.tiff else "application/pdf"
            return 200, {}, json.dumps({"id": int(mid), "messageStatus": st, "creationTime": rec["creationTime"], "lastModifiedTime": iso(), "faxPageCount": 3,
                                        "to": [dict(t, faxErrorCode="LineBusy") if st == "SendingFailed" else t for t in rec["to"]],
                                        "attachments": [{"id": 1, "type": "RenderedDocument", "contentType": ct,
                                                         "uri": "https://media.ringcentral.com/restapi/v1.0/account/1/extension/1/message-store/%s/content/1" % mid}]}).encode()
        if "media.ringcentral.com" in url:
            if self.media_status != 200: return self.media_status, {}, b'{"errorCode":"CMN-500"}'
            return 200, {"Content-Type": "image/tiff" if self.tiff else "application/pdf"}, (b"II*\x00 tiff pages" if self.tiff else b"%PDF-1.4 sent pages")
        return 404, {}, b"{}"


SRV = FakeRC()


def run(argv, key=True, **modes):
    SRV.reset()
    for k, v in modes.items(): setattr(SRV, k, v)
    if key: os.environ.update({"RINGCENTRAL_CLIENT_ID": "cid", "RINGCENTRAL_CLIENT_SECRET": "csecret", "RINGCENTRAL_JWT": SECRET})
    else:
        for k in ("RINGCENTRAL_CLIENT_ID", "RINGCENTRAL_CLIENT_SECRET", "RINGCENTRAL_JWT"): os.environ.pop(k, None)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = af.main(argv + ["--numbers", NUM, "--carriers", CARR], http=SRV, sleep=SLEPT.append, clock=lambda: 1000.0)
    return code, buf.getvalue()


def letter(visit, key="HUM01", marker=None, name=None):
    d = os.path.join(APPEALS, visit); os.makedirs(d, exist_ok=True)
    pdf = af.cover_pdf([(12, "invented appeal letter %s" % (marker or visit))])          # a real one-page PDF stands in for his signed letter
    open(os.path.join(d, name or "appeal_%s_%s_signed.pdf" % (visit, key)), "wb").write(pdf)
    return pdf


def commands(rows):
    p = os.path.join(WS, "cmds.json"); json.dump(rows, open(p, "w")); return p


def cmd(cid, visit, carrier="HUM01", made=None, **kw):
    return dict({"id": cid, "command": "fax", "by": "William", "status": "queued", "target": "visit", "visitid": "v" + visit, "carrier": carrier,
                 "icn": "ICN" + visit, "dos": "2026-10-01", "amt": "180.00", "at": made or iso(CLOCK[0] - datetime.timedelta(minutes=30))}, **kw)


def events(): return [json.loads(l) for l in open(LOG)] if os.path.exists(LOG) else []
def evs(cid, kind=None): return [e for e in events() if e.get("cmd") == cid and (kind is None or e.get("ev") == kind)]
def updates_path(out):
    m = re.search(r"-> (\S+\.json) \(put its ops", out); return m.group(1) if m else None
def ops_of(path): return {o["id"]: o for o in json.load(open(path))["ops"]} if path else {}
def posted_bodies(): return [b for _, b in SRV.posted]


BOARD = {}
def board_add(*docs):
    for d in docs: BOARD[d["id"]] = {k: v for k, v in d.items() if k != "id"}
def apply(path):
    """the board page's applyOp: update needs the document; upsert creates it (command 'note' by default) and merges"""
    errs = []
    for op in json.load(open(path))["ops"] if path else []:
        if op.get("collection") != "commands" or not re.match(r"^[A-Za-z0-9_\-.~:@+]{1,200}$", op.get("id") or ""): errs.append(("bad op", op)); continue
        if op["op"] == "update":
            if op["id"] not in BOARD: errs.append(("no such command", op["id"])); continue
            BOARD[op["id"]].update(op["set"])
        elif op["op"] == "upsert": BOARD.setdefault(op["id"], {"command": "note", "status": "queued"}).update(op["set"])
        else: errs.append(("bad op", op))
    return errs
def queued(): return [dict(d, id=i) for i, d in BOARD.items() if d.get("status") == "queued"]
SEEN_OPS = {}


def check_cycle(**modes):
    """the run's check step: settle, write the board's lines, apply them to the board, ack the file"""
    code, out = run(["check", "--live"], **modes)
    p = updates_path(out); errs = apply(p); SEEN_OPS.update(ops_of(p))
    if p: run(["ack", p])
    return code, out, p, errs


# ================================================================ the cover sheet and the page count
CMD0 = cmd("cmd-0", "1000001")
cov = af.cover_pdf(af.cover_lines(CMD0, "HUMANA", "+18005550199", 2))
check("the cover sheet is a one-page PDF", cov.startswith(b"%PDF-1.4") and cov.rstrip().endswith(b"%%EOF") and af.pdf_pages(cov) == 1)
check("the cover sheet carries the claim number, date of service, amount, page count, Eastern date sent and a confidentiality notice",
      all(w in cov for w in (b"ICN1000001", b"2026-10-01", b"$180.00", b"cover included: 3", b"Date sent: 12/10/2026", b"CONFIDENTIAL")), cov[:1200])
at(2026, 12, 11, 3, 30)                                                       # 10:30 pm Eastern on 12/10
check("an evening fax's cover is dated the Eastern day, not the UTC day", b"Date sent: 12/10/2026" in af.cover_pdf(af.cover_lines(CMD0, "HUMANA", "+18005550199", 2)))
at(2026, 12, 10, 15, 0)
check("a letter whose page count cannot be told gets no page line - never a guess", b"cover included" not in af.cover_pdf(af.cover_lines(CMD0, "HUMANA", "+18005550199", None)))
check("text with parentheses cannot break the cover PDF", b"\\(x\\)" in af.cover_pdf([(12, "a (x) b")]))
check("claim facts are cut to their own characters on the cover", b"Claim number (ICN): ICNabc" in af.cover_pdf(af.cover_lines(dict(CMD0, icn="ICN(abc)\n"), "H", "+18005550199", 1)).replace(b"\\(", b"(").replace(b"\\)", b")"))


def objstm_pdf(n_pages=3):
    """a PDF 1.5 whose catalog, page tree and pages all sit inside a compressed object stream, with a cross-reference stream"""
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>",
            2: b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % (3 + i) for i in range(n_pages)) + b"] /Count %d >>" % n_pages}
    for i in range(n_pages): objs[3 + i] = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>"
    nums = sorted(objs); body = b""; offs = []
    for k in nums: offs.append(len(body)); body += objs[k] + b"\n"
    header = b" ".join(b"%d %d" % (k, o) for k, o in zip(nums, offs)) + b"\n"
    data = zlib.compress(header + body); stm, xr = max(nums) + 1, max(nums) + 2
    out = b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n"; stm_off = len(out)
    out += b"%d 0 obj\n<< /Type /ObjStm /N %d /First %d /Filter /FlateDecode /Length %d >>\nstream\n" % (stm, len(nums), len(header), len(data)) + data + b"\nendstream\nendobj\n"
    xref_off = len(out)
    rows = [b"\x00" + (0).to_bytes(4, "big") + (65535).to_bytes(2, "big")]
    for k in range(1, xr + 1):
        if k in objs: rows.append(b"\x02" + stm.to_bytes(4, "big") + nums.index(k).to_bytes(2, "big"))
        else: rows.append(b"\x01" + (stm_off if k == stm else xref_off).to_bytes(4, "big") + (0).to_bytes(2, "big"))
    xd = zlib.compress(b"".join(rows))
    out += b"%d 0 obj\n<< /Type /XRef /Size %d /W [1 4 2] /Root 1 0 R /Filter /FlateDecode /Length %d >>\nstream\n" % (xr, xr + 1, len(xd)) + xd + b"\nendstream\nendobj\n"
    return out + b"startxref\n%d\n%%%%EOF\n" % xref_off


def incremental_pdf():
    """two pages, then a revision appended the way a signing tool appends one: the page tree redefined with one page"""
    def obj(n, d): return b"%d 0 obj\n" % n + d + b"\nendobj\n"
    out = b"%PDF-1.4\n"; offs = {}
    for n, d in [(1, b"<< /Type /Catalog /Pages 2 0 R >>"), (2, b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>"),
                 (3, b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>"), (4, b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>")]:
        offs[n] = len(out); out += obj(n, d)
    x1 = len(out)
    out += b"xref\n0 5\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % offs[n] for n in (1, 2, 3, 4))
    out += b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % x1
    o2 = len(out); out += obj(2, b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"); x2 = len(out)
    out += b"xref\n0 1\n0000000000 65535 f \n2 1\n%010d 00000 n \n" % o2
    return out + b"trailer\n<< /Size 5 /Root 1 0 R /Prev %d >>\nstartxref\n%d\n%%%%EOF\n" % (x1, x2)


OS, INC = objstm_pdf(3), incremental_pdf()
check("pages inside a compressed object stream are counted from the page tree (standard library)", af._pages_stdlib(OS) == 3, af._pages_stdlib(OS))
check("pages inside a compressed object stream are counted (the helper's first choice)", af.pdf_pages(OS) == 3, af.pdf_pages(OS))
check("a signed revision appended to a letter is the one counted (standard library)", af._pages_stdlib(INC) == 1, af._pages_stdlib(INC))
check("a signed revision appended to a letter is the one counted (the helper's first choice)", af.pdf_pages(INC) == 1, af.pdf_pages(INC))
check("something that is not a PDF has no page count", af.pdf_pages(b"not a pdf") is None and af._pages_stdlib(b"%PDF-1.4 garbage") is None)

# ================================================================ before the key works: one sign-in only, then none while nothing waits
code, out = run(["check", "--live"], key=False)
check("check with no key and nothing waiting is not an error (exit 0) and says the key is missing", code == 0 and "no RingCentral key" in out, out)
code, out = run(["check", "--live"])
check("the first check with a key signs in once and records when faxing became possible",
      code == 0 and any(u.endswith("/oauth/token") for _, u in SRV.calls) and json.load(open(NUM)).get("faxing_since") == "2026-12-10T15:00:00Z", (out, SRV.calls))
code, out = run(["check", "--live"])
check("after that, a check with nothing waiting on RingCentral makes no request at all", code == 0 and SRV.calls == [], SRV.calls)

# ================================================================ the payers' numbers
def numbers(): return json.load(open(NUM))["payers"]
code, out = run(["numbers", "propose", "HUM01", "(800) 555-0199", "--source", "denial letter 12/1"])
check("a number with no proper source ('<kind> <date or host>') is refused (exit 2) and not saved", code == 2 and "HUM01" not in numbers(), out)
code, out = run(["numbers", "propose", "ZZZ99", "(800) 555-0199", "--source", "denial-letter 2026-12-01"])
check("a payer code that is not in carriers.json is refused", code == 2 and "ZZZ99" not in numbers(), out)
code, out = run(["numbers", "propose", "HUM01", "555-0199", "--source", "denial-letter 2026-12-01"])
check("a number that is not ten digits is refused", code == 2 and "HUM01" not in numbers(), out)
code, out = run(["numbers", "propose", "HUM01", "(800) 555-0199", "--source", "denial-letter 2026-12-01"])
p = numbers()["HUM01"]
check("a number read from a denial letter is saved PENDING with where it was read, and is not usable yet",
      code == 0 and p["status"] == "pending" and p["fax"] is None and p["candidates"][0]["fax"] == "+18005550199" and p["candidates"][0]["source"] == "denial-letter 2026-12-01", p)
code, out = run(["numbers", "propose", "HUM01", "800-555-0123", "--source", "payer-site humana.com"])
p = numbers()["HUM01"]
check("a second, different number for a pending payer never replaces the first: both kept, the payer is a CONFLICT",
      code == 0 and p["status"] == "conflict" and [c["fax"] for c in p["candidates"]] == ["+18005550199", "+18005550123"] and "CONFLICT" in out, p)
code, out = run(["plan", "--commands", commands([cmd("cmd-x", "1000001")])])
letter("1000001")
code, out = run(["plan", "--commands", commands([cmd("cmd-x", "1000001")])])
check("a conflict holds the fax and lists both numbers with where each was read", "ASK-NUMBER" in out and "+18005550199 (read from denial-letter" in out and "+18005550123" in out, out)
os.remove(os.path.join(APPEALS, "1000001", "appeal_1000001_HUM01_signed.pdf"))
code, out = run(["numbers", "confirm", "HUM01", "--fax", "800-555-0177", "--ok", "chat 2026-12-10"])
check("confirming a number that was never read for the payer is refused (exit 2) - nothing confirmed", code == 2 and numbers()["HUM01"]["status"] == "conflict", out)
code, out = run(["numbers", "confirm", "HUM01", "--fax", "800-555-0199", "--ok", "William said so"])
check("a confirmation must say where William's OK came from ('board <cmd id>' or 'chat <date>')", code == 2 and numbers()["HUM01"]["status"] == "conflict", out)
code, out = run(["numbers", "confirm", "HUM01", "--fax", "123", "--ok", "chat 2026-12-10"])
check("a confirmation of a malformed number exits 2 (not judged by the words of the message)", code == 2, out)
code, out = run(["numbers", "confirm", "HUM01", "--fax", "(800) 555-0199", "--ok", "chat 2026-12-10"])
p = numbers()["HUM01"]
check("William's OK of the digits he checked confirms that number, and records who and where",
      code == 0 and p["status"] == "confirmed" and p["fax"] == "+18005550199" and p["confirmed_by"] == "William" and p["confirmed_ok"] == "chat 2026-12-10", p)
code, out = run(["numbers", "propose", "HUM01", "800-555-0144", "--source", "remit 2026-12-02"])
p = numbers()["HUM01"]
check("a new number read for a confirmed payer is only kept as a candidate - the confirmed one stays in use",
      code == 0 and p["fax"] == "+18005550199" and p["status"] == "confirmed" and "+18005550144" in [c["fax"] for c in p["candidates"]], p)
run(["numbers", "propose", "SUN01", "850-555-0111", "--source", "provider-manual sunshinehealth.com"])
run(["numbers", "confirm", "SUN01", "--fax", "8505550111", "--ok", "chat 2026-12-10"])
run(["numbers", "propose", "FLO02", "850-555-0100", "--source", "denial-letter 2026-12-05"])
code, out = run(["numbers", "list"])
check("numbers list shows each payer, its status and the other candidates", code == 0 and "HUM01" in out and "confirmed" in out and "+18005550144" in out and "FLO02" in out, out)
v1 = os.path.join(WS, "v1.json")
json.dump({"schema": "appeal-fax-numbers/1", "payers": {"FLO02": {"payer": "FL", "fax": "+18505550100", "status": "pending", "source": "letter"}}}, open(v1, "w"))
up = af.load_numbers(v1)
check("a register of the first version is read as the second: a pending number becomes a candidate, never a usable number",
      up["schema"] == "appeal-fax-numbers/2" and up["payers"]["FLO02"]["fax"] is None and up["payers"]["FLO02"]["candidates"][0]["fax"] == "+18505550100", up)

# ================================================================ the naming rule: which letter
def fl(v, k="HUM01"): return af.find_letter(v, k, CARRIERS)
r = fl("8100001")
check("no folder = no letter, and the card names the expected file name", r[0] == "NO-LETTER" and "appeal_8100001_HUM01_signed.pdf" in r[1], r)
letter("8100002", name="appeal_8100002_HUM01_unsigned.pdf"); r = fl("8100002")
check("'unsigned' is never read as signed", r[0] == "NO-LETTER", r)
letter("8100003", name="appeal_8100003_HUM01_draft_signed.pdf"); r = fl("8100003")
check("a draft is never read as signed", r[0] == "NO-LETTER", r)
letter("8100004", name="appeal_8100004_signed.pdf"); r = fl("8100004")
check("a signed letter that names no payer code is held (NO-ADDRESSEE)", r[0] == "NO-ADDRESSEE", r)
letter("8100005", key="SUN01"); r = fl("8100005")
check("a letter named for another payer than the command's is held (PAYER-MISMATCH), naming both",
      r[0] == "PAYER-MISMATCH" and "SUN01" in r[1] and "HUM01" in r[1], r)
os.makedirs(os.path.join(APPEALS, "8100006")); letter("81000060")
shutil.copy(os.path.join(APPEALS, "81000060", "appeal_81000060_HUM01_signed.pdf"), os.path.join(APPEALS, "8100006"))
r = fl("8100006")
check("a visit id inside a longer number is not that visit", r[0] == "NO-LETTER", r)
letter("8100007", marker="one"); letter("8100007", marker="two", name="v8100007_HUM01_signed_final.pdf"); r = fl("8100007")
check("two different signed letters for one visit hold the fax (ASK-LETTER)", r[0] == "ASK-LETTER", r)
same = letter("8100008"); open(os.path.join(APPEALS, "8100008", "appeal_8100008_HUM01_signed (1).pdf"), "wb").write(same); r = fl("8100008")
check("the same letter saved twice is one letter", r[0] == "OK" and r[1][1] == same, r[0])
d9 = os.path.join(APPEALS, "8100009"); os.makedirs(d9)
open(os.path.join(d9, "appeal_8100009_HUM01_signed.pdf"), "wb").write(b"PK\x03\x04 a word file renamed")
r = fl("8100009")
check("a 'signed letter' that is not a PDF is held (BAD-PDF)", r[0] == "BAD-PDF", r)
letter("8100010", name="appeal_8100010_HUM01_signed_Jane_Doe.pdf"); r = fl("8100010")
check("a letter whose name also carries a (made-up) patient name is found", r[0] == "OK", r[0])
r2 = fl("8100010", "SUN01")
check("...and no line, not even a refusal, repeats its file name", r2[0] == "PAYER-MISMATCH" and "Jane" not in r2[1] and "Doe" not in r2[1], r2)
letter("8100011"); open(os.path.join(APPEALS, "8100011", "fax_sent_7999_1.pdf"), "wb").write(b"%PDF-1.4 proof")
check("a fax proof saved next to the letter is never taken for the letter", fl("8100011")[0] == "OK")
letter("8100012", key="PCA1")
check("a payer code with a space in carriers.json ('PCA 1') is named without it in the file (PCA1)", fl("8100012", "PCA1")[0] == "OK", fl("8100012", "PCA1"))

# ================================================================ who may send
at(2026, 12, 10, 15, 1)
letter("1000001", name="appeal_1000001_HUM01_signed_Jane_Doe.pdf")
rows = [cmd("cmd-nw", "1000001", by="Claude"), cmd("cmd-done", "1000001", status="done"), cmd("cmd-appeal", "1000001", command="appeal"),
        cmd("cmd-novisit", "", visitid=""), cmd("cmd-nocarrier", "1000001", carrier="")]
board_add(*rows)
code, out = run(["run", "--commands", commands(rows), "--live"])
check("a fax command not filed by William is never sent, and is closed", SRV.posted == [] and "NOT-WILLIAMS" in out and evs("cmd-nw", "closed"), out)
check("a command already done, or not a fax command, is not even looked at", "cmd-done" not in json.dumps(events()) and "cmd-appeal" not in json.dumps(events()))
check("a fax command that names no visit is closed (pressed with no row selected)", evs("cmd-novisit", "closed") and "NO-VISIT" in out, out)
check("a fax command that names no payer is closed", evs("cmd-nocarrier", "closed") and "NO-CARRIER" in out, out)
n0 = len(events())
code, out = run(["run", "--commands", commands([cmd("cmd-dry", "1000001")])])
check("without --live nothing is sent - not even a sign-in - and nothing is written", SRV.calls == [] and "READY visit 1000001" in out
      and "[dry - nothing sent, nothing written]" in out and len(events()) == n0, out)
NOTE = cmd("cmd-note", "1000001", note="use the second number"); board_add(NOTE)
code, out = run(["run", "--commands", commands([NOTE]), "--live"])
check("a note on the fax command holds it until the run has read the note", SRV.posted == [] and "NOTE visit 1000001" in out and evs("cmd-note", "waiting"), out)
check("the note's own words are never written to the record", "second number" not in open(LOG).read())

# ================================================================ the main cycle: send, wait, settle, proof, follow-up
at(2026, 12, 10, 15, 2)
A = cmd("cmd-1733843000001", "1000001", made=NOTE["at"], file=os.path.join(WS, "other.pdf"))     # made with cmd-note: neither replaces the other (12/11/2026)
open(os.path.join(WS, "other.pdf"), "wb").write(af.cover_pdf([(12, "OTHER-DOCUMENT")]))
letter("2000002", key="FLO02"); F = cmd("cmd-1733843000002", "2000002", carrier="FLO02")
board_add(A, F)
code, out = run(["run", "--commands", commands(queued()), "--live"])
check("a live run hands William's fax to RingCentral once", code == 0 and len(SRV.posted) == 1 and "QUEUED visit 1000001" in out, out)
check("the 'being sent' line is on disk before RingCentral is asked", SRV.log_at_post and '"ev":"sending"' in SRV.log_at_post[0] and A["id"] in SRV.log_at_post[0], SRV.log_at_post)
body = posted_bodies()[0] if SRV.posted else b""
check("the fax goes to the confirmed number, high resolution, no RingCentral cover page",
      PN("+18005550199") in body and b'"coverIndex": 0' in body and b'"faxResolution": "High"' in body)
check("the cover sheet goes first, then the letter, under neutral names (the letter's own file name is never sent)",
      re.findall(rb'filename="([^"]*)"', body) == [b"cover.pdf", b"appeal_1000001.pdf"] and b"Jane" not in body and b"Doe" not in body, re.findall(rb'filename="([^"]*)"', body))
check("the letter faxed is the visit's signed letter - a 'file' named in the command is ignored", b"invented appeal letter 1000001" in body and b"OTHER-DOCUMENT" not in body)
check("the cover counts the letter's pages from its page tree", b"cover included: 2" in body)
check("nothing printed carries the key, the token or the letter's file name", SECRET not in out and "TOKEN-abc" not in out and "Jane" not in out, out)
check("the pending payer's fax waits, asks William, and stays queued (no status change)",
      "ASK-NUMBER visit 2000002" in out and evs(F["id"], "waiting") and not [e for e in events() if e.get("cmd") == F["id"] and e.get("ev") in ("closed", "sending")], out)
sending = (evs(A["id"], "sending") or [{}])[0]
check("the record of the try keeps ids and codes only: visit, payer, last four digits, the letter's SHA-256, page count",
      sending.get("visit") == "1000001" and sending.get("carrier") == "HUM01" and sending.get("to") == "...0199" and len(sending.get("sha256", "")) == 64
      and sending.get("pages") == 2 and (evs(A["id"], "queued") or [{}])[0].get("mid") == "7001", sending)
at(2026, 12, 10, 15, 3)
code, out, p1, errs = check_cycle(default_status="Queued")
o = ops_of(p1)
check("check tells the board the fax is with RingCentral (working, the Eastern day, message id)",
      o.get(A["id"], {}).get("set", {}).get("status") == "working" and "fax handed to RingCentral 2026-12-10" in o.get(A["id"], {}).get("set", {}).get("result", "")
      and "7001" in o[A["id"]]["set"]["result"], o)
check("check tells the board why the other fax waits - its line only, it stays queued",
      "status" not in o.get(F["id"], {}).get("set", {"status": 1}) and o[F["id"]]["set"]["result"].startswith("waiting: FLO02 appeals fax +18505550100 is not confirmed"), o.get(F["id"]))
check("the board takes every line (no 'no such command') and statuses follow", errs == [] and BOARD[F["id"]]["status"] == "queued" and BOARD[A["id"]]["status"] == "working"
      and BOARD["cmd-nw"]["status"] == "done" and BOARD["cmd-note"]["status"] == "queued", (errs, BOARD))
check("every check writes a file of its own (appeal_fax_updates_check_<time>_<random>.json)", re.search(r"appeal_fax_updates_check_\d{8}T\d{6}Z_[0-9a-f]{6}\.json$", p1 or ""), p1)
code, out = run(["check", "--live"], default_status="Queued")
check("a line the board already has is not sent again (ack)", updates_path(out) is None and "0 line(s) for the board" in out, out)
code, out = run(["ack", os.path.join(WS, "carriers.json")])
check("ack refuses a file check did not write", code == 2, out)
code, out = run(["numbers", "confirm", "FLO02", "--fax", "850-555-0100", "--ok", "board cmd-1733843000002"])
check("William confirms the pending number from the board", code == 0 and numbers()["FLO02"]["status"] == "confirmed", out)
at(2026, 12, 11, 2, 30)                                                       # 9:30 pm Eastern on 12/10
code, out = run(["run", "--commands", commands(queued()), "--live"])
check("the fax that waited goes out on the next run, once its reason is gone", len(SRV.posted) == 1 and "QUEUED visit 2000002" in out and
      PN("+18505550100") in posted_bodies()[0], out)
check("the fax already handed over is not sent again", len(evs(A["id"], "sending")) == 1, evs(A["id"]))
at(2026, 12, 11, 2, 31)
code, out, p2, errs = check_cycle()
o = ops_of(p2)
f1, f2 = os.path.join(APPEALS, "1000001"), os.path.join(APPEALS, "2000002")
check("when RingCentral says it went through, its record and the pages sent are saved next to the letter",
      os.path.exists(os.path.join(f1, "fax_confirmation_7001.json")) and os.path.exists(os.path.join(f1, "fax_sent_7001_1.pdf")), os.listdir(f1))
check("the command is done: 'appeal faxed <date>', the payer, last four digits, pages, message, follow-up date",
      o.get(A["id"], {}).get("set", {}).get("status") == "done" and "appeal faxed 2026-12-10 to HUMANA appeals fax ...0199, 3 pages (RingCentral message 7001, status Sent)"
      in o[A["id"]]["set"]["result"] and "follow-up due 2027-01-09" in o[A["id"]]["set"]["result"], o.get(A["id"]))
check("a fax sent in the Eastern evening is dated that Eastern day, and so is its follow-up",
      "appeal faxed 2026-12-10" in o.get(F["id"], {}).get("set", {}).get("result", "") and "follow-up due 2027-01-09" in o[F["id"]]["set"]["result"], o.get(F["id"]))
check("the board is not told the proof is in Drive before it is", "being copied to Drive" in o.get(A["id"], {}).get("set", {}).get("result", ""), o.get(A["id"]))
wq = json.load(open(os.path.join(WS, "registers", "work_queue_appeals.json")))
check("the 30-day follow-up starts by itself, on the Eastern day", wq["sent"]["1000001"]["sent"] == "2026-12-10" and wq["sent"]["2000002"]["sent"] == "2026-12-10", wq)
pl = re.search(r"PROOF visit 1000001 message 7001: (\d+) file\(s\), (\d+) bytes in outbox/appeals/1000001/ \(([^)]*)\) - copy them to Drive "
               r"'appeals' / 1000001, then: appeal_fax\.py proof-saved 7001 --files (\d+) --bytes (\d+)$", out, re.M)
check("check prints how to confirm the Drive copy of each proof", pl is not None, out)
check("[C1] the PROOF line names the proof's files, in order - never the letter (its name carries a made-up patient name here)",
      pl is not None and pl.group(3) == "fax_confirmation_7001.json, fax_cover_7001.pdf, fax_sent_7001_1.pdf" and pl.group(1) == pl.group(4) == "3"
      and "Jane" not in out and "appeal_1000001" not in out, out)
STRAY = os.path.join(f1, "fax_scan_7001_Jane_Doe.pdf"); open(STRAY, "wb").write(b"%PDF-1.4 a stray file")
check("[C1] ...and only the files this helper wrote for that message: a stray fax_* file with the message id in its name is neither named nor counted",
      [os.path.basename(x) for x in af.proof_files("1000001", "7001")] == ["fax_confirmation_7001.json", "fax_cover_7001.pdf", "fax_sent_7001_1.pdf"],
      af.proof_files("1000001", "7001"))
os.remove(STRAY)
code, o2 = run(["proof-saved", "7001", "--files", pl.group(4), "--bytes", str(int(pl.group(5)) - 1)])
check("a Drive copy that does not match the proof here is refused (exit 2)", code == 2 and "REFUSED" in o2, o2)
code, o2 = run(["proof-saved", "7001", "--files", pl.group(4), "--bytes", pl.group(5)])
check("a matching Drive copy is recorded", code == 0 and evs(A["id"], "proof-drive"), o2)
for f in glob.glob(os.path.join(APPEALS, "*", "fax_*")): os.remove(f)          # the next run is a fresh container: outbox/ does not carry
at(2026, 12, 11, 3, 0)
code, out, p3, errs = check_cycle()
check("in a fresh container the proof not yet in Drive is downloaded again; the one in Drive is not",
      os.path.exists(os.path.join(f2, "fax_confirmation_7002.json")) and os.path.exists(os.path.join(f2, "fax_sent_7002_1.pdf"))
      and not os.path.exists(os.path.join(f1, "fax_confirmation_7001.json")) and not any(u.endswith("/message-store/7001") for _, u in SRV.calls), (os.listdir(f2), SRV.calls))
check("the board learns the proof is in Drive once it is", "saved in Drive 'appeals' / 1000001" in ops_of(p3).get(A["id"], {}).get("set", {}).get("result", ""), ops_of(p3))
code, out = run(["check", "--live"])
check("a settled fax is not read again", not any("/message-store/7001" in u for _, u in SRV.calls), SRV.calls)
# [V2] (the review, 12/11/2026): a page download that fails - no copy and no proof-saved until the pages sent are here
for f in glob.glob(os.path.join(f2, "fax_*")): os.remove(f)                    # a fresh container again: 7002's proof is not in Drive yet
at(2026, 12, 11, 3, 10)
code, out, p4, errs = check_cycle(media_status=500)
check("[V2] when the pages sent cannot be downloaded, only RingCentral's record is kept and the PROOF line asks for no copy and no proof-saved",
      os.path.exists(os.path.join(f2, "fax_confirmation_7002.json")) and not glob.glob(os.path.join(f2, "fax_sent_7002_*"))
      and "PROOF visit 2000002 message 7002: 1 page file(s) could not be downloaded - the next run tries again" in out
      and "PROOF visit 2000002 message 7002: the pages sent are not all here yet - nothing to copy and no proof-saved this run; the next check "
          "downloads them again" in out and "proof-saved 7002" not in out and "copy them to Drive 'appeals' / 2000002" not in out, out)
n_ = os.path.getsize(os.path.join(f2, "fax_confirmation_7002.json"))
code, o2 = run(["proof-saved", "7002", "--files", "1", "--bytes", str(n_)])
check("[V2] proof-saved for that fax is refused while its pages are not here (exit 2) - nothing recorded, and the board is never told they are saved",
      code == 2 and "appeal_fax proof-saved: REFUSED - the pages sent of message 7002 are not all here yet (1 file(s)); the next check downloads them "
      "again - nothing recorded" in o2 and not evs(F["id"], "proof-drive") and "saved in Drive" not in BOARD.get(F["id"], {}).get("result", ""), o2)
at(2026, 12, 11, 3, 20)
code, out, p5, errs = check_cycle()
pl2 = re.search(r"PROOF visit 2000002 message 7002: (\d+) file\(s\), (\d+) bytes in outbox/appeals/2000002/ \(([^)]*)\) - copy them to Drive "
                r"'appeals' / 2000002, then: appeal_fax\.py proof-saved 7002 --files (\d+) --bytes (\d+)$", out, re.M)
check("[V2] the next check downloads the pages again, and only then prints the copy line with its proof-saved command",
      glob.glob(os.path.join(f2, "fax_sent_7002_*")) and pl2 is not None and "fax_sent_7002_1.pdf" in pl2.group(3) and "not all here yet" not in out, out)

# ================================================================ never twice; never again by itself
at(2026, 12, 11, 4, 0)
code, out = run(["run", "--commands", commands([cmd("cmd-again", "1000001")]), "--live"])
check("the same letter is never faxed twice to the same number", SRV.posted == [] and "ALREADY visit 1000001" in out and evs("cmd-again", "closed"), out)
os.makedirs(os.path.join(APPEALS, "7000007"))
open(os.path.join(APPEALS, "7000007", "appeal_7000007_HUM01_signed.pdf"), "wb").write(open(glob.glob(os.path.join(f1, "appeal_*.pdf"))[0], "rb").read())
code, out = run(["run", "--commands", commands([cmd("cmd-other-visit", "7000007")]), "--live"])
check("...whatever visit it is filed under", SRV.posted == [] and "ALREADY visit 7000007" in out and "for visit 1000001" in out, out)
letter("3000003")
code, out = run(["run", "--commands", commands([cmd("cmd-d1", "3000003"), cmd("cmd-d2", "3000003"), cmd("cmd-d1", "3000003")]), "--live"])
check("two commands for one letter in one run send one fax; the second is closed as a duplicate; a repeated id is read once",
      len(SRV.posted) == 1 and "DUPLICATE visit 3000003" in out and evs("cmd-d2", "closed") and len(evs("cmd-d1", "sending")) == 1, out)
letter("4000004")
code, out = run(["run", "--commands", commands([cmd("cmd-r1", "4000004")]), "--live"], fax_mode="refuse")
check("a fax RingCentral refuses is recorded as refused", "REFUSED visit 4000004" in out and (evs("cmd-r1", "refused") or [{}])[0].get("code") == "MSG-246", out)
code, out = run(["run", "--commands", commands([cmd("cmd-r1", "4000004")]), "--live"])
check("a refused command still queued on the board is never tried again", SRV.posted == [] and "ALREADY-TRIED visit 4000004" in out, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
r1 = ops_of(p).get("cmd-r1", {}).get("set", {})
check("the board is told it was NOT sent and how to try again", "the fax was NOT sent - RingCentral refused it (HTTP 400 MSG-246)" in r1.get("result", "")
      and r1.get("status") == "done", r1)
at(2026, 12, 11, 4, 10)
letter("5000005"); P1 = cmd("cmd-p1", "5000005", made=iso(CLOCK[0] - datetime.timedelta(minutes=5)))
code, out = run(["run", "--commands", commands([P1]), "--live"])
mid_p1 = evs("cmd-p1", "queued")[0]["mid"]
tick(minutes=2)
SRV.status[mid_p1] = "SendingFailed"
code, out, p, errs = check_cycle()
p1s = ops_of(p).get("cmd-p1", {}).get("set", {})
check("a fax that did not go through is failed with RingCentral's reason, and William is told how to try again",
      "did NOT go through (SendingFailed LineBusy)" in p1s.get("result", "") and "press 'Fax the signed appeal'" in p1s.get("result", ""), p1s)
check("no follow-up starts for a fax that did not go through", "5000005" not in json.load(open(os.path.join(WS, "registers", "work_queue_appeals.json")))["sent"])
tick(minutes=1)
P2 = cmd("cmd-p2", "5000005", made=iso(CLOCK[0] - datetime.timedelta(minutes=2)))           # made before the failure was known (after cmd-p1: 12/11/2026)
P3 = cmd("cmd-p3", "5000005", made=iso(CLOCK[0]))                                              # made after: his answer to it
code, out = run(["run", "--commands", commands([P1, P2]), "--live"])
check("the failed command is not tried again, and a command made before the failure is closed unsent",
      SRV.posted == [] and "ALREADY-TRIED visit 5000005" in out and "PRESSED-BEFORE visit 5000005" in out and evs("cmd-p2", "closed"), out)
tick(minutes=1)
code, out = run(["run", "--commands", commands([P3]), "--live"])
check("a command William made after he saw the failure is sent", len(SRV.posted) == 1 and "QUEUED visit 5000005" in out, out)

# --- busy, lost answers, not sent
at(2026, 12, 11, 5, 0)
letter("6000006"); B1 = cmd("cmd-b1", "6000006")
del SLEPT[:]
code, out = run(["run", "--commands", commands([B1]), "--live"], fax_mode="429")
check("RingCentral too busy: waited out three times, then the fax waits for the next run (not counted as a try)",
      SRV.posted == [] and SLEPT == [1, 1, 1] and evs("cmd-b1", "deferred") and evs("cmd-b1", "waiting")[-1]["verdict"] == "BUSY", (out, SLEPT))
code, out = run(["run", "--commands", commands([B1]), "--live"])
check("...and goes out on the next run", len(SRV.posted) == 1 and "QUEUED visit 6000006" in out, out)
at(2026, 12, 11, 5, 10)
letter("6100001"); letter("6100002")
L1, L2 = cmd("cmd-l1", "6100001"), cmd("cmd-l2", "6100002")
code, out = run(["run", "--commands", commands([L1, L2]), "--live"], fax_mode="break")
check("a network break during the send: recorded 'unknown', exit 3, never sent again, and the next fax of the run waits",
      code == 3 and len(SRV.posted) == 1 and evs("cmd-l1", "unknown") and "WAIT-RC visit 6100002" in out and not evs("cmd-l2", "sending"), out)
code, out = run(["run", "--commands", commands([L1]), "--live"])
check("a command whose answer was lost is not sent again", SRV.posted == [] and "ALREADY-TRIED visit 6100001" in out, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
check("check finds the lost fax in RingCentral's sent faxes, adopts it and settles it", evs("cmd-l1", "adopted") and evs("cmd-l1", "faxed")
      and ops_of(p).get("cmd-l1", {}).get("set", {}).get("status") == "done" and "FOUND visit 6100001" in out, out)
at(2026, 12, 11, 5, 20)
letter("6200001"); letter("6200002")
U1, U2 = cmd("cmd-u1", "6200001"), cmd("cmd-u2", "6200002")
code, out = run(["run", "--commands", commands([U1, U2]), "--live"], fax_mode="500")
check("a gateway error on the send is 'unknown' (a POST is never retried) and the run sends no more faxes",
      len(SRV.posted) == 1 and (evs("cmd-u1", "unknown") or [{}])[0].get("detail") == "HTTP 500" and "WAIT-RC visit 6200002" in out and "lost its answer" in out, out)
E2 = cmd("cmd-e2", "6200003", made=iso(CLOCK[0] - datetime.timedelta(minutes=5))); letter("6200003")
code, out = run(["run", "--commands", commands([U2, E2]), "--live"])
check("a sent fax that a lost try accounts for does not hold the other appeals to that payer", len(SRV.posted) == 2 and "HELD-UNEXPLAINED" not in out, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
check("...and the lost try is adopted by check", evs("cmd-u1", "adopted") and evs("cmd-u1", "faxed"), evs("cmd-u1"))
at(2026, 12, 11, 5, 40)
letter("6300001"); N1 = cmd("cmd-n1", "6300001")
code, out = run(["run", "--commands", commands([N1]), "--live"], fax_mode="500-not-taken")
tick(minutes=5)
code, out, p, errs = check_cycle()
check("a lost answer with no fax in RingCentral's list stays open for 15 minutes", evs("cmd-n1", "unknown") and not evs("cmd-n1", "not-sent"), evs("cmd-n1"))
tick(minutes=11)
code, out, p, errs = check_cycle()
check("...then it is ruled NOT sent and the board says how to try again", evs("cmd-n1", "not-sent")
      and "NOT sent - RingCentral has no record of it" in ops_of(p).get("cmd-n1", {}).get("set", {}).get("result", ""), out)
at(2026, 12, 11, 6, 0)
letter("6400001"); C1 = cmd("cmd-c1", "6400001")
code, out = run(["run", "--commands", commands([C1]), "--live"], fax_mode="noid")
SRV.sent.append({"id": "9901", "creationTime": iso(), "to": [{"phoneNumber": HUM_FAX}], "type": "Fax", "direction": "Outbound"})
tick(minutes=1)
code, out, p, errs = check_cycle()
check("an answer with no message id is 'unknown'; two sent faxes that could be it make it unclear, and William is asked to look",
      (evs("cmd-c1", "unknown") or [{}])[0].get("detail") == "HTTP 200, no message id" and evs("cmd-c1", "unclear")
      and "unclear" in ops_of(p).get("cmd-c1", {}).get("set", {}).get("result", ""), (out, ops_of(p).get("cmd-c1")))
C2 = cmd("cmd-c2", "6400001", made=iso(CLOCK[0] - datetime.timedelta(minutes=30)))
code, out = run(["run", "--commands", commands([C2]), "--live"])
check("a command made before the unclear fax was looked at is closed unsent", SRV.posted == [] and "PRESSED-BEFORE visit 6400001" in out, out)
SRV.sent = [r for r in SRV.sent if r["id"] != "9901"]
at(2026, 12, 11, 6, 20)
letter("6500001"); H1 = cmd("cmd-h1", "6500001", made=iso(CLOCK[0] - datetime.timedelta(minutes=5)))
SRV.sent.append({"id": "9902", "creationTime": iso(CLOCK[0] - datetime.timedelta(minutes=2)), "to": [{"phoneNumber": HUM_FAX}], "type": "Fax"})
code, out = run(["run", "--commands", commands([H1]), "--live"])
check("a fax to that number since the command was made that no record explains: closed unsent, William told why",
      SRV.posted == [] and "HELD-UNEXPLAINED visit 6500001" in out and (evs("cmd-h1", "closed") or [{}])[0].get("verdict") == "HELD-UNEXPLAINED", out)
check("the sent-fax list is read with deleted faxes too", SRV.list_query.get("availability") == ["Alive", "Deleted"], SRV.list_query)
SRV.sent = [r for r in SRV.sent if r["id"] != "9902"]

# --- one unreadable fax never stops the others
at(2026, 12, 11, 7, 0)
letter("6600001"); letter("6600002"); letter("6600003")
code, out = run(["run", "--commands", commands([cmd("cmd-s1", "6600001"), cmd("cmd-s2", "6600002"), cmd("cmd-s3", "6600003")]), "--live"])
m1, m2, m3 = (evs(c, "queued")[0]["mid"] for c in ("cmd-s1", "cmd-s2", "cmd-s3"))
SRV.gone.add(m1); SRV.broken.add(m3)
tick(minutes=1)
code, out, p, errs = check_cycle()
check("a fax RingCentral no longer has (404) does not stop the next one, and the board says to check it in the app",
      evs("cmd-s1", "gone") and evs("cmd-s2", "faxed") and "can no longer be read" in ops_of(p).get("cmd-s1", {}).get("set", {}).get("result", ""), (out, ops_of(p).get("cmd-s1")))
for i in range(4): tick(minutes=1); check_cycle()
check("a status that cannot be read five times asks William to look in the app (still working, not re-sent)",
      len(evs("cmd-s3", "check-error")) >= 5 and "could not be read 5 or more times" in SEEN_OPS.get("cmd-s3", {}).get("set", {}).get("result", ""), (evs("cmd-s3"), SEEN_OPS.get("cmd-s3")))
SRV.broken.discard(m3)
tick(minutes=1)
code, out = run(["run", "--commands", commands([cmd("cmd-wait1", "6690001")]), "--live"])
code, out = run(["check", "--live"], refuse_signin=True)
check("a refused sign-in while something waits: exit 5, the key not printed, the board's lines still written",
      code == 5 and SECRET not in out and "cmd-wait1" in ops_of(updates_path(out)), out)

# ================================================================ the key
at(2026, 12, 11, 8, 0)
letter("6700001"); K = cmd("cmd-k1", "6700001")
code, out = run(["run", "--commands", commands([K]), "--live"], key=False)
check("no RingCentral key: exit 4, nothing sent, the fax waits (stays queued) with the reason",
      code == 4 and SRV.posted == [] and evs("cmd-k1", "waiting")[-1]["verdict"] == "WAIT-RC" and "no RingCentral key" in evs("cmd-k1", "waiting")[-1]["line"], out)
code, out = run(["run", "--commands", commands([K]), "--live"], refuse_signin=True)
check("a refused sign-in: exit 5, nothing sent, the key not printed", code == 5 and SRV.posted == [] and SECRET not in out, out)
code, out = run(["run", "--commands", commands([K]), "--live"], list_status=403)
check("RingCentral's sent faxes unreadable: nothing sent (it is read first so nothing is faxed twice)", code == 6 and SRV.posted == [] and "WAIT-RC" in out, out)
n = len(evs("cmd-k1", "waiting"))
code, out = run(["run", "--commands", commands([K]), "--live"], list_status=403)
check("the same waiting reason is not written again", len(evs("cmd-k1", "waiting")) == n)
code, out = run(["run", "--commands", commands([K]), "--live"])
check("...and it goes out once RingCentral answers", len(SRV.posted) == 1, out)

# ================================================================ the board's lines: card and chat commands, unique files
at(2026, 12, 11, 9, 0)
letter("6800001"); CARD = cmd("cmd-card-v6800001-20261211T0855", "6800001")
code, out = run(["run", "--commands", commands(queued() + [CARD]), "--live"])
tick(minutes=1)
code, out, p, errs = check_cycle()
check("a 'fax it' said on the card (not a board document yet) reaches the board as a new fax command filed by William",
      CARD["id"] not in [e[1] for e in errs] and BOARD.get(CARD["id"], {}).get("command") == "fax" and BOARD[CARD["id"]]["by"] == "William"
      and BOARD[CARD["id"]]["visitid"] == "6800001" and BOARD[CARD["id"]]["status"] == "done", (errs, BOARD.get(CARD["id"])))
code, out = run(["run", "--commands", commands([cmd("cmd-wait2", "6990001")]), "--live"])
code, out1 = run(["check", "--live"]); code, out2 = run(["check", "--live"])
check("two checks within one second never overwrite each other's file", updates_path(out1) and updates_path(out2) and updates_path(out1) != updates_path(out2)
      and "cmd-wait2" in ops_of(updates_path(out1)) and "cmd-wait2" in ops_of(updates_path(out2)), (out1, out2))
run(["ack", updates_path(out1)]); run(["ack", updates_path(out2)])
code, out = run(["check"])
check("check without --live reads nothing and writes nothing", SRV.calls == [] and "[dry - nothing read, nothing written]" in out and updates_path(out) is None, out)

# ================================================================ 12/11/2026: the review of the merged code (its numbers in brackets)
WQ_WS, WQ_REG = os.path.join(WS, "registers", "work_queue_appeals.json"), os.path.join(REG, "work_queue_appeals.json")
BYFAX = "appeal_fax.py - faxed through RingCentral (William 12/10/2026)"
def wq_add(path, visits):
    j = json.load(open(path)) if os.path.exists(path) else {}
    j.setdefault("sent", {}).update(visits); json.dump(j, open(path, "w"), indent=1, sort_keys=True)
def before(minutes): return iso(CLOCK[0] - datetime.timedelta(minutes=minutes))
def last_ev(cid, kind): return (evs(cid, kind) or [{}])[-1]

# --- [1] William's 'sent' takes a queued fax off the queue (SENT-BY-WILLIAM)
at(2026, 12, 11, 15, 0)                                                       # 10:00 Eastern on 12/11
for v in ("7100001", "7100002", "7100003", "7100004", "7100005", "7100006"): letter(v)
wq_add(WQ_WS, {"7100001": {"sent": "2026-12-11"}, "7100003": {"sent": "2026-12-10"}, "7100004": {"sent": "2026-12-12", "by": BYFAX},
               "7100005": {"sent": "2026-12-01"}, "7100006": "2026-12-11"})
wq_add(WQ_REG, {"7100002": "2026-12-12", "7100005": {"sent": "2026-12-11"}})          # the copy next to the numbers file (main's registers/)
sent = af.william_sent(NUM)
check("[1] William's 'sent' days are read from both registers (either form), the latest per visit, never a day appeal_fax.py wrote",
      sent.get("7100001") == "2026-12-11" and sent.get("7100002") == "2026-12-12" and sent.get("7100005") == "2026-12-11" and sent.get("7100006") == "2026-12-11"
      and "7100004" not in sent and "1000001" not in sent, sent)
SW = [cmd("cmd-sw1", "7100001"), cmd("cmd-sw2", "7100002"), cmd("cmd-sw5", "7100005"), cmd("cmd-sw6", "7100006", at="")]
board_add(*SW)
code, out = run(["run", "--commands", commands(SW), "--live"])
check("[1] a fax command for a visit William marked 'sent' on the command's day or later is closed, from either register - nothing faxed, "
      "no RingCentral call", code == 0 and SRV.calls == [] and SRV.posted == [] and out.count("SENT-BY-WILLIAM visit") == 4
      and all(last_ev(c["id"], "closed").get("verdict") == "SENT-BY-WILLIAM" for c in SW), out)
SWL = ("not faxed - William marked visit 7100001's appeal sent on 2026-12-11, on or after this fax command (2026-12-11), so it is not faxed as well; "
       "to fax it anyway, press 'Fax the signed appeal' again on a later day")
check("[1] its line names the visit, his 'sent' day and the command's Eastern day", last_ev("cmd-sw1", "closed").get("line") == SWL, evs("cmd-sw1"))
check("[1] a command with no readable time counts as made today (Eastern)", "on or after this fax command (2026-12-11)" in last_ev("cmd-sw6", "closed").get("line", ""), evs("cmd-sw6"))
code, out = run(["plan", "--commands", commands([cmd("cmd-sw3", "7100003"), cmd("cmd-sw4", "7100004")])])
check("[1] ...but not when he marked it sent before the command's day, nor for a day appeal_fax.py wrote itself",
      "READY visit 7100003" in out and "READY visit 7100004" in out and "SENT-BY-WILLIAM" not in out, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
o = ops_of(p).get("cmd-sw1", {})
check("[1] the board is told: status done, with that line", o.get("op") == "update" and o.get("set", {}).get("status") == "done" and o["set"].get("result") == SWL
      and BOARD["cmd-sw1"]["status"] == "done" and not [e for e in errs if "cmd-sw" in str(e)], (errs, o))
at(2026, 12, 12, 3, 0)                                                        # 10:00 pm Eastern on 12/11 - already 12/12 in UTC (plan only: nothing written)
wq_add(WQ_WS, {"7100007": {"sent": "2026-12-11"}, "7100008": {"sent": "2026-12-11"}, "7100009": "2026-12-11", "7100010": "2026-12-11"})
code, out = run(["plan", "--commands", commands([cmd("cmd-sw7", "7100007", made="2026-12-12T02:00:00.000Z"), cmd("cmd-sw9", "7100009", at="")])])
check("[1] a command made in the Eastern evening (02:00 UTC the next day) counts on its Eastern day: his 'sent' of that day closes it",
      "SENT-BY-WILLIAM visit 7100007: not faxed - William marked visit 7100007's appeal sent on 2026-12-11, on or after this fax command (2026-12-11), so it "
      "is not faxed as well; to fax it anyway, press 'Fax the signed appeal' again on a later day" in out, out)
check("[1] ...and a command with no readable time counts as made on today's Eastern day (12/11 at 10 pm Eastern, though 12/12 in UTC)",
      "SENT-BY-WILLIAM visit 7100009: not faxed - William marked visit 7100009's appeal sent on 2026-12-11, on or after this fax command (2026-12-11)" in out, out)
at(2026, 12, 12, 6, 0)                                                        # 1:00 am Eastern on 12/12
code, out = run(["plan", "--commands", commands([cmd("cmd-sw8", "7100008", made="2026-12-12T05:30:00.000Z"), cmd("cmd-sw10", "7100010", at="")])])
check("[1] a command made after Eastern midnight is not closed by a 'sent' of the day before - nor one with no readable time once that day is over",
      "SENT-BY-WILLIAM" not in out and "NO-LETTER visit 7100008" in out and "NO-LETTER visit 7100010" in out, out)

# --- [2] William takes a fax command back (cancel; CANCELLED)
at(2026, 12, 11, 15, 10)
CX1 = cmd("cmd-cx1", "7400001")                                               # no letter yet: it waits
CXC = cmd("cmd-card-v7400002-20261211T1005", "7400002")                       # a card's 'fax it': no board document, never run yet
board_add(CX1)
code, out = run(["run", "--commands", commands([CX1]), "--live"])
check("[2] (setup) the board command waits for its letter", "NO-LETTER visit 7400001" in out and last_ev("cmd-cx1", "waiting").get("verdict") == "NO-LETTER", out)
CXF = commands([CX1, CXC]); log0 = open(LOG).read()
NOWS = "2026-12-11T15:10:00Z"                                                 # his word, given now (10:10 Eastern)
def new_lines(before): return [json.loads(l) for l in open(LOG).read()[len(before):].splitlines()]
code, out = run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "William said so", "--said", NOWS])
check("[2] cancel needs --ok saying where William's word came from - refused (exit 2), nothing written", code == 2 and "nothing taken back" in out and open(LOG).read() == log0, out)
code, out = run(["cancel", "cmd-zz9", "--commands", CXF, "--ok", "chat 2026-12-11", "--said", NOWS])
check("[2] an id that is not a fax command in the commands file is refused (exit 2), nothing written",
      code == 2 and "RESULT appeal_fax cancel: exit=2; cmd-zz9 is not a fax command in the commands file - nothing taken back" in out and open(LOG).read() == log0, out)
NOTEF = os.path.join(WS, "cmds_note.json")                                    # a file of its own: CXF is used again below
json.dump([CX1, {"id": "cmd-note1", "command": "note", "by": "William", "status": "queued", "target": "visit", "visitid": "v7400001",
                 "note": "an invented note", "at": iso()}], open(NOTEF, "w"))
code, out = run(["cancel", "cmd-note1", "--commands", NOTEF, "--ok", "chat 2026-12-11", "--said", NOWS])
check("[2] an id that is in the file but not a fax command (a note) is refused the same way, nothing written",
      code == 2 and "RESULT appeal_fax cancel: exit=2; cmd-note1 is not a fax command in the commands file - nothing taken back" in out and open(LOG).read() == log0, out)
code, out = run(["cancel", "cmd-cx1", "--commands", CXF, "--said", NOWS])
check("[2] no --ok at all is refused too", code == 2 and "RESULT appeal_fax cancel: exit=2; --ok must say where William's word came from" in out
      and open(LOG).read() == log0, out)
SAIDL = ("RESULT appeal_fax cancel: exit=2; --said must be when William gave his word (the 'at' of his board note, or when he wrote the card note or the "
         "chat message) as an ISO time with its zone, e.g. 2026-12-11T15:30:00Z")
code, out = run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "chat 2026-12-11"])
check("[2] (F1) no --said - when William gave his word - is refused (exit 2), nothing written", code == 2 and out.strip() == SAIDL + " - nothing taken back"
      and open(LOG).read() == log0, out)
got = [run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "chat 2026-12-11", "--said", bad]) for bad in
       ("yesterday", "2026-12-11", "2026-12-11T10:10:00", "2026-12-11T25:00:00Z", "10:10 am")]          # no time, a day only, no zone, no such hour, no day
check("[2] (F1) an unreadable --said - no time, a day only, a time without its zone (either clock?), no such hour - is refused the same way, nothing written",
      all(code == 2 and out.strip() == SAIDL + " - nothing taken back" for code, out in got) and open(LOG).read() == log0, got)
code, out = run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "chat 2026-12-11", "--said", "2026-12-11T12:30:00-05:00"])
check("[2] (F1) a --said that has not come yet (12:30 Eastern, two hours on) is refused, saying so - nothing written",
      code == 2 and out.strip() == SAIDL + "; 2026-12-11T17:30:00Z has not come yet - nothing taken back" and open(LOG).read() == log0, out)
got = [run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "chat 2026-12-11", "--said", t_]) for t_ in ("2026-12-11T15:16:00Z", "2026-12-11T10:40:00-05:00")]
check("[2] (review, 12/11/2026) a --said six or thirty minutes past the run's clock is refused as well - 5 minutes' leeway for a clock that runs ahead, "
      "no more (a later word would take back a press he makes after this run) - nothing written",
      [g_[0] for g_ in got] == [2, 2] and got[0][1].strip() == SAIDL + "; 2026-12-11T15:16:00Z has not come yet - nothing taken back"
      and got[1][1].strip() == SAIDL + "; 2026-12-11T15:40:00Z has not come yet - nothing taken back" and open(LOG).read() == log0, got)
code, out = run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "board cmd-takeback-1", "--said", "2026-12-11T10:10:00-05:00"])
CXL = "not faxed - William took back visit 7400001's fax by his word of 2026-12-11T15:10:00Z (board cmd-takeback-1), after this command was made"
cl, wd = evs("cmd-cx1", "closed"), evs("cmd-cx1", "word")
check("[2] a waiting board command is taken back: closed CANCELLED with his word, where it came from and its time (an offset read as UTC), one RESULT "
      "line, no RingCentral call, no --live", code == 0 and len(cl) == 1 and cl[0].get("verdict") == "CANCELLED" and cl[0].get("line") == CXL
      and cl[0].get("visit") == "7400001" and cl[0].get("carrier") == "HUM01" and SRV.calls == [] and len(out.strip().splitlines()) == 1
      and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (board cmd-takeback-1, 2026-12-11T15:10:00Z) for visit 7400001: taken back - "
                         "cmd-cx1; the next check gives the board its 'done' line", (out, cl))
check("[2] (F1) the word itself is recorded: the command named, its visit, payer and time, when he said it (UTC, Z) and where it came from",
      len(wd) == 1 and {k: wd[0].get(k) for k in ("cmd", "visit", "carrier", "cmd_at", "said", "ok")} == {"cmd": "cmd-cx1", "visit": "7400001",
      "carrier": "HUM01", "cmd_at": CX1["at"], "said": "2026-12-11T15:10:00Z", "ok": "board cmd-takeback-1"}, wd)
code, out = run(["cancel", CXC["id"], "--commands", CXF, "--ok", "chat 2026-12-11", "--said", "2026-12-11T15:14:00Z"])     # 4 minutes past the clock: in the leeway
check("[2] a card command never run yet is taken back the same way - its word dated 4 minutes past the run's clock is taken (a device clock that runs ahead)",
      code == 0 and last_ev(CXC["id"], "closed").get("verdict") == "CANCELLED" and last_ev(CXC["id"], "word").get("said") == "2026-12-11T15:14:00Z"
      and last_ev(CXC["id"], "closed").get("visit") == "7400002" and last_ev(CXC["id"], "closed").get("carrier") == "HUM01", (out, evs(CXC["id"])))
log1 = open(LOG).read()
code, out = run(["cancel", "cmd-cx1", "--commands", CXF, "--ok", "chat 2026-12-11", "--said", NOWS])
check("[2] taking it back again says it had already ended and how (exit 0), and writes only the word",
      code == 0 and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (chat 2026-12-11, 2026-12-11T15:10:00Z) for visit 7400001: nothing open "
      "to take back; had already ended - cmd-cx1 (CANCELLED)" and [e["ev"] for e in new_lines(log1)] == ["word"], (out, new_lines(log1)))
S1 = af.fold(events())
check("[2] (F1) fold keeps every word of a command, in order", [w["ok"] for w in S1["cmd-cx1"]["words"]] == ["board cmd-takeback-1", "chat 2026-12-11"]
      and all(w["said"] == "2026-12-11T15:10:00Z" for w in S1["cmd-cx1"]["words"]), S1["cmd-cx1"]["words"])
letter("7400001"); letter("7400002")
code, out = run(["plan", "--commands", CXF])
check("[2] the next plan answers CLOSED for both", "CLOSED visit 7400001: " + CXL in out and "CLOSED visit 7400002" in out, out)
code, out = run(["run", "--commands", CXF, "--live"])
check("[2] ...and a run never faxes them, though their letters are there now", SRV.posted == [] and SRV.calls == [] and out.count("CLOSED visit") == 2, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
o1, oc = ops_of(p).get("cmd-cx1", {}), ops_of(p).get(CXC["id"], {})
check("[2] check tells the board 'done' with the line", o1.get("op") == "update" and o1.get("set", {}).get("status") == "done" and o1["set"].get("result") == CXL
      and BOARD["cmd-cx1"]["status"] == "done", o1)
check("[2] a card command's upsert keeps its visit and payer (its only line is the one cancel wrote)", oc.get("op") == "upsert"
      and BOARD.get(CXC["id"], {}).get("command") == "fax" and BOARD[CXC["id"]].get("by") == "William" and BOARD[CXC["id"]].get("visitid") == "7400002"
      and BOARD[CXC["id"]].get("carrier") == "HUM01" and BOARD[CXC["id"]].get("status") == "done" and BOARD[CXC["id"]].get("result")
      == "not faxed - William took back visit 7400002's fax by his word of 2026-12-11T15:14:00Z (chat 2026-12-11), after this command was made", (oc, BOARD.get(CXC["id"])))
letter("7400003"); CXT = cmd("cmd-cx3", "7400003")
code, out = run(["run", "--commands", commands([CXT]), "--live"])
log2 = open(LOG).read()
code, out = run(["cancel", "cmd-cx3", "--commands", commands([CXT]), "--ok", "chat 2026-12-11", "--said", iso()])
check("[2] a command already handed to RingCentral is 'too late to take back' (now part of an exit-0 answer: his word is applied) - only the word is written",
      code == 0 and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (chat 2026-12-11, 2026-12-11T15:11:00Z) for visit 7400003: nothing open to "
      "take back; already handed to RingCentral - cmd-cx3 on 2026-12-11 (too late to take back)" and [e["ev"] for e in new_lines(log2)] == ["word"]
      and not evs("cmd-cx3", "closed"), (out, new_lines(log2)))
letter("7400004"); CXB = cmd("cmd-cx4", "7400004")
code, out = run(["run", "--commands", commands([CXB]), "--live"], fax_mode="429")
code, out = run(["cancel", "cmd-cx4", "--commands", commands([CXB]), "--ok", "chat 2026-12-11", "--said", iso()])
check("[2] a try RingCentral was too busy to take is no try: that command can still be taken back", code == 0 and evs("cmd-cx4", "deferred")
      and last_ev("cmd-cx4", "closed").get("verdict") == "CANCELLED", out)
code, out = run(["run", "--commands", commands([CXB]), "--live"])
check("[2] ...and the next run does not send it", SRV.posted == [] and "CLOSED visit 7400004" in out, out)
# the second look: his word is about the visit's fax - taking back the newer command must not let the older one it replaced go out
letter("7400005"); RV = [cmd("cmd-rv1", "7400005", made=before(20)), cmd("cmd-rv2", "7400005", made=before(5))]; board_add(*RV)
RVF = os.path.join(WS, "cmds_rv.json"); json.dump(RV, open(RVF, "w"))
code, out = run(["plan", "--commands", RVF])
check("[2] (setup) both commands of the visit and its letter are there: the newer one would go, the older one is replaced",
      "SUPERSEDED visit 7400005" in out and "READY visit 7400005" in out, out)
code, out = run(["cancel", "cmd-rv2", "--commands", RVF, "--ok", "chat 2026-12-11", "--said", iso()])
RVL = "not faxed - William took back visit 7400005's fax by his word of 2026-12-11T15:11:00Z (chat 2026-12-11), after this command was made"
check("[2] taking back the newer command takes back the older one it had replaced - one record line each, both named in the one RESULT line",
      code == 0 and last_ev("cmd-rv2", "closed").get("verdict") == "CANCELLED" and len(evs("cmd-rv1", "closed")) == 1
      and last_ev("cmd-rv1", "closed").get("verdict") == "CANCELLED" and last_ev("cmd-rv1", "closed").get("line") == RVL == last_ev("cmd-rv2", "closed").get("line")
      and "for visit 7400005: taken back - cmd-rv1, cmd-rv2; the next check gives the board their 'done' lines" in out and len(out.strip().splitlines()) == 1, (out, evs("cmd-rv1")))
code, out = run(["run", "--commands", RVF, "--live"])
check("[2] ...and the run that follows faxes neither - not even a RingCentral sign-in", SRV.posted == [] and SRV.calls == [] and out.count("CLOSED visit 7400005") == 2, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
check("[2] ...and the board is told both are done, each with its line", ops_of(p).get("cmd-rv1", {}).get("set", {}).get("result") == RVL
      and BOARD["cmd-rv1"]["status"] == "done" and BOARD["cmd-rv2"]["status"] == "done" and not [e for e in errs if "cmd-rv" in str(e)], (errs, ops_of(p).get("cmd-rv1")))
ET = [cmd("cmd-et1", "7400006", made=before(10)), cmd("cmd-et2", "7400006", made=before(10)), cmd("cmd-et3", "7400006", at="not a time")]
code, out = run(["cancel", "cmd-et2", "--commands", commands(ET), "--ok", "board cmd-takeback-2", "--said", iso()])
check("[2] the visit's commands made before his word, or with no readable time, are taken back with the one named",
      code == 0 and all(last_ev(c, "closed").get("verdict") == "CANCELLED" for c in ("cmd-et1", "cmd-et2", "cmd-et3")) and "taken back - cmd-et1, cmd-et2, cmd-et3" in out, out)
check("[2] (F5) the one whose time cannot be read is taken back to be safe, and its line says so",
      last_ev("cmd-et3", "closed").get("line") == "not faxed - William took back visit 7400006's fax by his word of 2026-12-11T15:12:00Z (board cmd-takeback-2) - "
      "this command's time cannot be read, so it is taken back to be safe", evs("cmd-et3"))
LS = [cmd("cmd-ls1", "7400007", made=before(20)), cmd("cmd-ls2", "7400007", made=before(5)), cmd("cmd-ls3", "7400007", made=before(15), by="Claude")]
LSF = os.path.join(WS, "cmds_ls.json"); json.dump(LS, open(LSF, "w"))
code, out = run(["cancel", "cmd-ls1", "--commands", LSF, "--ok", "chat 2026-12-11", "--said", before(10)])
check("[2] a later command of the visit (made after his word) stays queued and the RESULT line says so; one not filed by William is left to plan",
      code == 0 and last_ev("cmd-ls1", "closed").get("verdict") == "CANCELLED" and not evs("cmd-ls2") and not evs("cmd-ls3")
      and "for visit 7400007: taken back - cmd-ls1; stays queued, made after his word - cmd-ls2; the next check" in out and "cmd-ls3" not in out, out)
log3 = open(LOG).read()
code, out = run(["cancel", "cmd-ls1", "--commands", LSF, "--ok", "chat 2026-12-11", "--said", before(10)])
check("[2] asked again, it says it had already ended and names the visit's fax command still queued - writing only the word",
      code == 0 and "for visit 7400007: nothing made before his word to take back; stays queued, made after his word - cmd-ls2; had already ended - cmd-ls1 "
      "(CANCELLED)" in out and [e["ev"] for e in new_lines(log3)] == ["word"], (out, new_lines(log3)))
code, out = run(["plan", "--commands", LSF])
check("[2] ...and plan leaves that later command waiting (here for its letter): his recorded word is older than it", "CLOSED visit 7400007" in out
      and "NO-LETTER visit 7400007" in out and "CANCELLED" not in out, out)
# F4 (the third look): both presses still queued on the board, the earlier handed to RingCentral - only the later is taken back; a
# failed try of the visit before them is never named
letter("7400008"); HA0 = cmd("cmd-ha0", "7400008", made=before(2))
code, out = run(["run", "--commands", commands([HA0]), "--live"])
SRV.status[evs("cmd-ha0", "queued")[0]["mid"]] = "SendingFailed"
tick(minutes=1); check_cycle()                                                # 15:13: that fax failed
at(2026, 12, 11, 15, 20)
HA = [cmd("cmd-ha1", "7400008", made=before(5)), cmd("cmd-ha2", "7400008", made=before(1))]; board_add(*HA)          # pressed at 15:15 and 15:19
code, out = run(["run", "--commands", commands(HA[:1]), "--live"]); n_posted = len(SRV.posted)
code2, out2 = run(["plan", "--commands", commands(HA)])
check("[2] (setup) the visit's first fax failed; a later press goes to RingCentral; a second press of the same letter waits on it (HELD-EARLIER)",
      evs("cmd-ha0", "failed") and "QUEUED visit 7400008" in out and n_posted == 1 and "HELD-EARLIER visit 7400008" in out2, (out, out2))
log4 = open(LOG).read()
code, out = run(["cancel", "cmd-ha1", "--commands", commands(HA), "--ok", "chat 2026-12-11", "--said", before(3)])
check("[2] a word naming the one handed over: too late to take back - and the press made after his word stays queued; only the word is written",
      code == 0 and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (chat 2026-12-11, 2026-12-11T15:17:00Z) for visit 7400008: nothing made "
      "before his word to take back; stays queued, made after his word - cmd-ha2; already handed to RingCentral - cmd-ha1 on 2026-12-11 (too late to take back)"
      and [e["ev"] for e in new_lines(log4)] == ["word"], (out, new_lines(log4)))
code, out = run(["cancel", "cmd-ha2", "--commands", commands(HA), "--ok", "chat 2026-12-11", "--said", iso()])
check("[2] (F4) the second press taken back with both still queued: the one handed over is not closed, the RESULT line names it - never the failed try before",
      code == 0 and last_ev("cmd-ha2", "closed").get("verdict") == "CANCELLED" and not evs("cmd-ha1", "closed") and not evs("cmd-ha0", "closed")
      and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (chat 2026-12-11, 2026-12-11T15:20:00Z) for visit 7400008: taken back - cmd-ha2; "
      "already handed to RingCentral - cmd-ha1 on 2026-12-11 (too late to take back); the next check gives the board its 'done' line", out)
tick(minutes=1)
code, out, p, errs = check_cycle()
o = ops_of(p)
check("[2] (F4) ...and the handed-over command's next board line is its fax line (it went through), the second press's is his word",
      o.get("cmd-ha1", {}).get("set", {}).get("result", "").startswith("appeal faxed 2026-12-11 to HUMANA appeals fax ...0199") and "took back" not in o["cmd-ha1"]["set"]["result"]
      and BOARD["cmd-ha1"]["status"] == "done" and o.get("cmd-ha2", {}).get("set", {}).get("result", "").startswith("not faxed - William took back visit 7400008's fax"),
      (o.get("cmd-ha1"), o.get("cmd-ha2")))
check("[2] (F1) his words naming the handed-over command change nothing of its own line (fold keeps them; derive does not read them)",
      len(af.fold(events())["cmd-ha1"]["words"]) == 1 and af.derive(af.fold(events())["cmd-ha1"], CARRIERS)[1] == o.get("cmd-ha1", {}).get("set", {}).get("result"))
DP = [cmd("cmd-dp1", "9400001", made=before(8)), cmd("cmd-dp2", "9400001", carrier="SUN01", made=before(4))]
code, out = run(["cancel", "cmd-dp2", "--commands", commands(DP), "--ok", "board cmd-takeback-3", "--said", iso()])
check("[2] (F4) a pair taken back with different payers: each record line keeps its own payer", code == 0 and "taken back - cmd-dp1, cmd-dp2" in out
      and last_ev("cmd-dp1", "closed").get("carrier") == "HUM01" and last_ev("cmd-dp2", "closed").get("carrier") == "SUN01", (out, evs("cmd-dp1"), evs("cmd-dp2")))
SQ = [cmd("cmd-sq1", "9400002", made=before(8), status="working"), cmd("cmd-sq2", "9400002", made=before(4))]
code, out = run(["cancel", "cmd-sq2", "--commands", commands(SQ), "--ok", "board cmd-takeback-4", "--said", iso()])
check("[2] (F4) a doc of the visit whose status is not queued is not taken back", code == 0 and last_ev("cmd-sq2", "closed").get("verdict") == "CANCELLED"
      and not evs("cmd-sq1") and "cmd-sq1" not in out, (out, evs("cmd-sq1")))

# --- [3] a newer fax command for the same visit replaces an older one (SUPERSEDED) - PAYER-MISMATCH's way out
at(2026, 12, 11, 15, 30)
letter("7500001", key="SUN01")                                                # the signed letter is addressed to Sunshine; the row's payer is Humana
O1 = cmd("cmd-o1", "7500001", made=before(20)); board_add(O1)
code, out = run(["run", "--commands", commands([O1]), "--live"])
MML = ("the signed letter for visit 7500001 is named for SUN01 (SUNSHINE STATE HEALTH PLAN) but this fax command's payer is HUM01 (HUMANA) - nothing faxed. "
       "William: to fax it to SUN01, say 'fax it to SUN01' for visit 7500001 in chat or on its card (a new fax command - this one then closes); if HUM01 "
       "is right, save the letter as appeal_7500001_HUM01_signed.pdf")
check("[3] PAYER-MISMATCH tells William his way out: a new 'fax it' to the letter's payer, or the name to save the letter under",
      "PAYER-MISMATCH visit 7500001" in out and last_ev("cmd-o1", "waiting").get("line") == MML and SRV.posted == [], (out, last_ev("cmd-o1", "waiting")))
N1 = cmd("cmd-chat-v7500001-20261211T1025", "7500001", carrier="SUN01", made=before(5))          # his 'fax it to SUN01' in chat, filed by the run
code, out = run(["run", "--commands", commands([O1, N1]), "--live"])
SUPL = "not faxed - William's later fax command cmd-chat-v7500001-20261211T1025 for visit 7500001 (SUN01) replaces this one"
check("[3] his later 'fax it to SUN01' replaces the waiting command (closed SUPERSEDED) and the letter goes once, to Sunshine's confirmed number",
      "SUPERSEDED visit 7500001: " + SUPL in out and last_ev("cmd-o1", "closed").get("verdict") == "SUPERSEDED" and len(SRV.posted) == 1
      and PN("+18505550111") in posted_bodies()[0] and "QUEUED visit 7500001" in out, out)
tick(minutes=1)
code, out, p, errs = check_cycle()
o = ops_of(p).get("cmd-o1", {}).get("set", {})
check("[3] ...and the board is told the old command is done, with that line", o.get("status") == "done" and o.get("result") == SUPL and BOARD["cmd-o1"]["status"] == "done", o)
QS = [cmd("cmd-sp1", "7500005", made=before(20)), cmd("cmd-sp2", "7500005", made=before(5)),                  # older and newer, same payer
      cmd("cmd-eq1", "7500002", made=before(10)), cmd("cmd-eq2", "7500002", made=before(10)),                  # made at the same time
      cmd("cmd-nt1", "7500003", at="not a time"), cmd("cmd-nt2", "7500003", made=before(10))]                  # one with no readable time
code, out = run(["plan", "--commands", commands(QS)])
check("[3] an older command is replaced by a newer one for the visit, naming it", "SUPERSEDED visit 7500005: not faxed - William's later fax command cmd-sp2 "
      "for visit 7500005 (HUM01) replaces this one" in out and "NO-LETTER visit 7500005" in out, out)
check("[3] commands made at the same time, or one with no readable time, replace neither one another",
      out.count("SUPERSEDED visit") == 1 and out.count("NO-LETTER visit 7500002") == 2 and out.count("NO-LETTER visit 7500003") == 2, out)
CL = [cmd("cmd-cl1", "7500004", made=before(20)), cmd("cmd-cl3", "7500004", made=before(4), by="Claude"),
      cmd("cmd-cl4", "7500004", made=before(3), carrier=""), cmd("cmd-cl5", "7500004", made=before(2), status="done")]
code, out = run(["plan", "--commands", commands(CL)])
check("[3] a later command that is not William's, names no payer or is not queued replaces nothing", "NO-LETTER visit 7500004" in out and "SUPERSEDED" not in out, out)
CL2 = CL + [cmd("cmd-cl2", "7500004", made=before(5))]
def cl1_with(*evs_):                           # cmd-cl1's answer when the record holds these lines (cmd-cl2 is its later command)
    S2 = af.fold([dict(e, at=iso()) for e in evs_])
    return {d["cid"]: (v, d["line"]) for c, v, d in af.plan(CL2, af.load_numbers(NUM), CARRIERS, S2)}["cmd-cl1"]
def cl2_closed(verdict): return {"ev": "closed", "cmd": "cmd-cl2", "visit": "7500004", "carrier": "HUM01", "verdict": verdict, "line": "x"}
check("[3] a later command of his that ended in the record replaces nothing", cl1_with(cl2_closed("HELD-UNEXPLAINED"))[0] == "NO-LETTER", cl1_with(cl2_closed("HELD-UNEXPLAINED")))
check("[3] (F2) ...not even one he took back (CANCELLED): the old 'replacer' is gone - his word is read from the record instead",
      cl1_with(cl2_closed("CANCELLED"))[0] == "NO-LETTER", cl1_with(cl2_closed("CANCELLED")))
WCL = {"ev": "word", "cmd": "cmd-cl2", "visit": "7500004", "carrier": "HUM01", "said": before(1), "ok": "chat 2026-12-11"}
check("[3] (F2) his recorded word for the visit, given after the command was made, closes it CANCELLED, saying when and where he gave it",
      cl1_with(cl2_closed("CANCELLED"), WCL) == ("CANCELLED", "not faxed - William took back visit 7500004's fax by his word of 2026-12-11T15:30:00Z (chat 2026-12-11), "
                                                "after this command was made"), cl1_with(cl2_closed("CANCELLED"), WCL))
check("[3] (F2) ...but a word given before the command was made closes nothing (here cmd-cl2, made after it and open, replaces it)",
      cl1_with(dict(WCL, said=before(25)))[0] == "SUPERSEDED", cl1_with(dict(WCL, said=before(25))))
check("[3] (F2) ...and a word given at the very time the command was made closes it (at or after)", cl1_with(dict(WCL, said=CL[0]["at"]))[0] == "CANCELLED",
      cl1_with(dict(WCL, said=CL[0]["at"])))
letter("7500006"); RW = [cmd("cmd-rw1", "7500006", made=before(20)), cmd("cmd-rw2", "7500006", made=before(5))]
code, out = run(["cancel", "cmd-rw2", "--commands", commands(RW[1:]), "--ok", "chat 2026-12-11", "--said", iso()])   # a commands file that lacks the older one
code2, out2 = run(["run", "--commands", commands(RW), "--live"])
check("[3] (F2) so an older command the cancel did not see is still not faxed once its letter is there - closed CANCELLED by his recorded word, no RingCentral call",
      code == 0 and "taken back - cmd-rw2;" in out and SRV.posted == [] and SRV.calls == [] and last_ev("cmd-rw1", "closed").get("verdict") == "CANCELLED"
      and "CANCELLED visit 7500006: not faxed - William took back visit 7500006's fax by his word of 2026-12-11T15:31:00Z (chat 2026-12-11), after this "
          "command was made" in out2, (out, out2))

# --- [4] a payer code missing from carriers.json (UNKNOWN-PAYER); HIG06 is in the real carriers.json now
at(2026, 12, 11, 16, 0)
letter("7700001", key="HIG06")                                                # correctly named for a code the test's carriers.json lacks
U = cmd("cmd-up1", "7700001", carrier="HIG06"); board_add(U)
code, out = run(["run", "--commands", commands([U]), "--live"])
UPL = ("payer code HIG06 is not in practices/ehpa/carriers.json, so no appeals fax number can be saved for it - the run adds it there (AdvancedMD's "
       "carrier id, the code and the payer's name) and the next run goes on")
check("[4] a command whose payer code is not in carriers.json waits (UNKNOWN-PAYER, stays queued) and says what the run does",
      "UNKNOWN-PAYER visit 7700001: " + UPL in out and last_ev("cmd-up1", "waiting").get("verdict") == "UNKNOWN-PAYER" and not evs("cmd-up1", "closed")
      and SRV.posted == [], out)
letter("7700002", name="appeal_7700002_HIG06_HUM01_signed.pdf")
r1, r2 = af.find_letter("7700001", "HIG06", CARRIERS), af.find_letter("7700002", "HIG06", CARRIERS)
check("[4] the letter's name counts the command's own payer code even when carriers.json lacks it (it was NO-ADDRESSEE); with another code too it is held",
      r1[0] == "OK" and r2[0] == "NO-ADDRESSEE" and "HIG06 HUM01" in r2[1], (r1[0], r2))
code, out = run(["numbers", "propose", "HIG06", "814-555-0177", "--source", "denial-letter 2026-12-08"])
check("[4] numbers propose for a code not in carriers.json says to add it to practices/ehpa/carriers.json first (exit 2, nothing saved)",
      code == 2 and "add it to practices/ehpa/carriers.json first" in out and "HIG06" not in numbers(), out)
REAL = af.load_carriers(af.CARRIERS)
check("[4] the real practices/ehpa/carriers.json maps HIG06 to HIGHMARK SENIOR HEALTH COMPANY (read only)", REAL.get("HIG06") == "HIGHMARK SENIOR HEALTH COMPANY", REAL.get("HIG06"))
cj = json.load(open(CARR)); cj["14"] = ["HIG06", "HIGHMARK SENIOR HEALTH COMPANY"]; json.dump(cj, open(CARR, "w"))
code, out = run(["plan", "--commands", commands([U])])
check("[4] once the run has added the payer to carriers.json the command goes on (here: no number saved for it yet)", "NO-NUMBER visit 7700001" in out, out)

# --- [5] the commands file: the shapes the tools give are read; anything else fails loudly (exit 2, nothing checked, nothing written)
at(2026, 12, 11, 16, 10)
def cfile(name, text):
    p = os.path.join(WS, "cmdfile_%s.txt" % name); open(p, "w").write(text); return p
F1, F2 = cmd("cmd-f1", "7800001"), cmd("cmd-f2", "7800002")
WRAP = {"id": "cmd-f1", "data": {k: v for k, v in F1.items() if k != "id"}, "version": 3, "updatedAt": iso()}
SUMMARY = {"notice": "2 documents", "count": 2, "nextCursor": None}
GOOD = {"a JSON list": json.dumps([F1]), "a dict under documents": json.dumps({"documents": [WRAP]}), "a dict under results": json.dumps({"results": [F1]}),
        "a dict under records": json.dumps({"records": [WRAP]}), "the db tool's dict under docs": json.dumps({"docs": [WRAP], "nextCursor": None}),
        "a single doc": json.dumps(WRAP), "one doc per line with a summary line": "\n".join(json.dumps(x) for x in (WRAP, F2, SUMMARY)) + "\n"}
for i, (name, text) in enumerate(GOOD.items()):
    code, out = run(["plan", "--commands", cfile("good%d" % i, text)])
    n = 2 if "per line" in name else 1
    check("[5] the commands file is read as %s" % name, code == 0 and "NO-LETTER visit 7800001" in out and "RESULT appeal_fax plan: exit=0; %d queued fax command(s)" % n in out
          and (n == 1 or "NO-LETTER visit 7800002" in out), out)
code, out = run(["plan", "--commands", cfile("good_first", "\n".join(json.dumps(x) for x in (SUMMARY, WRAP, F2)) + "\n")])
check("[5] the commands file is read as the db tool's answer, its summary line first (it counts both docs)", code == 0
      and "RESULT appeal_fax plan: exit=0; 2 queued fax command(s)" in out and "NO-LETTER visit 7800001" in out and "NO-LETTER visit 7800002" in out, out)
G3 = cmd("cmd-f3good", "9300001")                                             # the third look (F3): an op row next to a board doc
OPROW = {"op": "upsert", "collection": "commands", "id": "cmd-card-v9300002-20261211T1105", "set": {k: v for k, v in cmd("x", "9300002").items() if k != "id"}}
for name, text in (("a JSON list", json.dumps([G3, OPROW])), ("one row per line", json.dumps(G3) + "\n" + json.dumps(OPROW) + "\n"),
                   ("a JSON list, the op naming no collection", json.dumps([G3, {k: v for k, v in OPROW.items() if k != "collection"}]))):
    code, out = run(["plan", "--commands", cfile("oprow", text)])
    check("[5] (F3) an upsert op of the commands collection next to a board doc (%s) is read as its doc and gets its own line" % name,
          code == 0 and "NO-LETTER visit 9300001" in out and "NO-LETTER visit 9300002" in out and "RESULT appeal_fax plan: exit=0; 2 queued fax command(s)" in out, out)
BIG = {"id": "cmd-f2", "version": 1, "updatedAt": iso(), "tooLarge": True}                 # the db tools show a doc too large to send without its data
BAD = {"a missing file": os.path.join(WS, "no_such_commands.json"), "text that is not JSON": cfile("bad0", "queued: cmd-f1"), "an empty file": cfile("bad1", ""),
       "a dict with no known rows": cfile("bad2", json.dumps({"items": [F1]})), "the db tool's summary alone": cfile("bad3", json.dumps(SUMMARY)),
       "a JSON string": cfile("bad4", json.dumps("cmd-f1")), "docs per line with a broken line": cfile("bad5", json.dumps(F1) + "\n{\"id\": \"cmd-f2\", \"comm\n"),
       "a list of bare ids": cfile("bad6", json.dumps(["cmd-f1", "cmd-f2"])), "docs without their ids": cfile("bad7", json.dumps({"docs": [WRAP["data"], {"command": "fax"}]})),
       "a summary that counts more docs than the file holds": cfile("bad8", "\n".join(json.dumps(x) for x in (SUMMARY, WRAP)) + "\n"),
       "a page whose summary counts a doc too large to show": cfile("bad9", "\n".join(json.dumps(x) for x in (SUMMARY, WRAP, BIG)) + "\n"),
       "a doc too large to show, with no summary": cfile("bad10", "\n".join(json.dumps(x) for x in (WRAP, BIG)) + "\n"),
       "a page with more to come (a nextCursor)": cfile("bad11", "\n".join(json.dumps(x) for x in (dict(SUMMARY, notice="1 document", count=1, nextCursor="c2"), WRAP)) + "\n"),
       "the db tool's dict with more to come": cfile("bad12", json.dumps({"docs": [WRAP], "nextCursor": "c2"})),
       # the third look (F3): one row that is no doc fails the whole file, good docs beside it or not
       "a good doc and a fax doc without its id": cfile("bad13", json.dumps([F1, {k: v for k, v in F2.items() if k != "id"}])),
       "a good doc and a bare id": cfile("bad14", json.dumps([F1, "cmd-f2"])),
       "one row per line, a line that is no doc": cfile("bad15", json.dumps(F1) + "\n" + json.dumps({"visitid": "v7800002", "status": "queued"}) + "\n"),
       "an op row of another collection": cfile("bad16", json.dumps([F1, dict(OPROW, collection="cred")])),
       "an op row without a set": cfile("bad17", json.dumps([F1, {"op": "upsert", "collection": "commands", "id": "cmd-f2", "data": F2}])),
       "an op row that only deletes": cfile("bad18", json.dumps([F1, {"op": "delete", "collection": "commands", "id": "cmd-f2"}])),
       "an update op without its command (the board's own line)": cfile("bad19", json.dumps([F1, {"op": "update", "collection": "commands", "id": "cmd-f2",
                                                                                            "set": {"status": "done", "result": "x"}}])),
       "a dict with rows under two keys": cfile("bad20", json.dumps({"docs": [WRAP], "results": [F2]})),
       "a fax doc without its id that carries a count (never read as a summary)": cfile("bad21", json.dumps([F1, dict({k: v for k, v in F2.items() if k != "id"}, count=1)]))}
for name, p in BAD.items():
    log0 = open(LOG).read(); got = []
    for argv in (["plan", "--commands", p], ["run", "--commands", p, "--live"], ["cancel", "cmd-f1", "--commands", p, "--ok", "chat 2026-12-11", "--said", iso()]):
        code, out = run(argv); got.append((argv[0], code, out, list(SRV.calls)))
    check("[5] %s: plan, run --live and cancel each exit 2 saying so - nothing checked, nothing written, no RingCentral call" % name,
          all(code == 2 and out.strip() == "RESULT appeal_fax %s: exit=2; the commands file %s is missing, unreadable or not a list of the board's docs - nothing "
              "was checked; write it again as a JSON list of the queued docs, each with its id" % (sub, p) and calls == [] for sub, code, out, calls in got)
          and open(LOG).read() == log0, got)
for name, text in (("an empty list", "[]"), ("the db tool's empty docs", json.dumps({"docs": [], "nextCursor": None})),
                   ("the db tool's summary alone saying 0 documents", json.dumps({"notice": "0 documents", "count": 0, "nextCursor": None}) + "\n")):
    code, out = run(["run", "--commands", cfile("empty", text), "--live"])
    check("[5] %s is still valid: 0 queued fax commands, exit 0" % name, code == 0 and "RESULT appeal_fax run: exit=0; 0 queued fax command(s)" in out and SRV.calls == [], out)

# --- [6] --notes-read bare, and its ids split by spaces
at(2026, 12, 11, 16, 20)
letter("7900001"); NR = cmd("cmd-nr1", "7900001", note="fax the cover too")
code, out = run(["plan", "--commands", commands([NR]), "--notes-read"])
check("[6] a bare --notes-read is accepted (no note read): the note still holds the fax", code == 0 and "NOTE visit 7900001" in out, out)
code, out = run(["plan", "--notes-read", "--commands", commands([NR])])
check("[6] ...also when another option follows it", code == 0 and "NOTE visit 7900001" in out, out)
code, out = run(["plan", "--commands", commands([NR]), "--notes-read", "cmd-other cmd-nr1"])
check("[6] --notes-read ids split by a space are each read", code == 0 and "READY visit 7900001" in out, out)
code, out = run(["plan", "--commands", commands([NR]), "--notes-read", "cmd-other, cmd-nr1"])
check("[6] ...and ids split by a comma and a space", code == 0 and "READY visit 7900001" in out, out)
log0 = open(LOG).read()
code, out = run(["run", "--commands", commands([NR]), "--notes-read", "cmd-other", "cmd-nr1", "--live"])
check("[6] a second id given as a word of its own is refused (exit 2, nothing written) rather than dropped unseen",
      code == 2 and "usage:" in out and "'cmd-nr1' is not one of its words" in out and SRV.calls == [] and open(LOG).read() == log0, out)

# --- [7] the wording
code, out = run(["plan", "--commands", commands([NR])])
check("[7] a note on a fax command is answered in the board's command queue (or on the visit's card)",
      "holds the fax and is answered in the board's command queue (or on the visit's card)" in out, out)
PEND, PEND2 = "+1850555" + "0166", "+1850555" + "0167"
NUMS = {"payers": {"ZED01": {"payer": "ZED", "status": "pending", "fax": None, "candidates": [{"fax": PEND, "source": "denial-letter 2026-12-01", "at": ""}]},
                   "ZED02": {"payer": "ZED TWO", "status": "conflict", "fax": None, "candidates": [{"fax": PEND, "source": "remit 2026-12-02", "at": ""},
                                                                                                  {"fax": PEND2, "source": "eob 2026-12-03", "at": ""}]}}}
CZ = dict(CARRIERS, ZED01="ZED", ZED02="ZED TWO")
letter("7900002", key="ZED01"); letter("7900003", key="ZED02")
letter("7900004", marker="one"); letter("7900004", marker="two", name="v7900004_HUM01_signed_final.pdf")
ZC = [cmd("cmd-z1", "7900002", carrier="ZED01"), cmd("cmd-z2", "7900003", carrier="ZED02"), cmd("cmd-z3", "7900004")]
def waits(numbers): return {d["cid"]: (v, d["line"]) for c, v, d in af.plan(ZC, numbers, CZ, {}, ())}
w0, w1 = waits(NUMS), waits(dict(NUMS, faxing_since="2026-12-10T15:00:00Z"))
check("[7] before any run has signed in to RingCentral (no faxing_since) the waits for William end 'and the first run that has the RingCentral key faxes it'",
      [w0[k][0] for k in ("cmd-z1", "cmd-z2", "cmd-z3")] == ["ASK-NUMBER", "ASK-NUMBER", "ASK-LETTER"]
      and all(w0[k][1].endswith("and the first run that has the RingCentral key faxes it") for k in w0), w0)
check("[7] ...and once a run has (faxing_since), 'and the next run faxes it'", [w1[k][0] for k in ("cmd-z1", "cmd-z2", "cmd-z3")] == ["ASK-NUMBER", "ASK-NUMBER", "ASK-LETTER"]
      and all(w1[k][1].endswith("and the next run faxes it") and "first run" not in w1[k][1] for k in w1), w1)
check("[7] number_for and find_letter called as before keep their old ending", af.number_for(NUMS, "ZED01")[1].endswith("and the next run faxes it")
      and af.number_for(NUMS, "ZED02")[1].endswith("and the next run faxes it") and af.find_letter("7900004", "HUM01", CARRIERS)[1].endswith("and the next run faxes it"))
letter("7900005"); WR = cmd("cmd-wr1", "7900005")
code, out = run(["run", "--commands", commands([WR]), "--live"], key=False)
check("[7] the no-key wait says 'sent' on the card or in chat takes the fax off the queue", code == 4 and "WAIT-RC visit 7900005" in out
      and "send it yourself and say 'sent' on its card or in chat - that takes this fax off the queue" in out, out)
letter("7900006"); HU = cmd("cmd-hu1", "7900006", made=before(5))
SRV.sent.append({"id": "9903", "creationTime": before(2), "to": [{"phoneNumber": HUM_FAX}], "type": "Fax", "direction": "Outbound"})
code, out = run(["run", "--commands", commands([HU]), "--live"])
check("[7] HELD-UNEXPLAINED asks William to say 'sent' on its card or in chat", SRV.posted == [] and "HELD-UNEXPLAINED visit 7900006" in out
      and "say 'sent' on its card or in chat; otherwise press" in out, out)
SRV.sent = [r for r in SRV.sent if r["id"] != "9903"]

# --- [9] a fax that goes through moves an older 'sent' day (an earlier appeal round) to the fax day; a same-day or newer day stays
at(2026, 12, 11, 17, 0)                                                       # noon Eastern on 12/11
for v in ("7600001", "7600002", "7600003", "7600004"): letter(v)
wq_add(WQ_WS, {"7600001": {"sent": "2026-11-01"}, "7600004": "2026-11-15"})   # William's 'sent' of an earlier round, in either form
FU = [cmd("cmd-fu%d" % i, "760000%d" % i) for i in (1, 2, 3, 4)]
code, out = run(["run", "--commands", commands(FU), "--live"])
check("[9] (setup) an older 'sent' day does not hold a newer fax command: all four are handed over", out.count("QUEUED visit 76") == 4 and len(SRV.posted) == 4, out)
wq_add(WQ_WS, {"7600002": {"sent": "2026-12-12"}, "7600003": {"sent": "2026-12-11"}})          # marked while those two were with RingCentral
tick(minutes=1)
code, out, p, errs = check_cycle()
wq = json.load(open(WQ_WS))["sent"]
check("[9] the fax day replaces an older 'sent' day (either form), written by appeal_fax.py, so the 30-day follow-up starts again",
      wq.get("7600001") == {"sent": "2026-12-11", "by": BYFAX} and wq.get("7600004") == {"sent": "2026-12-11", "by": BYFAX}, wq)
check("[9] ...a same-day or newer day is kept as it is", wq.get("7600002") == {"sent": "2026-12-12"} and wq.get("7600003") == {"sent": "2026-12-11"}, wq)

# ================================================================ 12/11/2026: the review's third look (its findings in brackets)
def fax_posts(): return [u for m, u in SRV.calls if m == "POST" and u.endswith("/extension/~/fax")]
# --- [F6] setup: round one of visit 9600001 was faxed five weeks earlier
at(2026, 11, 2, 15, 0)
letter("9600001", marker="round one"); R1 = cmd("cmd-f6r1", "9600001", made=before(30))
code, out = run(["run", "--commands", commands([R1]), "--live"])
tick(minutes=1); check_cycle()
check("[F6] (setup) round one's fax went through on 11/02", (evs("cmd-f6r1", "faxed") or [{}])[0].get("day") == "2026-11-02", evs("cmd-f6r1"))

# --- [F1] cancel goes by the time of his word: everything open from before it is taken back, a press after it is faxed
at(2026, 12, 11, 17, 30)                                                      # 12:30 Eastern on 12/11
WORD = "2026-12-11T15:30:00.000Z"                                             # his 'don't fax it' at 10:30 Eastern
letter("9100001"); letter("9100002"); letter("9100003")
FA = [cmd("cmd-f1a", "9100001", made="2026-12-11T15:00:00.000Z"), cmd("cmd-f1b", "9100001", made="2026-12-11T15:05:00.000Z"),     # presses at 10:00 and 10:05
      cmd("cmd-f1c", "9100001", made="2026-12-11T16:00:00.000Z")]                                                                  # ...and one at 11:00, after his word
board_add(*FA); FAF = os.path.join(WS, "cmds_f1.json"); json.dump(FA, open(FAF, "w"))
code, out = run(["cancel", "cmd-f1a", "--commands", FAF, "--ok", "board cmd-f1-dontfax", "--said", WORD])
check("[F1] two presses, then his word naming the older: both taken back; the press made after his word stays queued - one RESULT line saying so",
      code == 0 and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (board cmd-f1-dontfax, 2026-12-11T15:30:00Z) for visit 9100001: taken back - "
      "cmd-f1a, cmd-f1b; stays queued, made after his word - cmd-f1c; the next check gives the board their 'done' lines"
      and [last_ev(c, "closed").get("verdict") for c in ("cmd-f1a", "cmd-f1b")] == ["CANCELLED", "CANCELLED"] and not evs("cmd-f1c", "closed"), out)
code, out = run(["run", "--commands", commands(FA[:2]), "--live"])
check("[F1] ...a run with those two faxes neither - no fax POST, not even a sign-in", code == 0 and fax_posts() == [] and SRV.calls == []
      and out.count("CLOSED visit 9100001") == 2, out)
code, out = run(["run", "--commands", FAF, "--live"])
check("[F1] ...and the press made after his word is faxed (one fax POST, for it alone)", code == 0 and len(fax_posts()) == 1 and "QUEUED visit 9100001" in out
      and evs("cmd-f1c", "sending") and not evs("cmd-f1a", "sending") and not evs("cmd-f1b", "sending"), out)
FB = [cmd("cmd-f1a2", "9100002", made="2026-12-11T15:00:00.000Z"), cmd("cmd-f1b2", "9100002", made="2026-12-11T15:05:00.000Z")]
code, out = run(["cancel", "cmd-f1b2", "--commands", commands(FB), "--ok", "chat 2026-12-11", "--said", WORD])
code2, out2 = run(["run", "--commands", commands(FB), "--live"])
check("[F1] the same word naming the newer press takes back both, and the run faxes neither (no fax POST)", code == 0 and "taken back - cmd-f1a2, cmd-f1b2;" in out
      and fax_posts() == [] and SRV.posted == [] and out2.count("CLOSED visit 9100002") == 2, (out, out2))
FC = [cmd("cmd-f1a3", "9100003", made="2026-12-11T15:00:00.000Z"), cmd("cmd-f1b3", "9100003", made="2026-12-11T16:00:00.000Z"),
      cmd("cmd-f1e3", "9100003", made=WORD)]                                  # ...and one pressed at the very time of his word
code, out = run(["cancel", "cmd-f1b3", "--commands", commands(FC), "--ok", "chat 2026-12-11", "--said", WORD])
check("[F1] a word naming a press made after it takes back only those from before it (or at its very time); that press stays queued (it was dropped before)",
      code == 0 and "taken back - cmd-f1a3, cmd-f1e3; stays queued, made after his word - cmd-f1b3;" in out and not evs("cmd-f1b3", "closed"), out)
S3 = af.fold(events())
check("[F1] ...its record holds only the word, which gives the board no line", len(S3["cmd-f1b3"]["words"]) == 1 and af.derive(S3["cmd-f1b3"], CARRIERS) == (None, None)
      and "cmd-f1b3" not in [o["id"] for o in af.board_ops(S3, CARRIERS)], S3["cmd-f1b3"])
code, out = run(["run", "--commands", commands(FC), "--live"])
check("[F1] ...and the run faxes it", len(fax_posts()) == 1 and "QUEUED visit 9100003" in out and "CLOSED visit 9100003" in out, out)

# --- [F2] plan reads his word from the record: a command made before it that turns up later is closed, one made after it goes
F2B = cmd("cmd-f2b", "9200001", made="2026-12-11T15:00:00.000Z"); letter("9200001")
code, out = run(["cancel", "cmd-f2b", "--commands", commands([F2B]), "--ok", "chat 2026-12-11", "--said", WORD])
check("[F2] (setup) his word takes back the board's fax command", code == 0 and last_ev("cmd-f2b", "closed").get("verdict") == "CANCELLED", out)
LATE = cmd("cmd-chat-v9200001-20261211T1400", "9200001", made="2026-12-11T14:00:00.000Z")     # his chat 'fax it' at 9:00 Eastern, filed late by 10b
F2L = "not faxed - William took back visit 9200001's fax by his word of 2026-12-11T15:30:00Z (chat 2026-12-11), after this command was made"
code, out = run(["plan", "--commands", commands([LATE])])
check("[F2] a commands file without the command he named, with a 'fax it' made before his word: plan closes it CANCELLED, saying why",
      code == 0 and "CANCELLED visit 9200001: " + F2L in out and "RESULT appeal_fax plan: exit=0; 1 queued fax command(s) - CANCELLED 1" in out, out)
code, out = run(["plan", "--commands", commands([LATE, cmd("cmd-card-v9200001-20261211T1430", "9200001", made="2026-12-11T14:30:00.000Z")])])
check("[F2] ...two of them, both made before his word: both closed by it (his word is read before a newer command could replace the older)",
      out.count("CANCELLED visit 9200001: ") == 2 and "SUPERSEDED" not in out, out)
code, out = run(["run", "--commands", commands([LATE]), "--live"])
check("[F2] ...and run --live records that close - no fax, no RingCentral call", fax_posts() == [] and SRV.calls == []
      and last_ev(LATE["id"], "closed").get("verdict") == "CANCELLED" and last_ev(LATE["id"], "closed").get("line") == F2L, out)
NEW = cmd("cmd-chat-v9200001-20261211T1645", "9200001", made="2026-12-11T16:45:00.000Z")      # a 'fax it' after his word
code, out = run(["plan", "--commands", commands([NEW])])
code2, out2 = run(["run", "--commands", commands([NEW]), "--live"])
check("[F2] ...one made after his word is READY, and faxed", "READY visit 9200001" in out and len(fax_posts()) == 1 and "QUEUED visit 9200001" in out2, (out, out2))

# --- [F5] a command whose time cannot be read is taken back to be safe - by cancel and by plan
letter("9500001")
F5 = [cmd("cmd-f5x", "9500001", at=""), cmd("cmd-f5y", "9500001", made="2026-12-11T16:00:00.000Z")]
code, out = run(["cancel", "cmd-f5x", "--commands", commands(F5), "--ok", "board cmd-f5-dontfax", "--said", WORD])
check("[F5] cancel takes back a command whose time cannot be read, and its line says so; one made after his word stays queued",
      code == 0 and "taken back - cmd-f5x; stays queued, made after his word - cmd-f5y;" in out and last_ev("cmd-f5x", "closed").get("line")
      == "not faxed - William took back visit 9500001's fax by his word of 2026-12-11T15:30:00Z (board cmd-f5-dontfax) - this command's time cannot be read, so "
         "it is taken back to be safe" and not evs("cmd-f5y", "closed"), (out, evs("cmd-f5x")))
code, out = run(["plan", "--commands", commands([cmd("cmd-f5z", "9500001", at="not a time"), F5[1]])])
check("[F5] ...and plan closes another such command of the visit by his recorded word, while the one made after it goes on",
      "CANCELLED visit 9500001: not faxed - William took back visit 9500001's fax by his word of 2026-12-11T15:30:00Z (board cmd-f5-dontfax) - this command's "
      "time cannot be read" in out and "READY visit 9500001" in out, out)

# --- nothing open: the word is still recorded, and closes a command made before it that turns up later
NW = cmd("cmd-f7a", "9700001", by="Claude", made="2026-12-11T15:00:00.000Z")
code, out = run(["run", "--commands", commands([NW]), "--live"])
log5 = open(LOG).read()
code, out = run(["cancel", "cmd-f7a", "--commands", commands([NW]), "--ok", "chat 2026-12-11", "--said", "2026-12-11T16:30:00Z"])
w7 = new_lines(log5)
check("[F1] a word with nothing open to take back: exit 0, said so, and the word recorded (one line, nothing closed)",
      code == 0 and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (chat 2026-12-11, 2026-12-11T16:30:00Z) for visit 9700001: nothing open to "
      "take back; had already ended - cmd-f7a (NOT-WILLIAMS)" and [e["ev"] for e in w7] == ["word"] and w7[0].get("visit") == "9700001"
      and w7[0].get("said") == "2026-12-11T16:30:00Z" and w7[0].get("ok") == "chat 2026-12-11", (out, w7))
LATE7 = cmd("cmd-chat-v9700001-20261211T1600", "9700001", made="2026-12-11T16:00:00.000Z"); letter("9700001")
code, out = run(["plan", "--commands", commands([LATE7])])
check("[F1] ...a later plan of an older command for the visit closes it CANCELLED by that word",
      "CANCELLED visit 9700001: not faxed - William took back visit 9700001's fax by his word of 2026-12-11T16:30:00Z (chat 2026-12-11), after this command was made" in out, out)

# --- [F6] cancel names a fax of the visit handed over since the commands it looked at were made - never an earlier round's
at(2026, 12, 11, 17, 45)
letter("9600001", marker="round two")
H1, H2 = cmd("cmd-f6h1", "9600001", made=before(5)), cmd("cmd-f6h2", "9600001", made=before(1))          # pressed at 17:40 and 17:44
code, out = run(["run", "--commands", commands([H1]), "--live"])
tick(minutes=1); check_cycle(); tick(minutes=1)                               # it went through at 17:46
code, out = run(["cancel", "cmd-f6h2", "--commands", commands([H2]), "--ok", "chat 2026-12-11", "--said", iso()])
check("[F6] the fax handed over after the press named goes in the RESULT line (read from the record, not in the file) - round one's fax of 11/02 does not",
      code == 0 and out.strip() == "RESULT appeal_fax cancel: exit=0; William's word (chat 2026-12-11, 2026-12-11T17:47:00Z) for visit 9600001: taken back - "
      "cmd-f6h2; already handed to RingCentral - cmd-f6h1 on 2026-12-11 (too late to take back); the next check gives the board its 'done' line"
      and "cmd-f6r1" not in out, out)

# ================================================================ the record: public-safe, passes the patient-data gate unchanged
text = open(LOG).read()
ALLOWED = {"ev", "cmd", "att", "at", "n", "visit", "carrier", "cmd_at", "verdict", "line", "to", "sha256", "pages", "mid", "rc", "http", "code",
           "detail", "day", "due", "created", "modified", "errors", "bytes", "v", "said", "ok"}          # said, ok: William's word (12/11/2026)
check("every line of the record is JSON with ids, codes and dates only", all(set(e) <= ALLOWED for e in events()), [set(e) - ALLOWED for e in events() if set(e) - ALLOWED])
check("the record never holds a letter's own file name, nor a name in it (only the expected-name pattern William is asked to use)",
      "Jane" not in text and "Doe" not in text and all(re.fullmatch(r"appeal_\d+_[A-Z0-9]+_signed\.pdf", f) for f in re.findall(r"[\w.()-]+\.pdf", text)),
      re.findall(r"[\w.()-]+\.pdf", text))
payer_numbers = {c["fax"] for p in numbers().values() for c in p["candidates"]}
check("the only full telephone numbers in the record are payers' appeals fax numbers", set(re.findall(r"\+1\d{10}", text)) <= payer_numbers,
      set(re.findall(r"\+1\d{10}", text)) - payer_numbers)
spec = importlib.util.spec_from_file_location("phi_gate", os.path.join(ROOT, "tools", "mirror", "phi_gate.py")); phi = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(phi)
check("the record passes the patient-data gate unchanged (nothing to scrub, nothing refused)", phi.redact(text, {}, code=None) == text and phi.check(text) == [],
      phi.check(text))
check("the numbers register keeps payers' numbers and dates only", "Jane" not in open(NUM).read() and phi.check(open(NUM).read()) == [])

# ================================================================ the RingCentral door (ringcentral_api.py)
class Script:
    def __init__(self, answers): self.answers = list(answers); self.calls = []
    def __call__(self, method, url, headers=None, body=None):
        self.calls.append((method, url))
        if url.endswith("/oauth/token"): return 200, {}, b'{"access_token":"T","expires_in":3600}'
        a = self.answers.pop(0)
        if isinstance(a, Exception): raise a
        return a
CL = [0.0]; slept = []
s = Script([(200, {}, b'{"records":[]}')]); c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: CL[0]).sign_in()
CL[0] = 3400.0; c.get_json("/x")
check("the token is renewed before it runs out", [u for _, u in s.calls].count(rc.SERVER + rc.TOKEN_PATH) == 2, s.calls)
s = Script([(401, {}, b"{}"), (200, {}, b"{}")]); c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: 0.0)
check("a 401 signs in again once and repeats the request", c.request("GET", "/x")[0] == 200 and len(s.calls) == 4, s.calls)
del slept[:]
s = Script([(502, {}, b""), (503, {}, b""), (200, {}, b"{}")]); c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: 0.0)
check("a GET that meets a gateway error is tried again after 2 and 4 seconds", c.request("GET", "/x")[0] == 200 and slept == [2, 4], slept)
s = Script([(502, {}, b"")]); c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: 0.0)
check("a POST is never tried again", c.request("POST", "/x", body=b"x")[0] == 502 and [u for _, u in s.calls].count(rc.SERVER + "/x") == 1, s.calls)
del slept[:]
s = Script([(200, {"X-Rate-Limit-Remaining": "0", "X-Rate-Limit-Window": "60"}, b"{}"), (200, {}, b"{}")])
c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: 0.0); c.request("GET", "/x"); c.request("GET", "/y")
check("a spent rate group is waited out before the next request", slept == [60.0], slept)
s = Script([OSError("closed")]); c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: 0.0)
try: c.request("GET", "/x"); got = None
except rc.RCError as e: got = e.code
check("a network failure is exit 3", got == 3)
s = Script([(403, {}, b'{"errorCode":"CMN-401"}')]); c = rc.Client(http=s, sleep=slept.append, key=("a", "b", "c"), clock=lambda: 0.0)
try: c.get_json("/x"); got = None
except rc.RCError as e: got = (e.code, e.status, e.err)
check("an error answer carries its status and RingCentral's code", got == (6, 403, "CMN-401"), got)
check("attachment names are cut to letters, digits, '.', '_' and '-'", rc.safe_filename('Jane & Doe "x"\r\n#1.pdf') == "Jane_Doe_x_1.pdf", rc.safe_filename('Jane & Doe "x"\r\n#1.pdf'))
check("e164 accepts US numbers only", rc.e164("1 (850) 555-0100") == "+18505550100" and rc.e164("555-0100") is None and rc.e164("+44 20 7946 0000") is None)

# ================================================================ the proof's 30 days (last: the clock jumps ahead)
for f in glob.glob(os.path.join(APPEALS, "*", "fax_*")): os.remove(f)
at(2027, 1, 6, 12, 0)                                                         # 26 days after fax 7002
code, out, p, errs = check_cycle(tiff=True)
check("26 days on, a proof still not in Drive is downloaded again (TIFF saved as .tif) and the board warns it is about to go",
      os.path.exists(os.path.join(f2, "fax_confirmation_7002.json")) and os.path.exists(os.path.join(f2, "fax_sent_7002_1.tif"))
      and "NOT in Drive yet" in ops_of(p).get(F["id"], {}).get("set", {}).get("result", ""), (os.listdir(f2), ops_of(p).get(F["id"])))
for f in glob.glob(os.path.join(APPEALS, "*", "fax_*")): os.remove(f)
at(2027, 1, 11, 12, 0)                                                        # 31 days after
code, out, p, errs = check_cycle()
check("31 days on, nothing is asked of RingCentral for it and the board says RingCentral no longer keeps it",
      not any("/message-store/7002" in u for _, u in SRV.calls) and "RingCentral no longer keeps it" in ops_of(p).get(F["id"], {}).get("set", {}).get("result", ""),
      (SRV.calls, ops_of(p).get(F["id"])))

print("\ntest_appeal_fax: %d checks, %d failed" % (RAN[0], len(FAILS)))
sys.exit(1 if FAILS else 0)
