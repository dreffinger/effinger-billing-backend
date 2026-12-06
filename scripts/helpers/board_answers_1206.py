# PLAIN ENGLISH (William's board answers of 12/6/2026 00:15-00:21 UTC, worked by the 7:39 PM ET 12/5 run 2026-12-06T0039Z)
# Decides: nothing - William wrote 'write off' (or 'write off with the code') on 20 cards and 'correct and send' on 3.
# Does: per visit reads every live charge (txh.fetch_visit), and for a write-off card posts the open INSURANCE balance of each charge
#   as a bare write-off WONCS (manual_post.post pay 0, check BOARD1206), refusing a charge already written off with BOARD1206 or at $0,
#   never on a FLO99 balance. For 'correct and send' it only READS (reported) - the resend is a separate step.
# Usage: python3 board_answers_1206.py [--live]   Register registers/board_answers_2026-12-06T0039Z[_dry].json
import amd, resave, manual_post, re, json, sys, txh
LIVE = "--live" in sys.argv; S = "2026-12-06T0039Z"
WO = [("carrier-care-improvement-plus-1205","17475837","19462494"),("carrier-care-improvement-plus-1205","25558","19462580"),
 ("denial-12232512-19454224","12232512","19454224"),("denial-17471131-19430546","17471131","19430546"),("denial-17471131-19430589","17471131","19430589"),
 ("denial-17472061-19388766","17472061","19388766"),("denial-17473799-19448476","17473799","19448476"),
 ("denial-17475970-19451315","17475970","19451315"),("denial-17475970-19454282","17475970","19454282"),("denial-17475970-19454312","17475970","19454312"),("denial-17475970-19454893","17475970","19454893"),
 ("denial-17476021-19447680","17476021","19447680"),("denial-17476021-19448975","17476021","19448975"),("denial-17476021-19449475","17476021","19449475"),
 ("denial-17477183-19462087","17477183","19462087"),("denial-17477183-19462599","17477183","19462599"),("denial-17477533-19452862","17477533","19452862"),
 ("denial-23617-19451351","23617","19451351"),("denial-46048-19455807","46048","19455807"),("denial-46678-19455611","46678","19455611"),("denial-46679-19389677","46679","19389677")]
CS = [("denial-17473199-19455653","17473199","19455653"),("denial-17473236-19457100","17473236","19457100"),("denial-17476912-19445941","17476912","19445941")]
amd.login_cached()
reg = []
def charges(pid, vid):
    out = []
    root = txh.fetch_visit(pid, vid)
    for c in root.iter("charge"):
        a = c.attrib
        if a.get("void") == "1": continue
        out.append((re.sub(r"\D", "", a.get("id", "")), a.get("carrier", "")))
    return out
for kind, items in (("WO", WO), ("CS", CS)):
    for card, pid, vid in items:
        for cid, tcar in charges(pid, vid):
            x = resave.detail(cid)
            ch = dict(re.findall(r'(\w+)="([^"]*)"', re.search(r'<charge [^>]*>', x).group(0)))
            bal = float(ch.get("insbalance") or 0); pat = float(ch.get("patbalance") or 0)
            car = {"19388766": "BCBS", "19389677": "BCBS"}.get(vid, tcar)
            pays = len([p for p in re.findall(r'<payment [^>]*>', x) if 'void="1"' not in p])
            wos = [w for w in re.findall(r'<writeoff [^>]*>', x) if 'void="1"' not in w]
            line = {"kind": kind, "card": card, "pid": pid, "visit": vid, "charge": cid, "cpt": ch.get("proccode"), "dos": ch.get("begindate"),
                    "insbalance": bal, "patbalance": pat, "carrier": car, "payments": pays, "writeoffs": len(wos)}
            if kind == "CS": line["result"] = "read only"
            elif any("BOARD1206" in w for w in wos): line["result"] = "already written off this run"
            elif bal <= 0: line["result"] = "no open insurance balance - nothing to write off"
            elif "FLO99" in car: line["result"] = "FLO99 balance - never written off by a run"
            else:
                ok, msg = manual_post.post(cid, car, 0.0, bal, "WONCS", "BOARD1206", None, "William 12/6/2026 board '%s' - write off" % card, dry=not LIVE)
                line["ok"] = ok; line["result"] = ("LIVE " if LIVE else "DRY ") + str(msg)[:140]
            print(json.dumps(line)); reg.append(line)
json.dump(reg, open("registers/board_answers_%s%s.json" % (S, "" if LIVE else "_dry"), "w"), indent=1)
print("total WO", round(sum(l["insbalance"] for l in reg if l["kind"]=="WO" and str(l.get("result","")).startswith(("LIVE","DRY"))),2))
