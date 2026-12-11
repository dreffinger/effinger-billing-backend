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
        self.created = None; self.default_status = "Sent"; self.log_at_post = []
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
A = cmd("cmd-1733843000001", "1000001", file=os.path.join(WS, "other.pdf"))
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
pl = re.search(r"PROOF visit 1000001 message 7001: (\d+) file\(s\), (\d+) bytes .* proof-saved 7001 --files (\d+) --bytes (\d+)", out)
check("check prints how to confirm the Drive copy of each proof", pl is not None, out)
code, o2 = run(["proof-saved", "7001", "--files", pl.group(3), "--bytes", str(int(pl.group(4)) - 1)])
check("a Drive copy that does not match the proof here is refused (exit 2)", code == 2 and "REFUSED" in o2, o2)
code, o2 = run(["proof-saved", "7001", "--files", pl.group(3), "--bytes", pl.group(4)])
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
P2 = cmd("cmd-p2", "5000005", made=iso(CLOCK[0] - datetime.timedelta(minutes=10)))          # made before the failure was known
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

# ================================================================ the record: public-safe, passes the patient-data gate unchanged
text = open(LOG).read()
ALLOWED = {"ev", "cmd", "att", "at", "n", "visit", "carrier", "cmd_at", "verdict", "line", "to", "sha256", "pages", "mid", "rc", "http", "code",
           "detail", "day", "due", "created", "modified", "errors", "bytes", "v"}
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
