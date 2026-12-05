#!/usr/bin/env python3
# PLAIN ENGLISH (self-test - the date-of-death guard on the claim RELEASE paths, 12/5/2026).
# A release from Unbilled (hideunbillablevisits), a Claim Inspector bypass and a charge approval put the claim on AdvancedMD's next claim
#   run with no rebill call, so the guard inside amd.rebill_charge never sees them. deceased_guard.visit_hold / release_hold is that guard
#   for them; payreasons.release_visit(vid, pid) and the three Inspector bypass helpers call it. Hermetic: stand-in amd / txh, a temporary
#   death cache, no network, no look-ups.
import os, sys, re, types, tempfile, datetime, shutil, atexit
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix="release_guard_"); atexit.register(shutil.rmtree, TMP, True)
os.environ["DECEASED_CACHE"] = os.path.join(TMP, "deceased_cache.json")
TODAY = datetime.date.today().isoformat()
open(os.environ["DECEASED_CACHE"], "w").write(
    '{"99000001": {"dod": "2026-11-01", "checked": "2026-11-20", "src": "stedi-medicare-271"},'
    ' "99000002": {"dod": null, "checked": "%s", "src": "stedi: no death on record"}}' % TODAY)

POSTS = []
amd = types.ModuleType("amd")
amd.msg = lambda action, cls, attrs=None, inner="": "%s|%s" % (action, inner)
amd.post = lambda body, timeout=None: POSTS.append(body) or '<PPMDResults success="1"/>'
HIST = {}
def _fetch(pid):
    if pid not in HIST: raise RuntimeError("gettxhistory failed for pat%s" % pid)
    return ET.fromstring(HIST[pid])
txh = types.ModuleType("txh"); txh.fetch = _fetch
sys.modules.update({"amd": amd, "txh": txh})
for name in ("era_post", "void_tx", "resave"): sys.modules[name] = types.ModuleType(name)
sys.path.insert(0, os.path.join(ROOT, "core"))
import deceased_guard, payreasons
deceased_guard._carry = lambda: None                      # no other cache file is carried in (hermetic)
def _no_lookup(*a, **k): raise AssertionError("a look-up was asked for - the test caches are fresh")
deceased_guard.stedi_lookup = _no_lookup

def chg(vid, dos, carrier="FLO02", cpt="99309", void="0", fee="100.00"):
    return '<charge visit="%s" dos="%s" carrier="%s" proccode="%s" void="%s" fee="%s"/>' % (vid, dos, carrier, cpt, void, fee)
HIST["99000001"] = "<r>%s</r>" % "".join([
    chg("501", "10/20/2026"), chg("501", "10/31/2026", cpt="99487"),                 # visit 501: both before the death (11/1)
    chg("502", "11/15/2026"),                                                         # visit 502: after the death, straight Medicare
    chg("503", "11/20/2026", void="1"), chg("503", "10/25/2026"),                    # visit 503: the late line is void
    chg("504", "11/10/2026", fee="-100.00"), chg("504", "10/28/2026")])              # visit 504: the late line is a reversal
HIST["99000002"] = "<r>%s</r>" % chg("601", "11/15/2026")

FAILS = []
def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  -> %r" % (detail,))); ok or FAILS.append(name)

check("R1 a visit with a straight-Medicare charge after the date of death is held", "after date of death 2026-11-01" in deceased_guard.visit_hold("99000001", "502", _fetch("99000001")),
      deceased_guard.visit_hold("99000001", "502", _fetch("99000001")))
check("R2 visits whose live charges are all on or before the death pass; a void line and a reversal line do not count",
      [deceased_guard.visit_hold("99000001", v, _fetch("99000001")) for v in ("501", "vst503", "504")] == ["", "", ""],
      [deceased_guard.visit_hold("99000001", v, _fetch("99000001")) for v in ("501", "503", "504")])
POSTS.clear(); r = payreasons.release_visit("502", "pat99000001")
check("R3 release_visit with the chart id holds that visit - nothing is released", r[0] is False and r[1].startswith("held (deceased guard)") and not POSTS, (r, POSTS))
POSTS.clear(); r = payreasons.release_visit("601", "99000002")
check("R4 a living chart's visit is released (one hideunbillablevisits)", r[0] is True and len(POSTS) == 1 and POSTS[0].startswith("hideunbillablevisits|")
      and 'visit id="601"' in POSTS[0], (r, POSTS))
POSTS.clear(); r = payreasons.release_visit("701", "99000003")
check("R5 the guard fails closed: a history that cannot be read holds the visit ('could not verify'), nothing released",
      r[0] is False and "could not verify" in r[1] and not POSTS, (r, POSTS))
check("R6 release_hold answers '' for a clean visit and the reason for a held one",
      deceased_guard.release_hold("99000001", "501", _fetch) == "" and "after date of death" in deceased_guard.release_hold("99000001", "502", _fetch))
src = {f: open(os.path.join(ROOT, "scripts", "helpers", f)).read() for f in ("insp_bypass_ids.py", "insp_bypass_advisories.py", "claimocity_inspector.py", "unbilled_repair.py", "visit_order_release.py")}
check("R7 every Inspector bypass helper runs release_hold before bypassclaimedits; the Unbilled helpers pass the chart id to release_visit",
      all("release_hold(" in src[f] and "txh.fetch)" in src[f] for f in ("insp_bypass_ids.py", "insp_bypass_advisories.py", "claimocity_inspector.py"))
      and all("release_visit(vid, pid)" in src[f] for f in ("unbilled_repair.py", "visit_order_release.py")),
      {f: ("release_hold(" in s, "release_visit(vid, pid)" in s) for f, s in src.items()})
same = all(open(os.path.join(ROOT, "core", f)).read() == open(os.path.join(ROOT, "scripts", "helpers", f)).read() for f in ("deceased_guard.py", "payreasons.py"))
check("R8 the core/ and scripts/helpers/ copies of deceased_guard.py and payreasons.py are the same file", same)

print("\n%d check(s) failed" % len(FAILS) if FAILS else "\nall checks passed")
sys.exit(1 if FAILS else 0)
