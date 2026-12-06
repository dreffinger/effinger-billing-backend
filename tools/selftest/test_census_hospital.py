#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test: the practice census meets THE ONE HOSPITAL VISIT, 12/5/2026)
# Decides: nothing. Two changes of 12/5/2026 shape the same request of the charge feed's import: the practice census (GV on the visit
#   lines of a hospice chart - pull request 50) and the one inpatient hospital visit of a clinician that carries 1123F AND M0004, both
#   lines or neither (pull request 51). This test runs scripts/helpers/claimocity_import.py INSIDE this process - a fresh load for every
#   run, the way test_quality_nights.py does - against a stand-in AdvancedMD (amd / resave / txh modules) and the REAL
#   scripts/helpers/census_advice.py, whose one read answers from a file of this test (test_census_advice.py's way). No AdvancedMD, no
#   practice database, no network, no patient data: every chart id, name and date is invented. It proves, for a hospice chart's
#   hospital visit:
#     - GV goes on the visit line only; 1123F and M0004 never carry a modifier; every send carries both lines or neither;
#     - before GV at entry is proven the visit goes in without GV (the census's reporting-line rule), after the proof with GV;
#     - refused with GV, it is sent again without GV (both lines) only after two strict reads show the chart free of it; when they
#       cannot, NO step sends it again (a failed row and NOT ENTERED, for William); refused with and without GV, it goes in plain -
#       never in the 1123F-only form; a send that ends in an error is never sent again;
#     - GV stopped or proven earlier in the same run is what the hospital visit gets; with the census unreadable, the pair goes in
#       exactly as without the census;
#     - when the pair is cleared after its 1123F line was built (M0004 does not ride after all), the visit keeps its GV: the census's
#       reporting-line rule runs after the clearing;
#     - the next batch's hospital ledger reads each try once.
#   Written from the review of the merge of the two pull requests (12/5/2026), which ran these cases before the merge was kept.
# Run: env -u NEON_DATABASE_URL -u DATABASE_URL python3 tools/selftest/test_census_hospital.py [checkout]   (exit 1 on any failure;
#   checkout = another copy of the repository to load the two helpers from, e.g. one with a deliberate breakage; default: this one)
import os, sys
sys.dont_write_bytecode = True                      # nothing written beside the import in the checkout (no __pycache__)
import json, re, types, io, contextlib, tempfile, importlib.util, atexit, shutil, time as _real_time
import xml.etree.ElementTree as ET
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("this self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
for _k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"): os.environ[_k] = "http://127.0.0.1:9"
os.environ.update(NO_PROXY="", no_proxy="", PYTHONDONTWRITEBYTECODE="1")
for _k in ("NEON_DATABASE_URL", "DATABASE_URL", "CENSUS_ADVICE", "QUALITY_CODE", "MVP_CODE", "HOSPITAL_PAIR"): os.environ.pop(_k, None)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TREE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT      # the checkout the import and the census helper are loaded from
HELPER = os.path.join(TREE, "scripts", "helpers", "claimocity_import.py")
CENSUS_REAL = os.path.join(TREE, "scripts", "helpers", "census_advice.py")
if not (os.path.isfile(HELPER) and os.path.isfile(CENSUS_REAL)):
    sys.exit("no scripts/helpers/claimocity_import.py and census_advice.py in %s" % TREE)
def _files():      # every file of the checkout with its size and time of writing (.git left out): nothing may be written beside the helpers
    out = {}
    for d, subs, fs in os.walk(TREE):
        subs[:] = [s for s in subs if s != ".git"]
        for f in fs:
            p = os.path.join(d, f)
            try: st = os.stat(p); out[p] = (st.st_size, st.st_mtime_ns)
            except OSError: out[p] = None
    return out
BEFORE = _files()
WORK = tempfile.mkdtemp(prefix="census_hospital_"); atexit.register(shutil.rmtree, WORK, True)
for _d in ("ws", "repo", "home"): os.makedirs(os.path.join(WORK, _d))
os.environ.update(BILLING_WORKSPACE=os.path.join(WORK, "ws"), EHPA_REPO=os.path.join(WORK, "repo"), HOME=os.path.join(WORK, "home"))
os.environ.pop("EHPA_WS", None)

QP = "pcode65441"; MP = "pcode692183"; GV = "mcode713"
PCODE = {"99223": "pcode65084", "99232": "pcode65089", "99309": "pcode65119"}      # checked against the loaded import below
CPT_OF = dict({v: k for k, v in PCODE.items()}, **{QP: "1123F", MP: "M0004"})
NPI = "1225327380"
HOSP_B = "HCA Florida Capital Hospital"; NURS_B = "Aspire of Tallahassee"
MED = ("ins1", "car6085", "01/01/2020", "", "1")
DOB = "1940" + "0215"                                                                   # written in two pieces, as the repository's self-tests write it
FAULT_ANSWER = "<PPMDResults><Error><Fault><detail>the session ended</detail></Fault></Error></PPMDResults>"
GOOD_ANSWER = "<PPMDResults><Results><patient><chargelist>%s</chargelist></patient></Results><Error /></PPMDResults>"
CHG_RE = re.compile(r'<charge id=""(?:(?!</charge>).)*</charge>')
def digits(x): return re.sub(r"\D", "", str(x or ""))

class Practice:
    """A stand-in AdvancedMD. Options:
      refuse_gv     a charge call that carries GV is answered with a Fault (nothing stored)
      refuse_lines  a charge call that carries the 1123F or the M0004 line is answered with a Fault
      refuse_all    every charge call is answered with a Fault
      partial       when it refuses a call it KEEPS the visit's first line all the same (the chart then shows part of the visit)
      partial_after the same, but only when it refuses a SECOND call for the same visit (the first refusal keeps nothing)
      strict        "" = the strict read (gettxhistory) answers the chart as it is | "fault" = every strict read of a chart it refused a call of is a Fault
      lenient_fault the import's OWN read of a chart it refused a call of (until 12/5/2026 txh.fetch, the lenient read; now chart_history) answers a parsed Fault
      timeout_gv    a charge call that carries GV ends in a time-out (nothing stored)
      timeout_again a charge call for a visit it refused before ends in a time-out"""
    def __init__(self, **opts):
        self.o = dict(refuse_gv=False, refuse_lines=False, refuse_all=False, partial=False, partial_after=False, strict="", lenient_fault=False, timeout_gv=False, timeout_again=False)
        self.o.update(opts)
        self.charts = {}; self.visits = {}; self.charges = {}; self.vseq = 500; self.cseq = 9000
        self.posts = []; self.calls = []; self.strict = []; self.lenient = []; self.details = []; self.refused_pat = set(); self.refused_vis = set(); self.log = []
    def chart(self, pid, plans=(MED,), order="1"): self.charts[pid] = {"pid": pid, "plans": [tuple(x) for x in plans], "order": order, "resp": "resp" + digits(pid)}
    def old_charge(self, pid, cpt, dos, fee="141.00", fac=NURS_B):
        self.vseq += 1; vid = "vst%d" % self.vseq; self.cseq += 1; cid = "charge%d" % self.cseq
        self.visits[vid] = {"pid": pid, "date": dos, "charges": [cid], "entered": False, "attrs": {}}
        self.charges[cid] = {"pid": pid, "vid": vid, "pcode": PCODE.get(cpt, "pcodeX"), "cpt": cpt, "dos": dos, "pos": "31", "fee": fee, "void": False, "mod": "", "facname": fac, "kept_on_refusal": False}
    def msg(self, action, cls, attrs=None, children=""): return '<ppmdmsg action="%s" class="%s"%s>%s</ppmdmsg>' % (action, cls, "".join(' %s="%s"' % kv for kv in (attrs or {}).items()), children)
    def _store(self, vid, a, raw, kept=False):
        v = self.visits[vid]; self.cseq += 1; cid = "charge%d" % self.cseq; v["charges"].append(cid)
        self.charges[cid] = {"pid": v["pid"], "vid": vid, "pcode": a["proccode"], "cpt": CPT_OF.get(a["proccode"], a["proccode"]), "dos": a["begindate"], "pos": a["pos"], "fee": a["fee"], "void": False,
                             "mod": a.get("modcodes", ""), "facname": v["attrs"].get("facility", ""), "kept_on_refusal": kept}
        return cid
    def post(self, body, timeout=0):
        self.posts.append(body); o = self.o
        if 'action="gettxhistory"' in body: return self._history(body)
        if 'action="getdemographic"' in body:
            c = self.charts[re.search(r'patientid="(pat\d+)"', body).group(1)]
            return '<r><patient id="%s" respparty="%s" insorder="%s" deceased=""/>%s</r>' % (c["pid"], c["resp"], c["order"], "".join('<insplan id="%s" carrier="%s" begindate="%s" enddate="%s" subscriber="x" sequence="%s"/>' % p for p in c["plans"]))
        if 'action="addvisit"' in body:
            a = dict(re.findall(r'(\w+)="([^"]*)"', re.search(r"<appt [^>]*>", body).group(0)))
            self.vseq += 1; vid = "vst%d" % self.vseq; self.visits[vid] = {"pid": a["patient"], "date": a["date"], "charges": [], "entered": True, "attrs": a}
            return '<r><visit id="%s"/></r>' % vid
        if 'action="updvisitwithnewcharges"' in body:
            vid = re.search(r'<visit id="(vst\d+)"', body).group(1); v = self.visits[vid]
            sent = [(dict(re.findall(r'(\w+)="([^"]*)"', raw[:raw.index(">")])), raw) for raw in CHG_RE.findall(body)]
            gv = GV in body; lines = any(a["proccode"] in (QP, MP) for a, _ in sent)
            call = {"pid": v["pid"], "visit": vid, "lines": [(CPT_OF.get(a["proccode"], a["proccode"]), a.get("modcodes", ""), a.get("pos", "")) for a, _ in sent], "gv": gv, "answer": ""}
            self.calls.append(call)
            if (o["timeout_gv"] and gv) or (o["timeout_again"] and vid in self.refused_vis): call["answer"] = "time-out"; raise TimeoutError("read timed out")
            if o["refuse_all"] or (o["refuse_gv"] and gv) or (o["refuse_lines"] and lines):
                was = vid in self.refused_vis; self.refused_pat.add(v["pid"]); self.refused_vis.add(vid); call["answer"] = "refused"
                if (o["partial"] or (o["partial_after"] and was)) and not v["charges"]: self._store(vid, sent[0][0], sent[0][1], kept=True)
                return "<r><Fault><detail>the charge is not accepted</detail></Fault></r>"
            if v["charges"]: self.log.append(("SECOND WRITE on a visit that already holds charges", vid, [self.charges[c]["cpt"] for c in v["charges"]]))
            ids = [self._store(vid, a, raw) for a, raw in sent]; call["answer"] = "stored"
            return '<r><visit id="%s">%s</visit></r>' % (vid, "".join('<charge id="%s" fee="%s" pos="%s"/>' % (c, self.charges[c]["fee"], self.charges[c]["pos"]) for c in ids))
        if 'action="updextrainsinfo"' in body:
            m = re.search(r'hospitalizationfrom="([^"]*)"', body); return '<Results><extins id="1" hospitalizationfrom="%s"/></Results>' % (m.group(1) if m else "")
        return "<r/>"
    def _history(self, body):
        """the census's STRICT read: a page of a chart's history (every chart here fits one page), or a visit's own history"""
        num = re.search(r' patientid="(\d+)"', body).group(1); page = int(re.search(r' pagenumber="(\d+)"', body).group(1)); visit = re.search(r' visitid="(\d*)"', body).group(1)
        self.strict.append((num, page, visit)); pid = "pat" + num
        if self.o["strict"] == "fault" and pid in self.refused_pat: return FAULT_ANSWER
        rows = [(k, c) for k, c in sorted(self.charges.items(), key=lambda kv: int(kv[0][6:])) if c["pid"] == pid]
        if visit != "0": rows = [(k, c) for k, c in rows if digits(c["vid"]) == visit]
        elif page > 1: rows = []
        return GOOD_ANSWER % "".join('<charge id="%s" proccode="%s" dos="%s" void="%s" fee="%s" visit="%s"/>' % (k, c["cpt"], c["dos"], "1" if c["void"] else "0", c["fee"], c["vid"]) for k, c in rows)
    def detail(self, cid):
        cid = digits(cid); self.details.append(cid); c = self.charges.get("charge" + cid)
        if c is None: return "<r><Fault>charge not found</Fault></r>"
        v = self.visits[c["vid"]]
        rows = "".join('<charge id="%s" proccode="%s" modcodes="%s" fee="%s" void="%s" insbilled="0" datebilled="" respparty="%s"><insbilllist></insbilllist></charge>' % (
            k, self.charges[k]["pcode"], self.charges[k]["mod"], self.charges[k]["fee"], "1" if self.charges[k]["void"] else "0", self.charts.get(self.charges[k]["pid"], {}).get("resp", "")) for k in v["charges"])
        return '<r><patient id="%s"/><visit id="%s" episode="eps1" refplan="" insorder="1"/><chargelist>%s</chargelist></r>' % (digits(c["pid"]), c["vid"], rows)
    def fetch(self, num):
        """the import's OWN read of a chart (until 12/5/2026 txh.fetch, the lenient read; since pull request 55 page 1 of chart_history, which the run hook below points here):
        the chart's history - after a refusal, with lenient_fault, a parsed Fault (as the real one answers)"""
        num = digits(num); pid = "pat" + num; after = pid in self.refused_pat; self.lenient.append((num, after))
        if after and self.o["lenient_fault"]: return ET.fromstring(FAULT_ANSWER)
        root = ET.Element("r")
        for k, c in sorted(self.charges.items(), key=lambda kv: int(kv[0][6:])):
            if c["pid"] == pid: ET.SubElement(root, "charge", {"id": k, "proccode": c["cpt"], "dos": c["dos"], "void": "1" if c["void"] else "0", "fee": c["fee"], "facname": c.get("facname") or ""})
        return root
    def modules(self):
        a = types.ModuleType("amd"); a.msg = self.msg; a.post = self.post; a._msgtime = lambda: "t"; a.login_cached = lambda: None
        r = types.ModuleType("resave"); r.detail = self.detail
        t = types.ModuleType("txh"); t.fetch = self.fetch
        for m in (a, r, t): m.STAND_IN = True
        return {"amd": a, "resave": r, "txh": t}

def hl7_msg(fid, fac, admit, lines, npi=NPI):
    def ft1(cpt, dos):
        f = ["FT1"] + [""] * 25; f[4] = dos; f[10] = "1"; f[19] = "I10"; f[25] = cpt + "^x"; return "|".join(f)
    pv1 = ["PV1", "1", "I", "", "", "", "", npi + "^x"] + [""] * 36 + [admit]
    return "MSH|^~\\&|feed|" + fac + "|x|x|20261202||DFT^P03|1|P|2.3\rPID|1||" + fid + "\r" + "|".join(pv1) + "\r" + "".join(ft1(c, d) + "\r" for c, d in lines)

class Clock:
    """the import's own 'time': every wait is kept and none is waited; monotonic moves by the waits"""
    def __init__(self): self.now = 1000.0; self.slept = []
    def __getattr__(self, k): return getattr(_real_time, k)
    def sleep(self, s): self.slept.append(s); self.now += s
    def monotonic(self): return self.now

# the census: the REAL helper, from a stand-in repository clone, its ONE read answered from a file (test_census_advice.py's WRAP)
CLONE = os.path.join(WORK, "clone_helpers"); os.makedirs(CLONE); ROWS_FILE = os.path.join(WORK, "census_rows.json")
WRAP = ("import importlib.util, json, datetime\n_s = importlib.util.spec_from_file_location('census_advice_real', %r); m = importlib.util.module_from_spec(_s); _s.loader.exec_module(m)\n"
        "m.today = lambda: datetime.date(2026, 12, 5)\n"
        "def _rows(*a, **k):\n    j = json.load(open(%r))\n    if isinstance(j, dict) and j.get('raise'): raise RuntimeError('stand-in')\n    return (j, '') if isinstance(j, list) else (None, str(j.get('why')))\n"
        "m.fetch = _rows\ncensus, gv_due, line = m.census, m.gv_due, m.line\n") % (CENSUS_REAL, ROWS_FILE)
open(os.path.join(CLONE, "census_advice.py"), "w").write(WRAP)
HOSPICE = [{"chart_id": "pat5001", "hospice": True, "hospice_since": "2026-11-01", "as_of": "2026-12-04"},
           {"chart_id": "pat5002", "hospice": True, "hospice_since": "2026-11-01", "as_of": "2026-12-04"},
           {"chart_id": "pat5003", "hospice": False, "as_of": "2026-12-04"}]
json.dump(HOSPICE, open(ROWS_FILE, "w"))
SNAP = os.path.join(WORK, "ws", "patient_db", "census_snapshot.json")

class Night:
    """one workspace folder; run() = one process of the routine: a FRESH load of the import, then main()"""
    def __init__(self, name):
        self.dir = os.path.join(WORK, name); os.makedirs(os.path.join(self.dir, "registers")); os.makedirs(os.path.join(self.dir, "hl7")); self.n = 0
        json.dump({"I10": "dcode1", "E119": "dcode2"}, open(os.path.join(self.dir, "dx.json"), "w"))
    def put(self, name, obj): json.dump(obj, open(os.path.join(self.dir, "registers", name), "w"), indent=1)
    def get(self, name):
        p = os.path.join(self.dir, "registers", name); return json.load(open(p)) if os.path.exists(p) else None
    def batch(self, stamp, msgs):
        hd = os.path.join(self.dir, "hl7", stamp); os.makedirs(hd, exist_ok=True)
        open(os.path.join(hd, "a.hl7"), "w").write("".join(hl7_msg(m["pid"], m["_fac"], m.get("_admit", ""), [(c["cpt"], c["dos"]) for c in m["FT1"]], m.get("_npi", NPI)) for m in msgs))
        json.dump([dict({k: v for k, v in m.items() if not k.startswith("_")}, file="a") for m in msgs], open(os.path.join(self.dir, "feed_parsed_%s.json" % stamp), "w"))
        json.dump({m["name"].upper().strip() + "|" + m["dob"][:8]: {"resolved": m["_chart"]} for m in msgs}, open(os.path.join(self.dir, "feed_match_%s.json" % stamp), "w"))
    def run(self, stamp, practice, hook=None, hospital_pair=None):
        mods = practice.modules(); keys = ("FEED_STAMP", "FEED_HL7_DIR", "FEED_DX_CACHE", "FEED_CHART_PREFIX", "DECEASED_CACHE", "QUALITY_CODE", "MVP_CODE", "HOSPITAL_PAIR", "CENSUS_ADVICE")
        old_env = {k: os.environ.get(k) for k in keys}; old_mod = {k: sys.modules.get(k) for k in mods}; old_cwd = os.getcwd(); old_argv = sys.argv[:]
        old_sleep = _real_time.sleep; buf = io.StringIO(); exc = None; m = None
        try:
            os.chdir(self.dir); os.environ.update(FEED_STAMP=stamp, FEED_HL7_DIR=os.path.join(self.dir, "hl7", stamp), FEED_DX_CACHE=os.path.join(self.dir, "dx.json"))
            for k in ("FEED_CHART_PREFIX", "DECEASED_CACHE", "QUALITY_CODE", "MVP_CODE", "HOSPITAL_PAIR", "CENSUS_ADVICE"): os.environ.pop(k, None)
            if hospital_pair is not None: os.environ["HOSPITAL_PAIR"] = hospital_pair
            sys.modules.update(mods); _real_time.sleep = lambda *_a: None; self.n += 1
            if not all(getattr(sys.modules.get(k), "STAND_IN", False) is True for k in ("amd", "resave", "txh")): raise RuntimeError("the stand-in modules are not in place")
            spec = importlib.util.spec_from_file_location("claimocity_import_hc_%s_%d" % (os.path.basename(self.dir), self.n), HELPER); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            if not (m.amd is mods["amd"] and m.resave is mods["resave"] and m.txh is mods["txh"]): raise RuntimeError("the import did not load the stand-in modules")
            # 12/6/2026 (pull request 55): the import's own reads of a chart go out through its own page request; answered as txh.fetch was (page 1 = the whole chart, later pages
            # empty), so the census's strict reads stay the only gettxhistory requests post() sees
            m._history_page = lambda num, page: mods["txh"].fetch(num) if page == 1 else ET.fromstring(GOOD_ANSWER % "")
            if hook: hook(m)
            sys.argv = ["claimocity_import.py", "--all"]
            with contextlib.redirect_stdout(buf): m.main()
        except BaseException as e: exc = e
        finally:
            _real_time.sleep = old_sleep; sys.argv = old_argv; os.chdir(old_cwd)
            for k, v in old_env.items():
                if v is None: os.environ.pop(k, None)
                else: os.environ[k] = v
            for k, v in old_mod.items():
                if v is None: sys.modules.pop(k, None)
                else: sys.modules[k] = v
        return m, buf.getvalue(), self.get("feed_import_%s.json" % stamp), exc

def hook_for(clock, confirm=True, mvp_second_no=False):
    def hook(m):
        m.CENSUS_REPO = CLONE; m.time = clock      # the census from the stand-in clone; the import's waits kept, none waited
        if confirm:                                 # the reporting lines' pilot taken as proven (as test_census_advice.py's confirm=True): the hospital pair needs it
            _qs = m.quality_state
            def _q(*a, **k):
                r = _qs(*a, **k); m.QUALITY.update(confirmed=True); return r
            m.quality_state = _q
        if mvp_second_no:                           # build()'s own M0004 question for the hospital line (the SECOND, after the one that let the line carry the pair) says no:
            _md = m.mvp_due; _n = [0]               # the 1123F line is built, then the pair is cleared - both lines or neither
            def _mvp(*a, **k):
                if k.get("hospital") is True:
                    _n[0] += 1
                    if _n[0] % 2 == 0: return False
                return _md(*a, **k)
            m.mvp_due = _mvp
    return hook

def vrow(): return {"v": 3, "visits": [], "decision": "RELEASE", "hold": [], "fixes": [], "lead": {"code": "FLO02", "seq": "1", "why": "stand-in", "qmb": False}}
PRIOR_SHOWN = {"created": [], "skipped": [], "failed": [], "census": {"line": "CENSUS: x", "gv_visits": 3, "gv_shown": 1}}      # an earlier batch proved GV at entry
HMSG = {"pid": "f5001", "name": "ZZ HOSP 01", "dob": DOB, "FT1": [{"cpt": "99223", "dos": "20261202", "dx": "I10", "units": "1"}], "_fac": HOSP_B, "_admit": "20261202", "_npi": NPI, "_chart": "pat5001"}
NMSG = {"pid": "f5002", "name": "ZZ NURS 02", "dob": DOB, "FT1": [{"cpt": "99309", "dos": "20261202", "dx": "I10", "units": "1"}], "_fac": NURS_B, "_npi": NPI, "_chart": "pat5002"}
H2MSG = {"pid": "f5001", "name": "ZZ HOSP 01", "dob": DOB, "FT1": [{"cpt": "99232", "dos": "20261203", "dx": "I10", "units": "1"}], "_fac": HOSP_B, "_admit": "20261202", "_npi": NPI, "_chart": "pat5001"}
STAMP = "20261203T1240Z"; STAMP2 = "20261204T1240Z"

def scenario(name, prior_shown=False, msgs=(HMSG, NMSG), hospital_pair=None, confirm=True, mvp_second_no=False, **opts):
    p = Practice(**opts); ws = Night(name)
    for pid in ("pat5001", "pat5002"): p.chart(pid); p.old_charge(pid, "99309", "10/03/2026")
    ws.put("feed_verify_20261101T0000Z.json", {"pat5001": vrow()})      # only the hospital chart is released with Medicare leading: only its visit can carry the reporting lines
    if prior_shown: ws.put("feed_import_20261101T1200Z.json", PRIOR_SHOWN)
    if os.path.exists(SNAP): os.remove(SNAP)
    clock = Clock(); ws.batch(STAMP, list(msgs))
    m, out, reg, exc = ws.run(STAMP, p, hook=hook_for(clock, confirm, mvp_second_no), hospital_pair=hospital_pair)
    return summarize(name, m, out, reg, exc, p, clock, ws)

def next_night(res, msgs=(H2MSG,), **opts):
    """the next batch in the same workspace (the stand-in keeps what it stored): what that run's ledgers read from the scenario's register"""
    p = res["practice"]; ws = res["ws"]; p.o.update(dict(refuse_gv=False, refuse_lines=False, refuse_all=False, partial=False, partial_after=False, strict="", lenient_fault=False, timeout_gv=False, timeout_again=False), **opts)
    p.calls.clear(); p.strict.clear(); p.lenient.clear(); p.refused_pat.clear(); p.refused_vis.clear()
    if os.path.exists(SNAP): os.remove(SNAP)
    clock = Clock(); ws.batch(STAMP2, list(msgs))
    m, out, reg, exc = ws.run(STAMP2, p, hook=hook_for(clock, True))
    return summarize(res["name"] + "+next", m, out, reg, exc, p, clock, ws)

def summarize(name, m, out, reg, exc, p, clock, ws):
    reg = reg or {}
    lines = out.splitlines()
    created = [{k: r.get(k) for k in ("pid", "visit", "cpts", "quality_codes", "mvp_codes", "quality_charge", "mvp_charge", "quality_hospital", "hospital_refused", "hospital_not_stored", "quality_skipped", "pos_lines", "charges") if k in r} for r in reg.get("created", [])]
    failed = [{"pid": r.get("pid"), "quality_hospital": (r.get("info") or {}).get("quality_hospital"), "stored": r.get("stored"), "empty_visit": r.get("empty_visit"), "quality_unknown": r.get("quality_unknown"), "provisional": r.get("provisional"),
               "mvp_tried": (r.get("info") or {}).get("mvp_tried"), "err": str(r.get("err"))[:160]} for r in reg.get("failed", [])]
    mg = reg.get("mvp_gate") or {}; qg = reg.get("quality_gate") or {}
    stored = {vid: [(p.charges[c]["cpt"], p.charges[c]["mod"], p.charges[c]["pos"], "kept on refusal" if p.charges[c]["kept_on_refusal"] else "") for c in v["charges"]] for vid, v in p.visits.items() if v.get("entered")}
    return {"name": name, "exc": repr(exc) if exc else "", "calls": [dict(c) for c in p.calls], "strict": list(p.strict), "lenient_after_refusal": [x for x in p.lenient if x[1]], "waits": list(clock.slept),
            "created": created, "failed": failed, "census": reg.get("census"), "census_lines": [l for l in lines if l.startswith("CENSUS")],
            "gv_lines": [l for l in lines if l.startswith("GV AT ENTRY")], "hosp_lines": [l for l in lines if l.startswith("HOSPITAL PAIR")],
            "q_line": next((l for l in lines if l.startswith("QUALITY 1123F:")), ""), "m_line": next((l for l in lines if l.startswith("QUALITY M0004:")), ""),
            "done": next((l for l in lines if l.startswith("DONE ")), ""), "other": [l for l in lines if l.startswith(("FAULT", "ERR", "OPTION CODE", "QUALITY CODE"))],
            "hospital_gate": mg.get("hospital"), "mvp_probe": mg.get("probe"), "mvp_off": mg.get("off"), "q_probe": qg.get("probe"), "q_off": qg.get("off"),
            "q_stuck": [{k: s.get(k) for k in ("chart", "visit", "fault", "hospital", "admit", "cpts", "what")} for s in (qg.get("stuck") or [])],
            "stored_now": stored, "double": list(p.log), "census_state": ({k: (m.CENSUS.get(k) if k != "n" else dict(m.CENSUS["n"])) for k in ("off", "how", "proven", "last", "n")} if m is not None else None),
            "mvp_state": ({"hosp_tries": {" ".join(map(str, k)): v for k, v in (m.MVP.get("hosp_tries") or {}).items()}, "hosp_run": m.MVP.get("hosp_run"), "hospital_off": m.MVP.get("hospital_off")} if m is not None else None),
            "pcode_ok": (m is not None and all(m.PCODE.get(k) == v for k, v in PCODE.items()) and m.QUALITY_PCODE == QP and m.MVP_PCODE == MP and m.CENSUS_GV == GV),
            "practice": p, "ws": ws, "out": out}

FAILS = []; N_CHECKS = [0]
def check(label, cond, show):
    N_CHECKS[0] += 1
    print(("ok   " if cond else "FAIL ") + label)
    if not cond:
        FAILS.append(label); print("     ->", json.dumps(show, default=str)[:1500])
def hcalls(r, pid="pat5001"): return [c for c in r["calls"] if c["pid"] == pid]
def mods(c): return [(cpt, mod) for cpt, mod, _pos in c["lines"]]
def crow(r, pid="pat5001"): return [x for x in r["created"] if x["pid"] == pid]
def frow(r, pid="pat5001"): return [x for x in r["failed"] if x["pid"] == pid]

R = {}
# S1 - GV at entry NOT proven yet: the qualifying hospital visit carries 1123F AND M0004, no GV anywhere (census_why 'report')
R["S1"] = scenario("S1")
# S2 - proven (an earlier batch's register shows gv_shown): GV on the hospital VISIT line only
R["S2"] = scenario("S2", prior_shown=True)
# S3 - proven, refused WITH GV, the strict reads show the chart free: sent again without GV with BOTH lines, accepted
R["S3"] = scenario("S3", prior_shown=True, refuse_gv=True)
# S4 - proven, refused with GV, the chart NOT shown free: (a) it shows part of the visit, (b) it cannot be read (strict and lenient reads answer a Fault)
R["S4a"] = scenario("S4a", prior_shown=True, refuse_gv=True, partial=True)
R["S4b"] = scenario("S4b", prior_shown=True, refuse_gv=True, strict="fault", lenient_fault=True)
# S5 - proven, refused with GV AND without GV (with both lines): (a) the plain visit is taken, (b) everything is refused
R["S5a"] = scenario("S5a", prior_shown=True, refuse_gv=True, refuse_lines=True)
R["S5b"] = scenario("S5b", prior_shown=True, refuse_all=True)
# S6 - the hospital visit does not qualify for the pair (HOSPITAL_PAIR=off): plain census behaviour; (a) not proven, (b) proven; (c) the pilot not proven (no pair either)
R["S6a"] = scenario("S6a", hospital_pair="off")
R["S6b"] = scenario("S6b", prior_shown=True, hospital_pair="off")
R["S6c"] = scenario("S6c", prior_shown=True, confirm=False)
# extra: (S7) proven, the send WITH GV ends in a time-out; (S8) proven, refused with GV, chart free, the second send (no GV, both lines) ends in a time-out
R["S7"] = scenario("S7", prior_shown=True, timeout_gv=True)
R["S8"] = scenario("S8", prior_shown=True, refuse_gv=True, timeout_again=True)
# extra: (S9) proven, the NURSING visit goes first and AdvancedMD refuses GV: GV at entry stops in this run, then the hospital visit ('stop'): the pair without GV
R["S9"] = scenario("S9", prior_shown=True, msgs=(NMSG, HMSG), refuse_gv=True)
# extra: (S10) the census cannot be read (the census is off for the run): the hospital pair as on main - both lines, no GV anywhere
json.dump({"raise": True}, open(ROWS_FILE, "w"))
try: R["S10"] = scenario("S10", prior_shown=True)
finally: json.dump(HOSPICE, open(ROWS_FILE, "w"))
# extra: (S11) not proven at the start; the NURSING visit goes first with GV and is read back - GV at entry PROVEN in this run - then the hospital visit
R["S11"] = scenario("S11", msgs=(NMSG, HMSG))
# extra: (S12) proven, refused with GV, the strict reads show the chart free, the send WITHOUT GV (both lines) is refused too AND AdvancedMD keeps part of it: no third send
R["S12"] = scenario("S12", prior_shown=True, refuse_gv=True, refuse_lines=True, partial_after=True)
# extra: (S13) NOT proven; the hospital line may carry the pair, but build()'s own M0004 answer is no: the 1123F line is built and the pair cleared - the visit then carries
# no reporting line, so the census's reporting-line rule (which runs AFTER the clearing) leaves its GV on
R["S13"] = scenario("S13", mvp_second_no=True)
# ... and the next batch's ledgers after S3, S4a, S5a, S5b (a follow-up hospital visit of the same stay)
N = {k: next_night(R[k]) for k in ("S3", "S4a", "S5a", "S5b")}

H = [("99223", "")]; HG = [("99223", GV)]; PAIR = [("1123F", ""), ("M0004", "")]
for k, r in list(R.items()) + [(k + "+next", r) for k, r in N.items()]:
    check("%s: the import ended by itself, and the PCODE table this test uses is the import's" % k, r["exc"] == "" and r["pcode_ok"], (r["exc"], r["pcode_ok"]))
    check("%s: no charge call wrote into a visit that already held charges" % k, r["double"] == [], r["double"])
r = R["S1"]
check("S1: ONE charge request for the hospital visit, the visit line + 1123F + M0004, no modifier on any line (no GV anywhere)", [mods(c) for c in hcalls(r)] == [H + PAIR] and not any(c["gv"] for c in hcalls(r)), [mods(c) for c in hcalls(r)])
check("S1: the row says quality_hospital and carries both charges", len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True and crow(r)[0].get("quality_charge") and crow(r)[0].get("mvp_charge"), crow(r))
check("S1: the census counts it as a hospice visit entered without GV ('report')", (r["census"] or {}).get("gv_without", 0) >= 1 and "a reporting line before GV at entry is proven 1" in (r["census_lines"] or [""])[0], (r["census"], r["census_lines"]))
check("S1: the hospital try is counted once (gate tries prof13 2026 = 1, one row 'waiting')", (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1} and [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["waiting"], r["hospital_gate"])
r = R["S2"]
check("S2: ONE request; GV on the hospital VISIT line only, 1123F and M0004 with no modifier", [mods(c) for c in hcalls(r)] == [HG + PAIR], [mods(c) for c in hcalls(r)])
check("S2: the row says quality_hospital; one hospital try, row 'waiting'", len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1}
      and [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["waiting"], (crow(r), r["hospital_gate"]))
check("S2: AdvancedMD keeps GV on the visit line only (stored)", [x[:2] for v in r["stored_now"].values() for x in v if x[0] in ("99223", "1123F", "M0004")] == HG + PAIR, r["stored_now"])
r = R["S3"]
check("S3: two requests for the hospital visit: with GV + both lines (refused), then WITHOUT GV + both lines (stored)", [mods(c) for c in hcalls(r)] == [HG + PAIR, H + PAIR] and [c["answer"] for c in hcalls(r)] == ["refused", "stored"], [(mods(c), c["answer"]) for c in hcalls(r)])
check("S3: two strict reads showed the chart free before the second send (no lenient read after the refusal)", [x for x in r["strict"] if x[0] == "5001" and x[2] == "0"] == [("5001", 1, "0"), ("5001", 1, "0")] and not [x for x in r["lenient_after_refusal"] if x[0] == "5001"], (r["strict"], r["lenient_after_refusal"]))
check("S3: entered - row quality_hospital with both charges; ONE hospital try, row 'waiting'; census end 'refused'", len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True and crow(r)[0].get("quality_charge") and crow(r)[0].get("mvp_charge")
      and frow(r) == [] and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1} and [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["waiting"] and (r["census"] or {}).get("gv_refused") == 1, (crow(r), frow(r), r["hospital_gate"], r["census"]))
for k in ("S4a", "S4b"):
    r = R[k]
    check("%s: NO second send of any kind - one charge request for the hospital visit" % k, len(hcalls(r)) == 1 and mods(hcalls(r)[0]) == HG + PAIR, [mods(c) for c in hcalls(r)])
    check("%s: a failed row (quality_hospital, 'stored' = what the census found), no created row; no lenient read after the refusal" % k, crow(r) == [] and len(frow(r)) == 1 and frow(r)[0]["quality_hospital"] is True and frow(r)[0]["stored"]
          and not [x for x in r["lenient_after_refusal"] if x[0] == "5001"], (crow(r), frow(r), r["lenient_after_refusal"]))
    check("%s: hospital_row 'not known', one try; the fault item carries hospital=True (hospital_fault_mark)" % k, [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["not known"] and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1}
          and any(s.get("hospital") is True and s.get("chart") == "pat5001" for s in r["q_stuck"]), (r["hospital_gate"], r["q_stuck"]))
    check("%s: the census line says NOT ENTERED (and not that nothing is held); counts gv_unsettled 1" % k, "NOT ENTERED" in (r["census_lines"] or [""])[0] and "nothing is held" not in (r["census_lines"] or [""])[0] and (r["census"] or {}).get("gv_unsettled") == 1, (r["census_lines"], r["census"]))
for k in ("S5a", "S5b"):
    r = R[k]
    check("%s: no 1123F-only form at the hospital POS: requests = GV+pair, pair without GV, plain (no line, no GV)" % k, [mods(c) for c in hcalls(r)] == [HG + PAIR, H + PAIR, H], [(mods(c), c["answer"]) for c in hcalls(r)])
r = R["S5a"]
check("S5a: entered plain - row quality_hospital + hospital_refused, no 1123F/M0004 charge; one try, row 'refused'", len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True and crow(r)[0].get("hospital_refused") and not crow(r)[0].get("quality_charge")
      and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1} and [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["refused"], (crow(r), r["hospital_gate"]))
r = R["S5b"]
check("S5b: not entered - a failed row (quality_hospital), one try, row 'not entered'", crow(r) == [] and len(frow(r)) == 1 and frow(r)[0]["quality_hospital"] is True and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1}
      and [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["not entered"], (crow(r), frow(r), r["hospital_gate"]))
for k in ("S6a", "S6b", "S6c"):
    r = R[k]
    check("%s: plain census behaviour - ONE request, GV on the visit line, no reporting line; row quality_skipped 'hospital'" % k, [mods(c) for c in hcalls(r)] == [HG] and len(crow(r)) == 1 and not crow(r)[0].get("quality_hospital") and crow(r)[0].get("quality_skipped") == "hospital", ([mods(c) for c in hcalls(r)], crow(r)))
r = R["S9"]
check("S9: GV stopped by the nursing visit first (refused with GV, entered without); the hospital visit then ONE request, the pair, no GV anywhere; row quality_hospital with both charges; one try 'waiting'",
      [mods(c) for c in hcalls(r, "pat5002")] == [[("99309", GV)], [("99309", "")]] and [mods(c) for c in hcalls(r)] == [H + PAIR] and len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True
      and crow(r)[0].get("quality_charge") and crow(r)[0].get("mvp_charge") and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1} and [x["outcome"] for x in (r["hospital_gate"] or {}).get("rows", [])] == ["waiting"]
      and (r["census"] or {}).get("gv_refused") == 1 and (r["census_state"] or {}).get("n", {}).get("without") == {"stop": 1}, ([(mods(c), c["answer"]) for c in r["calls"]], crow(r), r["hospital_gate"], r["census"], r["census_state"]))
r = R["S10"]
check("S10: the census off (it cannot be read): ONE request for the hospital visit, the pair, no GV anywhere; the nursing visit without GV; row quality_hospital; one try 'waiting'",
      [mods(c) for c in hcalls(r)] == [H + PAIR] and [mods(c) for c in hcalls(r, "pat5002")] == [[("99309", "")]] and len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True
      and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1} and (r["census_lines"] or [""])[0].startswith("CENSUS: not read"), ([(mods(c), c["answer"]) for c in r["calls"]], crow(r), r["hospital_gate"], r["census_state"], r["census_lines"]))
r = R["S11"]
check("S11: GV PROVEN in this run by the nursing visit read back first; the hospital visit then GV on its VISIT line only + the pair, ONE request; one try 'waiting'",
      [mods(c) for c in hcalls(r, "pat5002")] == [[("99309", GV)]] and [mods(c) for c in hcalls(r)] == [HG + PAIR] and len(crow(r)) == 1 and crow(r)[0].get("quality_hospital") is True
      and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1} and (r["census"] or {}).get("gv_shown") == 1, ([(mods(c), c["answer"]) for c in r["calls"]], crow(r), r["hospital_gate"], r["census"], r["census_lines"]))
r = R["S12"]
check("S12: GV+pair refused, chart free, pair without GV refused and part of it kept: NO third send (no plain form over the kept line); a failed row (quality_hospital), no created row; one try",
      [mods(c) for c in hcalls(r)] == [HG + PAIR, H + PAIR] and crow(r) == [] and len(frow(r)) == 1 and frow(r)[0]["quality_hospital"] is True and (r["hospital_gate"] or {}).get("tries") == {"prof13 2026": 1}
      and r["double"] == [], ([(mods(c), c["answer"]) for c in hcalls(r)], crow(r), frow(r), r["hospital_gate"], r["census"], r["census_lines"]))
r = R["S13"]
check("S13: the pair cleared after the 1123F line was built (build()'s own M0004 answer no), GV NOT proven: ONE request, GV on the VISIT line, no reporting line - the reporting-line rule runs after the clearing, so GV stays; row quality_skipped 'hospital', no hospital try",
      [mods(c) for c in hcalls(r)] == [HG] and len(crow(r)) == 1 and not crow(r)[0].get("quality_hospital") and crow(r)[0].get("quality_skipped") == "hospital"
      and not (r["hospital_gate"] or {}).get("tries") and "report" not in ((r["census_state"] or {}).get("n", {}).get("without") or {}) and not (r["census"] or {}).get("gv_without"),
      ([(mods(c), c["answer"]) for c in r["calls"]], crow(r), r["hospital_gate"], r["census"], r["census_state"], r["census_lines"]))
FIRST_OUT = {"S3": "waiting", "S4a": "held", "S5a": "refused", "S5b": "not entered"}      # S4a: 'not known' in its own run; the next run's 1123F ledger lists the fault visit of the pair as stuck, so 'held' (pull request 51: "a fault visit of the pair counts too")
for k, r in N.items():
    hg = r["hospital_gate"] or {}; rows = hg.get("rows") or []; first = [x for x in rows if x.get("register") == "feed_import_%s.json" % STAMP]
    # the next batch may make the clinician's SECOND try (max 2) when the first one did not keep the M0004 (S5a, S5b): only the first batch's rows are checked
    check("%s next night: the ledger reads the first batch's hospital try ONCE (outcome %r), and counts every row once" % (k, FIRST_OUT[k]), [x["outcome"] for x in first] == [FIRST_OUT[k]]
          and hg.get("tries") == {"prof13 2026": len(rows)} and len(rows) <= hg.get("max", 2), hg)
GATE = types.ModuleType("phi_gate_under_test"); GATE.__file__ = os.path.join(ROOT, "tools", "mirror", "phi_gate.py")
exec(compile(open(GATE.__file__).read(), GATE.__file__, "exec"), GATE.__dict__)      # the gate's text transform only: pure, no file, no network
_ME = open(os.path.abspath(__file__)).read()
check("the privacy gate leaves this file exactly as it is (nothing in it reads as a patient's name, date or number)", GATE.redact(_ME, {}, code=True) == _ME,
      [(a, b) for a, b in zip(_ME.splitlines(), GATE.redact(_ME, {}, code=True).splitlines()) if a != b][:2])
_AFTER = _files()
check("nothing was written in the checkout the helpers were loaded from: every file has the size and the time of writing it had before the first run",
      _AFTER == BEFORE, sorted(set(_AFTER.items()) ^ set(BEFORE.items()))[:6])
print("test_census_hospital: %d checks, %d failed%s" % (N_CHECKS[0], len(FAILS), (" - " + "; ".join(FAILS))[:600] if FAILS else ""))
sys.exit(1 if FAILS else 0)
