# PLAIN ENGLISH (a patient balance that belongs to insurance goes back to insurance - no claim is sent)
# What it fixes: AdvancedMD moves a charge's remaining Medicare cost-share to the PATIENT balance when an insurance write-off is posted
#   through manual_post.post on a charge whose detail carries a patient portion (AMD reads the echoed patportion). Seen 12/5/2026: the
#   excl_rules.py step-0 contractual write-off (WOINS) left the cost-share on the patient on 7 visits (6 Florida Blue crossover visits of one
#   chart, 1 dual-eligible visit). William 10/5/2026: a dual's patient balance is always moved back to insurance; a supplement crossover's
#   cost-share belongs to the supplement that holds the claim (9/20/2026), and statements must not go to patients for it.
# Decides: for each listed visit - when it has a patient balance AND its visit order names a plan after the first one (someone else owes
#   the cost-share) -> move_to_ins.move(first live charge) with NO sequence = the whole visit's patient balance back to insurance, no
#   re-send (William 10/6/2026: one re-send per visit, and a crossover is never sent again); read back.
# Never touches: payments, write-offs, plans, the visit order; sends no claim.
#   python3 patbal_back.py 21577:19389101 17475222:19455295 ...      # dry: prints what would move
#   python3 patbal_back.py --live 21577:19389101 17475222:19455295 ...
# Writes: registers/patbal_back_<stamp>[_dry].json and patbal_back.log (ids and dollars only).
import amd, txh, payreasons, resave, move_to_ins, json, re, sys, os, time, datetime
import xml.etree.ElementTree as ET

LIVE = "--live" in sys.argv
PAIRS = [a.split(":") for a in sys.argv[1:] if re.fullmatch(r"\d+:\d+", a)]
WS = os.path.dirname(os.path.abspath(__file__))
amd.login_cached()
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
REG = {"run": stamp, "live": LIVE, "visits": []}


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    open(os.path.join(WS, "patbal_back.log"), "a").write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + line + "\n")


log("== patbal_back %s live=%s : %d visit(s)" % (stamp, LIVE, len(PAIRS)))
for pid, vid in PAIRS:
    rec = {"pid": pid, "vid": vid}
    REG["visits"].append(rec)
    try:
        st = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
        pat = round(sum(c["patbalance"] for c in st), 2); ins = round(sum(c["insbalance"] for c in st), 2)
        rec.update({"ins_before": ins, "pat_before": pat})
        if not st or pat <= 0.005:
            rec["outcome"] = "nothing to move"
        else:
            vis = ET.fromstring(resave.detail(st[0]["cid"])).find(".//visit")
            order = [s for s in (vis.get("insorder", "") if vis is not None else "").replace(" ", "").split(",") if s]
            rec["visit_order"] = ",".join(order)
            if len(order) < 2:
                rec["outcome"] = "left"; rec["why"] = "the visit order names no plan after the first - the cost-share has no insurance owner"
            elif not LIVE:
                rec["outcome"] = "dry"; rec["plan"] = "move $%.2f back to insurance (no re-send)" % pat
            else:
                out = move_to_ins.move(st[0]["cid"])
                rec["move"] = re.sub(r"\d{9,}", "#", out)[:160]
                time.sleep(0.8)
                st2 = payreasons.visit_state(pid, vid, txh.fetch_visit(pid, vid))
                rec["ins_after"] = round(sum(c["insbalance"] for c in st2), 2); rec["pat_after"] = round(sum(c["patbalance"] for c in st2), 2)
                rec["outcome"] = "moved" if rec["pat_after"] <= 0.005 else "check"
    except Exception as e:
        rec["outcome"] = "error"; rec["why"] = str(e)[:160]
    log("  %s chart %s visit %s | ins %s pat %s -> %s%s" % (rec["outcome"].upper(), pid, vid, rec.get("ins_before"), rec.get("pat_before"),
        ("ins %s pat %s" % (rec.get("ins_after"), rec.get("pat_after"))) if "ins_after" in rec else rec.get("plan", ""), (" | " + rec["why"]) if rec.get("why") else ""))
    time.sleep(0.3)
fn = os.path.join(WS, "registers", "patbal_back_%s%s.json" % (stamp, "" if LIVE else "_dry"))
json.dump(REG, open(fn, "w"), indent=1)
log("RESULT patbal_back: visits %d, moved %d, dry %d, left %d, live=%s -> %s" % (len(REG["visits"]), sum(1 for v in REG["visits"] if v["outcome"] == "moved"),
    sum(1 for v in REG["visits"] if v["outcome"] == "dry"), sum(1 for v in REG["visits"] if v["outcome"] in ("left", "error", "check")), LIVE, os.path.basename(fn)))
