# PLAIN ENGLISH (insurance plans William's face-sheet pastes and look-up answers of 12/9-12/10/2026 put on charts, and the claims
#   that follow - the Insurance Refresh Board cards [name]-17478598, [name]-17478600, [name]-17478571,
#   [name]-17478628, [name]-17478572, [name]-17471619, [name]-17478516, denial-17478331-19460349 (Gandy),
#   [name]-17475222-medicaid-id-1127, group-17472397-humana-records-1210 (Curles))
# Decides: nothing. Each JOB is one card's instruction as the card states it. Per job, in order: add the plan(s) (add_ins.add - no group
#   number, ever), or change the member number / dates on an existing plan (ins_update.update), check the plan with AdvancedMD's free 271
#   (elig_amd.run_plan - the card says it must answer ACTIVE before anything is sent; it does not: the job stops there and says so),
#   set the chart's default order (ins_update sequence=), and for the visits the card names: a never-billed feed visit is left for the
#   feed order sweep (the owner's standing word Q5 of feed_order_approved.json saves it after its read-backs); an already-billed visit is
#   re-routed ONCE with freq1_visit.reroute (the visit order by a no-rebill echo + ONE frequency-1 rebill; the deceased guard inside
#   amd.rebill_charge); a visit whose balance sits on the patient side goes back to insurance first (move_to_ins.move --no-rebill) and
#   then ONE freq1_visit.run.
# --dry (default) reads and prints every step without sending; --live sends. --only <card> runs one job. Register
#   registers/board_plans_2026-12-10T0745Z[_dry].json (ids and amounts only).
# Never touches: payments, write-offs, other plans than the ones named, visits the card does not name.
# Usage: cd /home/claude/unbilled && python3 board_plans_1210.py [--live] [--only <card id>]
import json as _j; IDS = _j.load(open("/home/claude/unbilled/patient_db/run_ids_1210.json"))  # member numbers live in the workspace (PHI), never in git

import amd, add_ins, ins_update, elig_amd, freq1_visit, move_to_ins, txh, resave, re, json, sys, time
LIVE = "--live" in sys.argv; S = "2026-12-10T0745Z"
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
amd.login_cached()
reg = []
def log(card, **kw):
    kw["card"] = card; print(json.dumps(kw)[:400]); reg.append(kw)

def plans(pid):
    a, pl = elig_amd.plans(pid); return a, pl

def elig(pid, insid):
    try:
        s = elig_amd.run_plan(pid, insid, force=True)
        return elig_amd.one_line(s) if isinstance(s, dict) else str(s)
    except Exception as e:
        return "ELIG ERROR %s" % e

def add(card, pid, car, num, begin, finclass="CC"):
    if not LIVE:
        log(card, step="add plan", pid=pid, carrier=car, begin=begin, dry=True); return None, None
    insid, seq = add_ins.add(pid, car, num, begin, "1", finclass)
    log(card, step="add plan", pid=pid, carrier=car, begin=begin, insid=insid, seq=seq)
    if not insid: return None, None
    time.sleep(0.5)
    e = elig(pid, re.sub(r"\D", "", insid))
    log(card, step="AMD 271", pid=pid, insid=insid, answer=e[:200])
    return insid, seq

def set_order(card, pid, insid, order):
    if not LIVE: log(card, step="patient order", pid=pid, order=order, dry=True); return
    r = ins_update.update(pid, re.sub(r"\D", "", insid), sequence=order)
    log(card, step="patient order", pid=pid, order=order, result=str(r)[:200])

def charges(pid, vids=None, dos_from=None, carrier=None):
    out = []
    for c in txh.fetch(pid).iter("charge"):
        a = c.attrib
        if a.get("void") == "1": continue
        vid = re.sub(r"\D", "", a.get("visit") or "")
        if vids and vid not in vids: continue
        if dos_from and (a.get("dos", "")[-4:] + a.get("dos", "")[:5]) < (dos_from[-4:] + dos_from[:5]): continue
        if carrier and a.get("carrier") != carrier: continue
        out.append(a)
    return out

def reroute(card, pid, vid, cid, order):
    r = freq1_visit.reroute(vid, cid, order, dry=not LIVE)
    log(card, step="reroute", pid=pid, visit=vid, charge=cid, order=order, result=str(r)[:220])

def move_then_send(card, pid, vid, cid, order, seq):
    r = move_to_ins.move(cid, seq=order, dry=not LIVE, rebill=False)
    log(card, step="move to insurance + order", pid=pid, visit=vid, charge=cid, order=order, result=str(r)[:200])
    if LIVE and not str(r).startswith("FAULT"):
        r2 = freq1_visit.run(vid, cid, seq)
        log(card, step="freq1 send", pid=pid, visit=vid, charge=cid, seq=seq, result=str(r2)[:200])

def job(card):
    return ONLY is None or ONLY == card

# ---- CHP commercial / Medicare HMO from the hospital face sheets (never-billed feed visits: the feed order sweep saves them) ----
if job("[name]-17478598"): add("[name]-17478598", "17478598", "car41826", IDS["CHP_FORD"], "08/01/2026")
if job("[name]-17478600"): add("[name]-17478600", "17478600", "car41826", IDS["CHP_8525"], "01/01/2021")
if job("[name]-17478571"): add("[name]-17478571", "17478571", "car41826", IDS["CHP_PARISH"], "12/01/2022")
# ---- Thigpen: Medicare first (Part B from 10/01/2026); Bankers Fidelity supplement has no carrier record - said on the card ----
if job("[name]-17478628"): add("[name]-17478628", "17478628", "car6085", IDS["MBI_THIGPEN"], "10/01/2026", "MC")
# ---- Lane: Humana Medicare Advantage first (billed), Medicare behind for the record only ----
if job("[name]-17478572"):
    h, hs = add("[name]-17478572", "17478572", "car6285", IDS["HUM_LANE"], "01/01/2026")
    m, ms = add("[name]-17478572", "17478572", "car6085", IDS["MBI_LANE"], "01/01/2026", "MC")
    if h and m: set_order("[name]-17478572", "17478572", h, "%s,%s" % (hs, ms))
# ---- Lauder / Smythe: Anthem Medicare Advantage (Georgia SHBP) first, Medicare second; the billed hospital visits re-routed once ----
for card, pid, num, vids in (("[name]-17471619", "17471619", "VGD207W22052", ["19463497", "19463518", "19463600"]),
                             ("[name]-17478516", "17478516", "VGD176W22055", ["19462690", "19462733"])):
    if not job(card): continue
    a, pl = plans(pid)
    med = [p for p in pl if p.get("carrier") == "car6085" and not p.get("enddate")]
    insid, seq = add(card, pid, "car6515", num, "01/01/2025")
    if LIVE and insid:
        last = [l for l in reg if l.get("card") == card and l.get("step") == "AMD 271"][-1]["answer"]
        if not last.startswith("ACTIVE"):
            r = ins_update.update(pid, re.sub(r"\D", "", insid), carrier="car6055")
            log(card, step="carrier -> GEO03 (ANT05 did not answer ACTIVE)", result=str(r)[:200])
            e = elig(pid, re.sub(r"\D", "", insid)); log(card, step="AMD 271 (GEO03)", answer=e[:200]); last = e
        if not last.startswith("ACTIVE"):
            log(card, step="STOP", why="neither Anthem carrier record answers ACTIVE - card back to William as ONE 'carrier needed' question"); continue
        order = "%s,%s" % (seq, med[0].get("sequence")) if med else seq
        set_order(card, pid, insid, order)
        for ch in charges(pid, vids):
            reroute(card, pid, re.sub(r"\D", "", ch["visit"]), re.sub(r"\D", "", ch["id"]), order)
    elif not LIVE:
        order = "<anthem>,%s" % (med[0].get("sequence") if med else "?")
        for ch in charges(pid, vids): log(card, step="reroute", visit=ch["visit"], charge=ch["id"], order=order, dry=True)
# ---- Gandy: new Medicare number on the end-dated FLO02 plan, suffix JR, Medicare first / Florida Blue second, 4 visits back from the patient side ----
if job("denial-17478331-19460349"):
    card, pid = "denial-17478331-19460349", "17478331"
    a, pl = plans(pid)
    fl = [p for p in pl if p.get("carrier") == "car6085"][0]; bc = [p for p in pl if p.get("carrier") == "car6062"][0]
    if LIVE:
        r = ins_update.update(pid, re.sub(r"\D", "", fl["id"]), subscribernum=IDS["MBI_GANDY"], enddate="", begindate="04/01/2017")
        log(card, step="Medicare plan: number " + IDS["MBI_GANDY"] + ", end date off, begin 04/01/2017", result=str(r)[:200])
        import patient_patch
        p = patient_patch.get(pid); names = p.get("names") or []
        for n in names:
            if (n.get("lastname") or "").upper() == "GANDY" and not (n.get("suffix") or ""):
                n["suffix"] = "JR"; n["prefixSuffix"] = {"prefix": n.get("prefix") or "", "suffix": "JR"}
        code, txt, before = patient_patch.patch(pid, {"names": names})
        log(card, step="suffix JR on the name (REST PATCH)", http=code, text=txt[:160])
        e = elig(pid, re.sub(r"\D", "", fl["id"])); log(card, step="AMD 271 Medicare", answer=e[:200])
        if not e.startswith("ACTIVE"):
            log(card, step="STOP", why="AdvancedMD's 271 does not answer ACTIVE on the Medicare plan - card back to William");
        else:
            order = "%s,%s" % (fl["sequence"], bc["sequence"])
            set_order(card, pid, fl["id"], order)
            for ch in charges(pid, ["19460349", "19460342", "19460404", "19460528"]):
                move_then_send(card, pid, re.sub(r"\D", "", ch["visit"]), re.sub(r"\D", "", ch["id"]), order, fl["sequence"])
    else:
        log(card, step="plan", fl=fl.get("id"), bc=bc.get("id"), order="%s,%s" % (fl["sequence"], bc["sequence"]), dry=True)
        for ch in charges(pid, ["19460349", "19460342", "19460404", "19460528"]): log(card, step="move+send", visit=ch["visit"], charge=ch["id"], patbal=ch.get("patbal"), dry=True)
# ---- Humphrey: the Medicaid number on the Sunshine plan, then the 2/27/2026 secondary claim once ----
if job("[name]-17475222-medicaid-id-1127"):
    card, pid = "[name]-17475222-medicaid-id-1127", "17475222"
    a, pl = plans(pid); sun = [p for p in pl if p.get("carrier") == "car6194"][0]
    if sun.get("subscribernum") == IDS["SUN_HUMPHREY"]:
        log(card, step="Sunshine plan already carries " + IDS["SUN_HUMPHREY"] + "")
    elif LIVE:
        r = ins_update.update(pid, re.sub(r"\D", "", sun["id"]), subscribernum=IDS["SUN_HUMPHREY"])
        log(card, step="Sunshine member number " + IDS["SUN_HUMPHREY_OLD"] + " -> " + IDS["SUN_HUMPHREY"] + "", result=str(r)[:200])
    e = elig(pid, re.sub(r"\D", "", sun["id"])) if LIVE else "dry"
    log(card, step="AMD 271 Sunshine", answer=e[:200])
    if LIVE and e.startswith("ACTIVE"):
        r2 = freq1_visit.run("19455295", "23366510", sun["sequence"])
        log(card, step="freq1 secondary claim to Sunshine", visit="19455295", seq=sun["sequence"], result=str(r2)[:200])
    elif LIVE:
        log(card, step="STOP", why="Sunshine 271 did not answer ACTIVE - nothing sent; said on the card")
# ---- Curles: Medicare A/B first (11/01/2026), Humana Medicaid second with the corrected member id, visits since 11/01 re-routed to Medicare ----
if job("group-17472397-humana-records-1210"):
    card, pid = "group-17472397-humana-records-1210", "17472397"
    a, pl = plans(pid); hum = [p for p in pl if p.get("carrier") == "car6285"][0]
    m, ms = add(card, pid, "car6085", IDS["MBI_CURLES"], "11/01/2026", "MC")
    if LIVE:
        r = ins_update.update(pid, re.sub(r"\D", "", hum["id"]), subscribernum=IDS["HUM_CURLES"])
        log(card, step="Humana member id " + IDS["HUM_CURLES_OLD"] + " -> " + IDS["HUM_CURLES"] + "", result=str(r)[:200])
        last = [l for l in reg if l.get("card") == card and l.get("step") == "AMD 271"][-1]["answer"]
        if m and last.startswith("ACTIVE"):
            order = "%s,%s" % (ms, hum["sequence"]); set_order(card, pid, m, order)
            seen = set()
            for ch in charges(pid, dos_from="11/01/2026", carrier="HUM01"):
                vid = re.sub(r"\D", "", ch["visit"])
                if vid in seen: continue
                seen.add(vid)
                if float(ch.get("paid") or 0) > 0: log(card, step="skip - paid", visit=ch["visit"]); continue
                reroute(card, pid, vid, re.sub(r"\D", "", ch["id"]), order)
        else:
            log(card, step="STOP", why="Medicare plan not added or 271 not ACTIVE - nothing re-routed")
    else:
        for ch in charges(pid, dos_from="11/01/2026", carrier="HUM01"): log(card, step="reroute", visit=ch["visit"], charge=ch["id"], dos=ch.get("dos"), order="<medicare>,%s" % hum["sequence"], dry=True)

# ---- Gandy step 2 (rules.md 10/4/2026): HETS matches the LAST NAME with its suffix - 'GANDY JR' in names[0].lastname, the separate suffix field alone did not satisfy it ----
if job("gandy-lastname"):
    card, pid = "denial-17478331-19460349", "17478331"
    a, pl = plans(pid)
    fl = [p for p in pl if p.get("carrier") == "car6085"][0]; bc = [p for p in pl if p.get("carrier") == "car6062"][0]
    if LIVE:
        import patient_patch
        p = patient_patch.get(pid); names = p.get("names") or []
        for n in names:
            if (n.get("lastname") or "").upper() == "GANDY":
                n["lastname"] = "GANDY JR"; n["suffix"] = ""; n["prefixSuffix"] = {"prefix": n.get("prefix") or "", "suffix": ""}
        code, txt, before = patient_patch.patch(pid, {"names": names})
        log(card, step="last name GANDY -> 'GANDY JR' (rules.md 10/4/2026), suffix field cleared", http=code, text=txt[:120])
        e = elig(pid, re.sub(r"\D", "", fl["id"])); log(card, step="AMD 271 Medicare", answer=e[:200])
        if not e.startswith("ACTIVE"):
            log(card, step="STOP", why="AdvancedMD's 271 still does not answer ACTIVE on the Medicare plan - card back to William")
        else:
            order = "%s,%s" % (fl["sequence"], bc["sequence"])
            set_order(card, pid, fl["id"], order)
            for ch in charges(pid, ["19460349", "19460342", "19460404", "19460528"]):
                move_then_send(card, pid, re.sub(r"\D", "", ch["visit"]), re.sub(r"\D", "", ch["id"]), order, fl["sequence"])

# ---- McNeely: 14 hospital visits BCBS answered PR204, balances on the patient side - back to insurance, ONE first claim each (William 12/10 'rebill these') ----
if job("mcneely-bcbs"):
    card, pid = "group-17478223-bcbs-pr204-1209", "17478223"
    vids = ["19459720", "19459890", "19459905", "19460161", "19460193", "19460225", "19460332", "19460394", "19460673", "19461028", "19461053", "19461073", "19461130", "19461264"]
    for ch in charges(pid, vids):
        if float(ch.get("paid") or 0) > 0: log(card, step="skip - paid", visit=ch["visit"]); continue
        if LIVE: move_then_send(card, pid, re.sub(r"\D", "", ch["visit"]), re.sub(r"\D", "", ch["id"]), "1", "1")
        else: log(card, step="move+send", visit=ch["visit"], charge=ch["id"], patbal=ch.get("patbal"), dry=True)

json.dump(reg, open("registers/board_plans_%s%s.json" % (S, "" if LIVE else "_dry"), "w"), indent=1)
print("RESULT board_plans_1210: %d steps %s" % (len(reg), "sent" if LIVE else "planned (dry)"))
