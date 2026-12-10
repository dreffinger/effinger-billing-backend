# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, the press brief of 07:46Z - chart 48449, card rowley-corinne-48449, William's 11/2 answer
# 'Florida Blue first; Medicare is Part A only' and his 12/9 rule 'care management that a plan answers PR204 is written off without a card'):
# every open line on the chart is CARE MANAGEMENT (99487/99489). Medicare answers PR27 (Part A only, no Part B); Florida Blue has answered
# PR204 'not covered' on this chart's care management (3 visits written off WONCS on 12/10 00:49Z, and the denials list carries PR204 on
# v19452567, v19458947 and v19448810 too). So: (1) v19452567 ($206) and v19458947 ($315), on the PATIENT side after Florida Blue's $0 -
# moved back to the insurance side (nothing stays on the patient) and written off WONCS under BCBS; (2) v19448810 ($315, the Unbilled MSP row)
# written off WONCS under BCBS and released from Unbilled; (3) v19462421 (11/24/2026, $206; Florida Blue PREF0283 at the clearinghouse, never
# adjudicated by Florida Blue) re-sent ONCE to Florida Blue as an original claim (plan sequence 2) - its PR204 then follows the rule - and the
# exclusion row completed by excl_complete.py. Register registers/rowley_2026-12-10T0745Z[_dry].json. --dry first, then --live.
import sys, json, re
import resave, move_to_ins, manual_post, freq1_visit, deceased_guard, txh
LIVE = "--live" in sys.argv; REF = "BOARD1210"; PID = "48449"
NOTE = "care management: Florida Blue answered PR204 not covered (William 12/9/2026 rule); Medicare Part A only (PR27) - WONCS"
WO = {"19452567": ["23362875"], "19458947": ["23371223", "23371224"], "19448810": ["23358225", "23358226"]}
reg = {"stamp": "2026-12-10T0745Z", "live": LIVE, "rows": []}
def att(cid):
    x = resave.detail(cid); return dict(re.findall(r'(\w+)="([^"]*)"', re.search(r'<charge [^>]*>', x).group(0)))
dead = deceased_guard.release_hold(PID, "19462421", txh.fetch)
if dead: print("DECEASED GUARD:", dead); reg["deceased"] = dead
for vid, cids in WO.items():
    for cid in cids:
        a = att(cid); ins = float(a.get("insbalance") or 0); pat = float(a.get("patbalance") or 0)
        line = {"visit": vid, "cid": cid, "cpt": a.get("proccode"), "ins": ins, "pat": pat}
        if ins <= 0 and pat <= 0: line["result"] = "already $0"; reg["rows"].append(line); print(line); continue
        if pat > 0:
            r = move_to_ins.move(cid, dry=not LIVE, rebill=False); line["moved"] = str(r)[:120]
            ins = float(att(cid).get("insbalance") or 0) if LIVE else ins + pat
        ok, msg = manual_post.post(cid, "BCBS", 0.0, ins, "WONCS", REF, None, NOTE, dry=not LIVE)
        line["wonc"] = ins; line["ok"] = ok; line["result"] = ("LIVE " if LIVE else "DRY ") + str(msg)[:140]
        reg["rows"].append(line); print(line)
if not dead:
    if LIVE: r = freq1_visit.run("19462421", "23375541", 2)
    else: r = "DRY freq1 + rebill seq 2 (Florida Blue)"
    reg["rows"].append({"visit": "19462421", "cid": "23375541", "resend": str(r)[:160]}); print(reg["rows"][-1])
json.dump(reg, open("registers/rowley_2026-12-10T0745Z%s.json" % ("" if LIVE else "_dry"), "w"), indent=1)
