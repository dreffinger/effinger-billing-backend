# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, board card [name]-17478572, step 3 of its TO DO): the two never-billed hospital
# visits of chart 17478572 - v19463184 11/30/2026 (99223) and v19463347 12/01/2026 (99233), $470 - go to Humana Medicare Advantage (HUM01,
# ins9521547, plan sequence 1, added this run; AdvancedMD's 271 ACTIVE) as ORIGINAL claims: visit insurance order "1" (Medicare sits behind
# it for the record only - the card: it is not billed), one frequency-1 send each (freq1_visit.reroute = order + ONE rebill). The feed order
# sweep would not save these two by itself (its standing-word guard wants exactly one open plan on the chart). Deceased guard inside amd.rebill_charge.
import sys, json, re
import txh, freq1_visit
LIVE = "--live" in sys.argv
PID = 17478572; VISITS = ("19463184", "19463347")
out = {"stamp": "2026-12-10T0745Z", "live": LIVE, "pid": PID, "sent": []}
seen = set()
for c in txh.fetch(PID).iter("charge"):
    a = c.attrib; vid = re.sub(r"\D", "", a.get("visit") or "")
    if vid not in VISITS or a.get("void") == "1" or vid in seen: continue
    seen.add(vid); cid = re.sub(r"\D", "", a.get("id") or "")
    print("visit", vid, "charge", cid, a.get("proccode"), a.get("dos"), "ins", a.get("insbal"), "billed", a.get("billdate") or "-")
    if a.get("billdate"):
        out["sent"].append({"visit": vid, "cid": cid, "result": "SKIPPED - already billed %s" % a.get("billdate")}); continue
    r = freq1_visit.reroute(vid, cid, "1", 1, dry=not LIVE)
    print("  ->", r); out["sent"].append({"visit": vid, "cid": cid, "result": str(r)[:300]})
json.dump(out, open("registers/lane_1210_%s.json" % ("live" if LIVE else "dry"), "w"), indent=1)
