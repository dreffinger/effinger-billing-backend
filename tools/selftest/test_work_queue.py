#!/usr/bin/env python3
# PLAIN ENGLISH (self-test, 11/26/2026 - the work queue: William's answers "Yes, act" on denials and unpaid claims)
# Proves offline, on invented charts and the stand-in AdvancedMD these self-tests use (amd.post answered BY ACTION - gettxhistory,
#   getchargedetaildataicd10, getdemographic read invented rows, addpayments is recorded; the rebill helpers are recorders; no network):
#   T. ONE denial-code table (TABLE in working_denials.py): the board and the aging engine read it; 27/26/200/31/49 are wrong payer, CO-151 the re-date;
#      every code in the repository's denial data has a rule; every old board row kept its meaning.
#   P. the planner's rules, its holds and guards, and no name / birth date / chart number in work_queue.json.
#   A. the actor: dry by default, its skips (paid since the plan, the 30-day wait, watch / FLO99), ONE action per visit, the run cap,
#      the idempotent second start (its own register).
#   W. the write-off code guard and WOINSBANK's Treasury match.
#   R. the recovered block.   X. columns.txt agrees with billing_button.txt: no second rebill after dx_primary_fix.
#   F. the independent review of 11/26/2026 - ONE named check per finding (F1-F11): MATCHED-only Treasury rows, payments by posting date, the
#      crossover secondary, FLO99 on any line, the re-date's partial writes, overlapping runs, the payer's own claim number, step / code tied to
#      the rule, AdvancedMD's fault text kept out of the register, a dry start that buys nothing, the deceased guard before any edit.
# Run: python3 tools/selftest/test_work_queue.py    Never touches: AMD, Drive, the board. Writes only to a temp directory.
import datetime, glob, json, os, re, sys, tempfile, types
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("this self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix="selftest_wq_"); os.chdir(TMP); os.makedirs("registers"); os.makedirs("outbox")
os.environ["BILLING_WORKSPACE"] = TMP
os.environ["DECEASED_CACHE"] = os.path.join(TMP, "registers", "deceased_cache.json")      # the guard's cache in the temp directory, never the repository's
json.dump({"car1": ["FLO02", "Medicare"], "car2": ["BCBS", "Florida Blue"], "car3": ["FLO99", "FCC"], "car4": ["UNI20", "UHC"], "car5": ["VACCN", "VA CCN"],
           "car6": ["UHCMA", "UHC Dual Complete"], "car7": ["TRI05", "TRICARE For Life"], "car8": ["MCAD", "Florida Medicaid"]}, open("carriers.json", "w"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers")); sys.path.insert(1, os.path.join(ROOT, "core"))
FAILS = []
def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)[:300]))
    if not cond: FAILS.append(name)

import working_denials, work_queue as wq, work_queue_act as act
TODAY = datetime.date.today(); D = lambda n: (TODAY - datetime.timedelta(days=n)).isoformat()
# the date of service of the CO-151 re-date cases (A16, F5, F10): 40 days back - or 41 on the few days a year when 40 days back IS the last day of
# its month. The re-date rightly refuses a claim "already dated the last day of its month", and these cases are about a re-date that is made:
# with D(40) they failed on those days (12/10/2026 was one: 40 days back was 10/31) and passed on every other day.
RD = D(41) if wq.last_day_of_month(TODAY - datetime.timedelta(days=40)) == TODAY - datetime.timedelta(days=40) else D(40)
WD = working_denials

# ------------------------------------------------------------------ T. the ONE table
_wds = [open(os.path.join(ROOT, d, "working_denials.py")).read() for d in ("boards", os.path.join("scripts", "helpers"))]
check("T1 ONE table: the board's DENIAL_RULES comes from its TABLE, and both copies of working_denials.py are the same file", _wds[0] == _wds[1]
      and WD.DENIAL_RULES == {k: (v[0], v[1]) for k, v in WD.TABLE.items()})
check("T2 27/26/200/31/49 are wrong payer on the board and in the aging family",
      all(WD.DENIAL_RULES[c][0] == "COB" for c in ("27", "26", "200", "31", "49")) and {"27", "26", "200", "31", "49"} <= WD.family("WRONG_PAYER"))
check("T3 CO-151 is the CCM re-date (FIX, family REDATE; aging keeps 151 in its non-covered set for a non-CCM line)",
      WD.DENIAL_RULES["151"][0] == "FIX" and "re-date" in WD.DENIAL_RULES["151"][1] and WD.family("REDATE") == {"151"})
for rel in ("tools/button/aging_refresh.py", "scripts/helpers/aging_refresh.py"):
    t_ = open(os.path.join(ROOT, rel)).read()
    m_ = re.search(r'^INFO_REASONS = \(([^)]*)\)', t_, re.M)
    check("T4 %s takes its code sets from the one table, and its INFO_REASONS (mirror.py's marker) is the table's" % rel,
          "from working_denials import family as _family" in t_ and '_family("WRONG_PAYER")' in t_ and m_ is not None
          and set(re.findall(r'"([0-9A-Z]+)"', m_.group(1))) == set(WD.INFO_REASONS))
old = {"16": "FIX", "B9": "FIX", "58": "REVIEW", "22": "COB", "29": "TIMELY", "204": "REVIEW", "242": "CRED", "1": "PATIENT", "18": "DUPLICATE", "45": "CONTRACTUAL", "246": "INFO"}
check("T5 old rows keep their disposition", all(WD.DENIAL_RULES[k][0] == v for k, v in old.items()))
seen = set()
w = json.load(open(os.path.join(ROOT, "reports", "button", "working_denials_latest.json")))
for v in w.get("visits", []):
    for c in v.get("codes") or []: seen.add(wq.norm(str(c).split("/")[-1]))
for l in wq.era_lines(glob.glob(os.path.join(ROOT, "practices", "ehpa", "registers", "era_denials_*.json"))):
    for ch in l["charges"]: seen |= {c for _, c in ch["carc"]}
missing = sorted(c for c in seen if c and working_denials.triage(c)[0] == "UNCLASSIFIED")
check("T6 every denial code in the repository's data has a rule or REVIEW (%d codes)" % len(seen), not missing, missing)

# ------------------------------------------------------------------ P. the planner
def ev_wd(vid, pid, carc, cpt="99309", carrier="BCBS", dos=D(60), bal=200.0, codes=None):
    return {"pid": pid, "visitid": vid, "carrier": carrier, "dos": dos, "cpt": cpt, "carc": carc, "codes": codes or ["CO/CO" + carc], "status": "OPEN", "open_balance": bal, "amt": bal, "rarc": []}
def ag(vid, pid, rec, rule, payer="FLO02", dos=D(100), bal=50.0, secondary="", sent=D(70), paid_by="", carcs=""):
    return {"visitid": vid, "pid": pid, "rec": rec, "rule": rule, "payer": payer, "dos": dos, "bal": bal, "secondary": secondary, "sent": sent, "paid_by": paid_by, "carcs": carcs, "cpts": "99309", "mods": ""}
inputs = {
 "wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("1", "11", "27"), ev_wd("2", "12", "16"), ev_wd("3", "13", "B9", carrier="FLO02"), ev_wd("4", "14", "B9", cpt="99487", codes=["CO/COB9"]),
                                              ev_wd("5", "15", "29"), ev_wd("6", "16", "16", dos=D(400)), ev_wd("7", "17", "16"), ev_wd("8", "18", "226"), ev_wd("13", "23", "22", carrier="FLO99"), ev_wd("24", "34", "B9")]},
 "era": [{"visitid": "2", "pid": "", "carrier": "BCBS", "dos": D(60), "claimstatus": 1, "charges": [{"cpt": "99309", "charge": "70002", "carc": [("CO", "16")], "rarc": ["MA63"]}], "rarc": [], "when": D(5), "icn": "", "file": "x"},
         {"visitid": "6", "pid": "", "carrier": "BCBS", "dos": D(400), "claimstatus": 1, "charges": [{"cpt": "99309", "charge": "70006", "carc": [("CO", "16")], "rarc": ["MA63"]}], "rarc": [], "when": D(5), "icn": "", "file": "x"},
         {"visitid": "9", "pid": "", "carrier": "FLO02", "dos": D(40), "claimstatus": 1, "charges": [{"cpt": "99487", "charge": "70009", "carc": [("CO", "151")], "rarc": []}, {"cpt": "99489", "charge": "70010", "carc": [("CO", "234")], "rarc": []}], "rarc": [], "when": D(3), "icn": "", "file": "x"}],
 "aging": {"asof": TODAY.isoformat(), "rows": [ag("9", "19", "WAIT", "sent 0-30 days ago - inside normal adjudication"),
                                               ag("10", "20", "CORRECT & RESEND", "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill", secondary="TRI05", paid_by="FLO02"),
                                               ag("11", "21", "CORRECT & RESEND", "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill", secondary="HUM01 WEL04", paid_by="FLO02"),
                                               ag("12", "22", "WRITE OFF", "primary unpaid > 12 months from DOS, no adjudication -> WOINS untimely (dated note)", dos=D(400)),
                                               ag("14", "24", "WRITE OFF", "primary paid, no secondary on the chart -> WOCLTREQ cost-share (10/13 rule: nothing stays on the patient)", paid_by="FLO02"),
                                               ag("15", "25", "CORRECT & RESEND", "sent 91-120 days ago, no answer -> verify the plan, fix and resend as original", sent=D(100)),
                                               ag("16", "26", "CORRECT & RESEND", "sent 61-90 days ago, no answer -> claim-status check; no record at the payer = resend as original", payer="BCBS", sent=D(70)),
                                               ag("17", "27", "CORRECT & RESEND", "sent 61-90 days ago, no answer -> claim-status check; no record at the payer = resend as original", sent=D(70)),
                                               ag("18", "28", "CORRECT & RESEND", "sent 91-120 days ago, no answer -> verify the plan, fix and resend as original", sent=D(100)),
                                               ag("19", "29", "WRITE OFF", "primary unpaid > 12 months from DOS, no adjudication -> WOINS untimely (dated note)", dos=D(400)),
                                               ag("20", "30", "CORRECT & RESEND", "sent 91-120 days ago, no answer -> verify the plan, fix and resend as original", sent=D(100)),
                                               ag("21", "31", "WAIT", "sent 31-60 days ago - watch", payer="BCBS", sent=D(80)), ag("22", "32", "WAIT", "sent 31-60 days ago - watch", payer="BCBS")]},
 "ledger": {"21|BCBS": {"vid": "21", "pid": "31", "payer": "BCBS", "answer": "paid", "final": True, "sent": D(80), "dos": D(90)},
            "22|BCBS": {"vid": "22", "pid": "32", "payer": "BCBS", "answer": "not found", "final": False, "sent": D(70), "dos": D(80)}},
 "cs": {"21": {"checks": ["CHK777"], "paid_on": D(20), "paid": 88.0, "icn": "ICN21"}},
 "acted": {"18": {"acted": TODAY - datetime.timedelta(days=10), "card": {}, "tries": 1}}, "rebilled": {}, "watch": {"19"}, "board": {"30"}, "appeals": {}}
q = wq.build(inputs, TODAY); R = {r["visitid"]: r for r in q["rows"]}
expect = {"1": "COB-WRONG-PAYER", "2": "FIX-DX-0914", "3": "FIX-HOSPICE-0920", "4": "WO-CCM-HOSPICE-1015", "5": "OWNER-APPEAL", "6": "OWNER-PAST-12M-1120", "7": "OWNER-CORRECT",
          "8": "OWNER-RECORDS", "9": "FIX-REDATE-1004", "10": "BILL-SECONDARY-1015", "11": "LOOKUP-TWO-SECONDARIES-1205", "12": "WO-OLD-1102", "13": "HOLD-FLO99-0922",
          "14": "WAIT-COSTSHARE-12M", "15": "RESEND-SILENT-NOROUTE-1015", "16": "STATUS-BY-NEED-1110", "17": "WAIT-SILENT", "18": "WAIT-ACTED-30D", "19": "HOLD-TF-WATCH-1006",
          "20": "HOLD-BOARD", "21": "WO-PAID-NOT-POSTED-1102", "22": "RESEND-NOT-ON-FILE-1110", "24": "COB-WRONG-PAYER"}
for vid, rule in expect.items():
    check("P1 visit %s -> %s" % (vid, rule), (R.get(vid) or {}).get("rule") == rule, (R.get(vid) or {}).get("rule"))
check("P2 the 11/2 rule names its code (WOINS) and the CCM hospice rule WONCS", R["12"].get("code") == "WOINS" and R["4"].get("code") == "WONCS")
check("P4 (12/5/2026) a hospice denial from a plan that is not Original Medicare is planned as a wrong-payer row (CASCADE), never the GV fix",
      R["24"]["step"] == "CASCADE" and "not Original Medicare" in R["24"].get("why", "") and R["3"]["step"] == "HOSPICE_GV", (R["24"], R["3"]))
# 12/5/2026 (William's answer "GV + hospice-only write-off"): a care-management visit of a hospice chart goes in with GV, and ONLY a hospice denial (CO-B9) writes a
# care-management line off - a queue of its own, so the counts and the actor checks below see the inputs above unchanged
_ccm = lambda vid, pid, rule, carcs: dict(ag(vid, pid, "WRITE OFF", rule, carcs=carcs), cpts="99487 99489", mods="GV")
q8 = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("41", "51", "16", cpt="99487", codes=["CO/CO16"]), ev_wd("42", "52", "B9", cpt="99490", carrier="FLO02", codes=["CO/COB9"])]},
               "aging": {"asof": TODAY.isoformat(), "rows": [_ccm("43", "53", "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)", "16"),
                                                             _ccm("44", "54", "CCM denied on a hospice patient (CO-B9) -> WONCS, no appeal (10/4 and 10/15 rule, CO-B9 only since 12/5)", "B9"),
                                                             dict(_ccm("45", "55", "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)", "16"), dos=D(400)),
                                                             dict(_ccm("46", "56", "CCM denied on a hospice patient (CO-B9) -> WONCS, no appeal (10/4 and 10/15 rule, CO-B9 only since 12/5)", "B9"), dos=D(400)),
                                                             dict(_ccm("47", "57", "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)", ""), dos=D(400))]}}, TODAY)
R8 = {r["visitid"]: r for r in q8["rows"]}
check("P10 (12/5/2026) only a hospice denial writes a care-management line off: CCM denied CO-16 is corrected like any denial - also an ageing row that an older engine wrote off "
      "for GV alone; CCM denied CO-B9, with GV or without, is WONCS",
      R8["41"]["rule"] == R8["43"]["rule"] == "OWNER-CORRECT" and R8["42"]["rule"] == R8["44"]["rule"] == "WO-CCM-HOSPICE-1015" and R8["42"].get("code") == R8["44"].get("code") == "WONCS"
      and "CO-B9 only since 12/5/2026" in wq.RULES["WO-CCM-HOSPICE-1015"][3], {k: (R8[k].get("rule"), R8[k].get("code")) for k in sorted(R8)})
check("P11 (12/5/2026) past 12 months the 11/2 rule writes off only the hospice denial: an ageing row an older engine wrote off for GV alone (CO-16) is corrected "
      "like any denial, one with no denial code is not written off at all, and CO-B9 is WONCS by the 11/2 rule",
      R8["45"]["rule"] == "OWNER-CORRECT" and not R8["47"]["rule"].startswith("WO-") and R8["47"]["step"] != "WRITE_OFF"
      and R8["46"]["rule"] == "WO-OLD-1102" and R8["46"].get("code") == "WONCS" and R8["46"].get("codes") == ["B9"], {k: (R8[k].get("rule"), R8[k].get("code")) for k in ("45", "46", "47")})
check("P3 the re-date goes to the last day of the DOS month", R["9"].get("redate_to") == wq.last_day_of_month(datetime.date.fromisoformat(D(40))).isoformat())
check("P4 the paid-not-posted row carries the check number and ICN from the claim-status run file", R["21"].get("checks") == ["CHK777"] and R["21"].get("icn") == "ICN21")
check("P5 every row has a rule id, a step, a turn and a due date", all(r.get("rule") in wq.RULES and r.get("step") and r.get("turn") and r.get("due") for r in q["rows"]))
txt = json.dumps(q)
check("P6 no name / birth date / chart-number key in work_queue.json", not re.search(r'"(patient|name|dob|chart|member|subscribernum|mbi)"\s*:', txt))
check("P7 a remit's chart NUMBER is never copied", "HF0000000" not in json.dumps(wq.build({"era": [dict(inputs["era"][0], chart="HF0000000")], "aging": inputs["aging"], "wd": inputs["wd"]}, TODAY)))
check("P8 code_for: only named codes come back", wq.code_for("denied CO-29 timely filing -> WOLATE") == "WOLATE" and wq.code_for("bundled -> contractual write-off") is None)
fu = wq.build(dict(inputs, appeals={"5": D(31), "7": D(3)}), TODAY); F = {r["visitid"]: r for r in fu["rows"]}
check("P9 William's 'sent' starts the 30-day follow-up: due 30 days after the appeal went out", F["5"]["rule"] == "FOLLOWUP-APPEAL-1126" and F["5"]["due"] == TODAY.isoformat()
      and F["7"]["rule"] == "FOLLOWUP-APPEAL-1126" and F["7"]["due"] == (TODAY + datetime.timedelta(days=27)).isoformat(), (F["5"], F["7"]))
# P12 (12/5/2026): a hospice denial (CO-B9) is triaged with the visit's BILLABLE procedure - the no-charge reporting lines (1123F / 1124F, M0004) are
#   never the code a reason is read against (1123F sorts before 99xxx: every reason read INFO, and the 9/20/2026 GV re-send became an owner card)
HOSP_EM = "hospice CO-B9 on an E/M -> rebill Medicare with GV"
_hag = lambda vid, pid, rule=HOSP_EM, rec="CORRECT & RESEND", dos=D(100): dict(ag(vid, pid, rec, rule, dos=dos, carcs="B9"), cpts="1123F 99309 M0004")
q12 = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("61", "71", "B9", carrier="FLO02", dos=D(100), codes=["CO/COB9", "CO/CO246"])]},
                "era": [{"visitid": "63", "pid": "73", "carrier": "FLO02", "dos": D(100), "claimstatus": 1, "when": D(1), "icn": "", "file": "x", "rarc": [],
                         "charges": [{"cpt": "1124F", "charge": "70631", "carc": [("CO", "246")], "rarc": ["N620"]}, {"cpt": "99309", "charge": "70632", "carc": [("CO", "B9")], "rarc": []}]}],
                "aging": {"asof": D(2), "rows": [_hag("61", "71"), _hag("62", "72"), _hag("64", "74", rule="hospice CO-B9 and DOS > 12 months -> untimely write-off", rec="WRITE OFF", dos=D(400))]}}, TODAY)
R12 = {r["visitid"]: r for r in q12["rows"]}
check("P12 (12/5/2026) a hospice CO-B9 on a visit with a reporting line (1123F / 1124F / M0004) is read against its billable code: the GV re-send to Medicare "
      "(denials board and ageing page, the ageing page alone, a remit alone) and past 12 months William's hospice card - never OWNER-NO-RULE",
      [(R12.get(v_) or {}).get("rule") for v_ in ("61", "62", "63", "64")] == ["FIX-HOSPICE-0920"] * 3 + ["OWNER-HOSPICE-OLD"], {k: R12[k].get("rule") for k in sorted(R12)})
# P13 - and a remit's reporting line keeps its own reasons and remarks to itself (INFO whatever they are): read against the billable code they would make
#   a correction card of a no-charge line, the dx cascade of its remark, or take a hospice visit away from the GV re-send
_era13 = lambda vid, lines: {"visitid": vid, "pid": "8" + vid, "carrier": "FLO02", "dos": D(100), "claimstatus": 1, "when": D(1), "icn": "", "file": "x", "rarc": [],
                             "charges": [{"cpt": c_, "charge": "7%s%d" % (vid, i), "carc": [("CO", k_)], "rarc": r_} for i, (c_, k_, r_) in enumerate(lines)]}
q13 = wq.build({"era": [_era13("65", [("99309", "45", []), ("1123F", "16", ["N620"])]), _era13("66", [("99309", "B9", []), ("1123F", "16", [])]),
                        _era13("67", [("99309", "16", ["MA130"]), ("1123F", "16", ["M76"])])], "aging": {"asof": D(2), "rows": []}}, TODAY)
R13 = {r["visitid"]: r for r in q13["rows"]}
check("P13 (12/5/2026) a remit's reporting line drives nothing: its own CO-16 makes no card, it does not take a hospice CO-B9 from the GV re-send, and its dx "
      "remark (M76) does not start the dx cascade - the billable line's CO-16 MA130 is William's correction card",
      "65" not in R13 and (R13.get("66") or {}).get("rule") == "FIX-HOSPICE-0920" and (R13.get("67") or {}).get("rule") == "OWNER-CORRECT"
      and R13["67"].get("rarc") == ["MA130"] and "MA130" in R13["67"].get("kind", ""), {k: (R13[k].get("rule"), R13[k].get("rarc")) for k in sorted(R13)})

# ------------------------------------------------------------------ the stand-in AdvancedMD
import amd
CH = {}      # charge id -> dict(pid, vid, cpt, carrier, dos, insbal, patbal, billdate, pays=[(date, amt) or {date, amt, createtime, carrier, check, icn}], insbills, void)
POSTS = []; CALLS = []
PLANS = {}      # chart -> [(carN, sequence, begin date, end date)] (12/5/2026: the coverage-date guard)
RAISE = set(); FAULTPOST = set(); VOID_FAIL = set(); NEWV = [99000]; SA = {"newcharges_fault": False}      # stand-in switches of the F checks
CARNUM = {"FLO02": "1", "BCBS": "2", "FLO99": "3", "UNI20": "4", "VACCN": "5", "UHCMA": "6", "TRI05": "7", "MCAD": "8"}      # carriers.json above: carN -> the payment's carrierfid is N
def charge(cid, pid, vid, carrier="FLO02", cpt="99309", insbal=100.0, patbal=0.0, dos=D(400), billdate=D(200), pays=(), insbills=()):
    CH[cid] = dict(pid=pid, vid=vid, carrier=carrier, cpt=cpt, insbal=insbal, patbal=patbal, dos=dos, billdate=billdate, pays=list(pays), insbills=list(insbills), void="0")
def mdy(iso): y, m, d = iso.split("-"); return "%s/%s/%s" % (m, d, y)
def _pays(c):
    for p in c["pays"]:
        p = p if isinstance(p, dict) else {"date": p[0], "amt": p[1]}
        yield dict({"createtime": p["date"], "carrier": c["carrier"], "check": "", "icn": "", "reasons": []}, **p)
def stand_in(body, timeout=180, **k):
    act_ = re.match(r'<ppmdmsg action="([^"]*)"', body).group(1)
    if act_ == "gettxhistory":
        pid = re.search(r'patientid="(\d+)"', body).group(1); vid = re.search(r'visitid="(\d+)"', body).group(1)
        rows = "".join('<charge id="%s" visit="%s" proccode="%s" carrier="%s" dos="%s" insbal="%.2f" patbal="%.2f" billdate="%s" fee="100.00" void="%s">%s</charge>' % (
            cid, c["vid"], c["cpt"], c["carrier"], mdy(c["dos"]), c["insbal"], c["patbal"], mdy(c["billdate"]) if c["billdate"] else "", c["void"],
            "".join('<payment amount="%.2f" date="%s" createtime="%s 10:00:00 AM" carrier="%s" checknumber="%s" void="0"><payreasonlist>%s</payreasonlist></payment>' % (
                p["amt"], mdy(p["date"]), mdy(p["createtime"]), p["carrier"], p["check"],
                "".join('<payreason code="%s" amount="%.2f"/>' % (k, a) for k, a in p["reasons"])) for p in _pays(c)))
            for cid, c in CH.items() if c["pid"] == pid and (vid == "0" or c["vid"] == vid))
        return "<PPMDResults><Results>%s</Results></PPMDResults>" % rows
    if act_ == "getchargedetaildataicd10":
        cid = re.search(r'chargeid="(\d+)"', body).group(1); c = CH[cid]
        pays = "".join('<payment id="pay%s%d" paymentcode="PE" date="%s" amount="%.2f" checknumber="%s" carrierfid="%s" origrefnum="%s" void="0"/>' % (
            cid, i, mdy(p["date"]), p["amt"], p["check"], CARNUM.get(p["carrier"], ""), p["icn"]) for i, p in enumerate(_pays(c)))
        bills = "".join('<insbill carriername="%s" billeddate="%s" paperedi="%s" claimrun="%s"/>' % (b.get("carrier", ""), mdy(b["date"]), b.get("paperedi", "E"), b.get("run", "1"))
                        for b in c["insbills"])
        return ('<PPMDResults><Results><patient id="pat%s"/><visit id="vst%s" date="%s" profile="prof1" insorder="1,2"/><charge id="charge%s" insbalance="%.2f" insportion="%.2f" '
                'patportion="0.00" patbalance="0.00">%s</charge>%s</Results></PPMDResults>') % (c["pid"], c["vid"], mdy(c["dos"]), cid, c["insbal"], c["insbal"], pays, bills)
    if act_ == "getdemographic":
        m_ = re.search(r'patientid="(?:pat)?(\d+)"', body); pid = m_.group(1) if m_ else "1"
        plans = PLANS.get(pid) or [("car1", "1", "", ""), ("car2", "2", "", "")]
        return '<PPMDResults><Results><patient id="pat%s" name="chart one" dob=""/><respparty id="resp1"/>%s</Results></PPMDResults>' % (pid, "".join(
            '<insplan id="ins%d" carrier="%s" sequence="%s" begindate="%s" enddate="%s"/>' % (i + 1, car, seq, mdy(b) if b else "", mdy(e) if e else "") for i, (car, seq, b, e) in enumerate(plans)))
    if act_ == "addpayments":
        if any("charge%s" % x in body for x in RAISE): raise RuntimeError("the connection dropped")
        if any("charge%s" % x in body for x in FAULTPOST):
            return '<PPMDResults><Error><Fault><detail><description>Patient INVENTED, PERSON 19500101 is locked by another user</description></detail></Fault></Error></PPMDResults>'
        POSTS.append(body); return '<PPMDResults success="1"/>'
    if act_ == "addvisit":
        NEWV[0] += 1; return '<PPMDResults><Results><visit id="vst%d"/></Results></PPMDResults>' % NEWV[0]
    if act_ == "updvisitwithnewcharges":
        if SA["newcharges_fault"]: return '<PPMDResults><Error><Fault><detail><description>invalid diagnosis pointer</description></detail></Fault></Error></PPMDResults>'
        nv = re.search(r'<visit id="vst(\d+)"', body).group(1); pid = re.search(r'patientid="pat(\d+)"', body).group(1)
        for i, (d, pc) in enumerate(re.findall(r'<charge id=""[^>]*begindate="([^"]*)"[^>]*proccode="([^"]*)"', body)):
            m_, d_, y_ = d.split("/"); charge("6%s%d" % (nv, i), pid, nv, cpt=pc.replace("pcode", ""), dos="%s-%s-%s" % (y_, m_, d_), billdate="")
        return '<PPMDResults><Results success="1"/></PPMDResults>'
    raise AssertionError("the stand-in AdvancedMD has no answer for %s" % act_)
amd.post = stand_in; amd.login_cached = lambda psw=None: ("https://web", "tok")
sys.modules.setdefault("era_post", types.ModuleType("era_post"))      # the real one opens a log beside itself in the repository at import
import freq1_visit, move_to_ins, dx_primary_fix, working_denials_act, resave
freq1_visit.run = lambda vid, cid, seq: CALLS.append(("freq1", str(vid), str(seq))) or "freq1 + rebill seq %s -> 204" % seq
freq1_visit.reroute = lambda vid, cid, order, seq=None, dry=False: CALLS.append(("reroute", str(vid), order, dry)) or ("DRY reroute" if dry else "order set | freq1 + rebill seq 1 -> 204")
move_to_ins.move = lambda cid, seq=None, dry=False, rebill_seq=None, rebill=True: CALLS.append(("move", str(cid), seq, dry, rebill)) or ("DRY move" if dry else "moved 0.00")
dx_primary_fix.fix_visit = lambda pid, vid, cid, seq="1", dry=False, bad=None, icn=None: CALLS.append(("dx", str(vid), icn, dry)) or ("DRY v%s move" % vid if dry else "MOVE v%s -> freq7 icn %s + rebill seq 1 -> 204" % (vid, icn))
_WDA_ACT = working_denials_act.act      # the real one, for WD1 (its read-back before the claim goes out)
working_denials_act.act = lambda item, dry: CALLS.append(("hospice", str(item["vid"]), dry)) or ("DRY save" if dry else "freq1 + rebill seq 1 -> 204")
import xml.etree.ElementTree as ET, deceased_guard
def visit_charges(cid):      # the visit of a charge as resave.visit_charges answers: visit (its insurance order), patient, every live charge's detail
    c0 = CH[str(cid)]
    lines = [ET.fromstring('<charge id="charge%s" proccode="pcode%s" diagcodes="dcode1 dcode2" pos="31" tos="01" units="1" fee="%.2f" modcodes="%s"/>' % (k, c["cpt"], c["insbal"], c.get("mods", "")))
             for k, c in CH.items() if c["vid"] == c0["vid"] and c["void"] != "1"]
    return ET.fromstring('<visit id="vst%s" insorder="1" episode="ep1" profile="prof1" facility="fac1"/>' % c0["vid"]), ET.fromstring('<patient id="pat%s"/>' % c0["pid"]), lines
resave.visit_charges = visit_charges
import ins_update
def _end_date(pid, insid, **ch):      # William 12/5/2026 (rule 3): the end-date is recorded and the stand-in plan ends that day
    CALLS.append(("enddate", str(pid), str(insid), ch.get("enddate")))
    pl = list(PLANS.get(str(pid)) or [("car1", "1", "", ""), ("car2", "2", "", "")]); i = int(str(insid).replace("ins", "")) - 1
    m_, d_, y_ = ch["enddate"].split("/"); pl[i] = pl[i][:3] + ("%s-%s-%s" % (y_, m_, d_),); PLANS[str(pid)] = pl
    return True, "updated"
ins_update.update = _end_date
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (False, "no death on record")
import void_tx
def _void_charge(pid, cid):
    if str(cid) in VOID_FAIL: return False, "the charge has activity"
    CH[str(cid)]["void"] = "1"; return True, "voided"
void_tx.charge_state = lambda cid: (None, [], []); void_tx.void_charge = _void_charge
AGING_TXT = {"WOINS": "primary unpaid > 12 months from DOS, no adjudication -> WOINS untimely (dated note)",
             "WOCLTREQ": "primary paid > 12 months ago, the secondary's window is closed -> WOCLTREQ"}

def run(rows, *flags):
    json.dump({"planned": D(1) + "T00:00:00Z", "rows": rows}, open("registers/work_queue.json", "w"))
    out = []
    a = act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0900Z"] + list(flags))
    act.Actor(a, out=out.append).run()
    return out
def qrow(vid, pid, rule, **kw):
    r = {"visitid": vid, "pid": pid, "payer": kw.pop("payer", "FLO02"), "dos": D(400), "amount": 100.0, "step": wq.RULES[rule][0], "rule": rule, "turn": wq.RULES[rule][1], "due": TODAY.isoformat()}
    r.update(kw)
    if rule == "WO-OLD-1102" and "aging_rule" not in r and r.get("code") in AGING_TXT: r["aging_rule"] = AGING_TXT[r["code"]]      # as the planner writes it
    return r

# ------------------------------------------------------------------ A. the actor
charge("70101", "101", "801"); charge("70102", "102", "802", pays=[(D(0), 25.0)]); charge("70103", "103", "803")
charge("70104", "104", "804", carrier="FLO99"); charge("70105", "105", "805"); charge("70106", "106", "806", billdate=D(10))
open("registers/rebill_log.jsonl", "w").write(json.dumps({"at": D(5) + "T01:00:00Z", "visit": "805", "charge": "70105", "seq": 1, "status": 204, "by": "x"}) + "\n")
json.dump({"items": [{"id": "w", "visits": [{"vid": "803"}]}]}, open("registers/tf_writeoff_watch.json", "w"))
rows = [qrow("801", "101", "WO-OLD-1102", code="WOINS"), qrow("802", "102", "WO-OLD-1102", code="WOINS"), qrow("803", "103", "WO-OLD-1102", code="WOINS"),
        qrow("804", "104", "WO-OLD-1102", code="WOINS"), qrow("805", "105", "RESEND-NOT-ON-FILE-1110"), qrow("806", "106", "RESEND-NOT-ON-FILE-1110")]
out = run(rows)
check("A1 dry by default: nothing posted, nothing rebilled, the register is the _dry file", not POSTS and not [c for c in CALLS if c[0] == "freq1"] and os.path.exists("registers/work_queue_act_2026-11-26T0900Z_dry.jsonl")
      and not os.path.exists("registers/work_queue_act_2026-11-26T0900Z.jsonl"), (POSTS, CALLS))
out = run(rows, "--live")
check("A2 live: the 11/2 write-off posts WOINS for the live insurance balance", len(POSTS) == 1 and 'code="WOINS"' in POSTS[0] and 'amount="100.00"' in POSTS[0] and "charge70101" in POSTS[0], POSTS)
J = "\n".join(out)
check("A3 skip: a payment came since the plan", "SKIP v802" in J and "payment came since the plan" in J)
check("A4 skip: on the timely-filing watch", "SKIP v803" in J and "timely-filing watch" in J)
check("A5 skip: FLO99 balance", "SKIP v804" in J and "FLO99" in J)
check("A6 skip: re-sent by any helper in the last 30 days (rebill_log) and a recent bill date", "SKIP v805" in J and "SKIP v806" in J and "30-day wait" in J)
reg = [json.loads(l) for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl")]
check("A7 the register: ids, action, rule id, dollars, result only", len(reg) == 1 and set(reg[0]) <= {"at", "stamp", "visit", "pid", "action", "rule", "dollars", "result", "ok", "live", "code"}
      and reg[0]["rule"] == "WO-OLD-1102" and reg[0]["dollars"] == 100.0, reg)
n_posts = len(POSTS); out = run(rows, "--live")
check("A8 idempotent: a second start the same day acts on nothing (its own register)", len(POSTS) == n_posts and "SKIP v801" in "\n".join(out) and "acted on" in "\n".join(out), out[-1:])
charge("70111", "111", "811", insbal=60.0); charge("70112", "112", "812", insbal=70.0)
POSTS.clear(); CALLS.clear()
out = run([qrow("811", "111", "WO-OLD-1102", code="WOINS"), qrow("811", "111", "RESEND-NOT-ON-FILE-1110")], "--live")
check("A9 one action per visit per run (two rows for one visit -> one action)", len(POSTS) + len([c for c in CALLS if c[0] == "freq1"]) == 1 and "one action per visit" in "\n".join(out), (POSTS, CALLS))
charge("70113", "113", "813"); charge("70114", "114", "814")
POSTS.clear()
out = run([qrow("813", "113", "WO-OLD-1102", code="WOINS"), qrow("814", "114", "WO-OLD-1102", code="WOINS")], "--live", "--max", "1")
check("A10 the run's cap: --max 1 acts once, the rest waits for the next run", len(POSTS) == 1 and "LATER" in "\n".join(out))
charge("70115", "115", "815"); CALLS.clear()
out = run([qrow("815", "115", "COB-WRONG-PAYER")], "--live")
check("A11 wrong payer is listed for the run's RULE C cascade - nothing sent", not CALLS and "CASCADE v815" in "\n".join(out))
out = run([qrow("815", "115", "COB-WRONG-PAYER")], "--live", "--reroute", "815=2,1")
check("A12 --reroute does ONE re-route with the cascade's order", CALLS == [("reroute", "815", "2,1", False)], CALLS)
charge("70116", "116", "816", dos=D(100)); CALLS.clear()
out = run([qrow("816", "116", "FIX-DX-0914", dos=D(100))], "--live")
check("A13 a dx correction with no payer claim number is William's card, never a guess", not CALLS and "CARD v816" in "\n".join(out) and "OWNER-NO-ICN" in "\n".join(out), out)
charge("70117", "117", "817", dos=D(100)); CALLS.clear()
out = run([qrow("817", "117", "FIX-DX-0914", dos=D(100), icn="ICN817")], "--live")
check("A14 with the claim number the dx cascade resends as frequency 7", CALLS == [("dx", "817", "ICN817", False)], CALLS)
charge("70118", "118", "818", dos=D(100), billdate=D(90), insbal=20.0, pays=[{"date": D(60), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]}]); CALLS.clear()      # Medicare paid 60 days ago, nothing billed since
PLANS["118"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
out = run([qrow("818", "118", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")], "--live")
check("A15 the secondary: the visit order gains its sequence (move_to_ins, no rebill), then ONE frequency-1 rebill to it",
      CALLS == [("move", "70118", "1,2", False, False), ("freq1", "818", "2")], CALLS)
charge("70119", "119", "819", cpt="99487", dos=RD, billdate=D(35)); charge("70120", "119", "819", cpt="99489", dos=RD, billdate=D(35))
out = run([qrow("819", "119", "FIX-REDATE-1004", dos=RD)])
check("A16 CO-151 on CCM (dry): ONE new visit on the month's last day with both lines, the old lines voided",
      "DRY would re-enter 2 line(s) on %s" % wq.last_day_of_month(datetime.date.fromisoformat(RD)).strftime("%m/%d/%Y") in "\n".join(out), out)
charge("70131", "131", "831", dos=D(100), billdate=D(90))
os.makedirs("board/items", exist_ok=True); json.dump({"id": "other-131", "amdid": "131", "patient": "chart 131 twin", "dob": "", "status": "done"}, open("board/items/other-131.json", "w"))
out = run([qrow("831", "131", "OWNER-APPEAL", dos=D(100), codes=["CO50"], kind="appeal: CO-50")], "--live", "--board-file", "outbox/board_updates_t.json", "--items-dir", "board")
bf = json.load(open("outbox/board_updates_t.json")); ops = [o for o in bf["ops"] if o["id"] == "denial-131-831"]
check("A17 William's turn: ONE card per visit in the run's board file (status william, twinned by chart, no `updated`), and the APPEAL line",
      len(ops) == 1 and ops[0]["set"]["status"] == "william" and ops[0]["set"].get("twins") == ["other-131"] and "updated" not in json.dumps(bf) and "APPEAL v831" in "\n".join(out), (ops, out[-3:]))
out = run([qrow("831", "131", "OWNER-APPEAL", dos=D(100), codes=["CO50"])], "--live", "--board-file", "outbox/board_updates_t2.json", "--items-dir", "board")
check("A18 the card is not made twice", not os.path.exists("outbox/board_updates_t2.json") and "already on William's turn" in "\n".join(out))

# ------------------------------------------------------------------ W. the write-off guard, WOINSBANK
def refused(*a, **k):
    try: act.guard_writeoff(*a, **k); return False
    except act.Refused: return True
check("W1 a code the rulebook does not name is refused (WOBAD, WOCOUR)", refused("WOBAD", "WO-OLD-1102", "FLO02") and refused("WOCOUR", "WO-OLD-1102", "FLO02"))
check("W2 no rule id, no write-off", refused("WOINS", None, "FLO02") and refused("WOINS", "COB-WRONG-PAYER", "FLO02"))
check("W3 FLO99 is never written off", refused("WOINS", "WO-OLD-1102", "FLO99"))
check("W4 WOINSBANK only with a Treasury match, and a paid-not-posted claim only WOINSBANK", refused("WOINSBANK", "WO-PAID-NOT-POSTED-1102", "BCBS") and refused("WOINS", "WO-PAID-NOT-POSTED-1102", "BCBS", treasury_ok=True)
      and not refused("WOINSBANK", "WO-PAID-NOT-POSTED-1102", "BCBS", treasury_ok=True))
open("deposits_ledger.csv", "w").write("date,amount,descriptor,family,era_check,status\n%s,88.00,Bcbsf,BCBS,0CHK777,matched\n" % D(18))
charge("70121", "121", "821", carrier="BCBS", insbal=88.0, dos=D(90), billdate=D(80)); charge("70122", "122", "822", carrier="BCBS", insbal=40.0, dos=D(90), billdate=D(80))
POSTS.clear()
out = run([qrow("821", "121", "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK777"], paid_on=D(20)),
           qrow("822", "122", "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK999"], paid_on=D(20))], "--live", "--treasury", "deposits_ledger.csv")
check("W5 the check matches a Treasury deposit -> WOINSBANK with that check number", len(POSTS) == 1 and 'code="WOINSBANK"' in POSTS[0] and 'checknumber="CHK777"' in POSTS[0] and "charge70121" in POSTS[0], POSTS)
check("W6 no match -> a LIST line, nothing written", "LIST v822" in "\n".join(out) and not any("charge70122" in p for p in POSTS))
# W8 (12/5/2026, William's answer "GV + hospice-only write-off"): the actor writes a care-management line off only on a hospice denial (CO-B9), whatever
# the plan says - a plan written before 12/5/2026 included (its CCM rows carry the codes they were planned on)
CCM_OLD = "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)"
CCM_NEW = "CCM denied on a hospice patient (CO-B9) -> WONCS, no appeal (10/4 and 10/15 rule, CO-B9 only since 12/5)"
for _n in ("8841", "8842", "8843", "8844"): charge("7" + _n, _n, _n, cpt="99487")
POSTS.clear(); CALLS.clear()
out = run([qrow("8841", "8841", "WO-CCM-HOSPICE-1015", code="WONCS", codes=["CO16"]), qrow("8842", "8842", "WO-OLD-1102", code="WONCS", aging_rule=CCM_OLD, codes=["16"]),
           qrow("8843", "8843", "WO-CCM-HOSPICE-1015", code="WONCS", codes=["COB9"]), qrow("8844", "8844", "WO-OLD-1102", code="WONCS", aging_rule=CCM_NEW, codes=["B9"])], "--live")
J8 = "\n".join(out)
check("W8 (12/5/2026) the actor writes a care-management line off only on a hospice denial (CO-B9), a plan from an older planner included: CO-16 is refused (the CCM "
      "rule, and the 11/2 rule over an ageing row written off for GV alone) with nothing posted; CO-B9 posts WONCS; other 11/2 write-offs are unchanged",
      "REFUSED v8841" in J8 and "REFUSED v8842" in J8 and J8.count("only on a hospice denial") >= 2 and len(POSTS) == 2 and all('code="WONCS"' in p for p in POSTS)
      and any("charge78843" in p for p in POSTS) and any("charge78844" in p for p in POSTS) and not any("charge78841" in p or "charge78842" in p for p in POSTS)
      and refused("WONCS", "WO-CCM-HOSPICE-1015", "FLO02", codes=[]) and not refused("WONCS", "WO-CCM-HOSPICE-1015", "FLO02", codes=["PRB9"])
      and not refused("WOINS", "WO-OLD-1102", "FLO02", aging_rule=AGING_TXT["WOINS"], codes=["CO16"]), (out, POSTS))
check("W7 Treasury ledger: check numbers compare without leading zeros or punctuation", wq.norm_check("0CHK-777") == wq.norm_check("CHK777"))

# ------------------------------------------------------------------ F. the independent review of 11/26/2026: ONE named check per finding
def lines_of(vid): return [e for e in (json.loads(l) for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl") if l.strip()) if e["visit"] == vid]
# F1 - the Treasury ledger's status column: only MATCHED counts, in every file
open("ledger_f1.csv", "w").write("date,amount,descriptor,family,era_check,status\n%s,88.00,Bcbsf,BCBS,CHK911,POSSIBLE\n%s,88.00,Bcbsf,BCBS,CHK912,PROBABLE\n" % (D(18), D(18)))
open("ledger_f1b.csv", "w").write("date,amount,descriptor,family,era_check\n%s,88.00,Bcbsf,BCBS,CHK913\n" % D(18))
for i in (1, 2, 3): charge("7910%d" % i, "910%d" % i, "910%d" % i, carrier="BCBS", insbal=88.0, dos=D(90), billdate=D(80))
POSTS.clear()
out = run([qrow("910%d" % i, "910%d" % i, "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK91%d" % i], paid_on=D(20)) for i in (1, 2, 3)],
          "--live", "--treasury", "ledger_f1.csv,ledger_f1b.csv")
J = "\n".join(out)
check("F1 (finding 1) WOINSBANK only on a Treasury row whose status is exactly MATCHED: POSSIBLE, PROBABLE and a row with no status -> LIST, nothing posted",
      not POSTS and all("LIST v910%d" % i in J for i in (1, 2, 3)) and wq.treasury_checks(["ledger_f1.csv", "ledger_f1b.csv"]) == {}, (POSTS, out[-1:]))
# F2 - payments by when they were POSTED (createtime), on the basis day too; the check already posted; the payer that already paid
late = {"date": D(15), "amt": 60.0, "createtime": TODAY.isoformat()}      # a remit POSTED today whose check is dated 15 days ago (before the plan's basis)
charge("79201", "9201", "9201", insbal=40.0, pays=[late])
charge("79202", "9202", "9202", insbal=40.0, dos=D(120), billdate=D(100), pays=[late])
charge("79203", "9203", "9203", carrier="BCBS", insbal=40.0, dos=D(90), billdate=D(80), pays=[{"date": D(20), "amt": 48.0, "createtime": D(12), "check": "CHK920"}])
charge("79204", "9204", "9204", insbal=40.0, dos=D(120), billdate=D(100), pays=[(D(100), 60.0)])      # the payer paid long before the plan
open("ledger_f2.csv", "w").write("date,amount,descriptor,family,era_check,status\n%s,48.00,Bcbsf,BCBS,CHK920,MATCHED\n" % D(19))
POSTS.clear(); CALLS.clear()
out = run([qrow("9201", "9201", "WO-OLD-1102", code="WOINS", basis=D(10)), qrow("9202", "9202", "RESEND-NOT-ON-FILE-1110", dos=D(120), basis=D(10)),
           qrow("9203", "9203", "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK920"], paid_on=D(20), dos=D(90), basis=D(10)),
           qrow("9204", "9204", "RESEND-NOT-ON-FILE-1110", dos=D(120), basis=D(10))], "--live", "--treasury", "ledger_f2.csv")
J = "\n".join(out)
check("F2 (finding 2) 'a payment since the plan' goes by when it was POSTED (posted today, check dated before the plan): WRITE_OFF and RESEND skip; a check already posted "
      "on the visit is never WOINSBANK; no resend to a payer that already paid on the visit",
      not POSTS and not [c for c in CALLS if c[0] == "freq1"] and "SKIP v9201 WO-OLD-1102: a payment came since the plan" in J and "SKIP v9202 RESEND-NOT-ON-FILE-1110: a payment came since the plan" in J
      and "SKIP v9203 WO-PAID-NOT-POSTED-1102: check CHK920 is already posted on the visit" in J and "SKIP v9204 RESEND-NOT-ON-FILE-1110: FLO02 already paid on this visit" in J, (POSTS, CALLS, out))
# F3 - the crossover: the actor reads the claim detail first; the planner sends 'billed on/after the primary paid' to claim status
def ag3(vid, sec, sent, paid):
    return {"visitid": vid, "pid": vid, "rec": "CORRECT & RESEND", "rule": "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill",
            "payer": "FLO02", "dos": D(90), "bal": 40.0, "secondary": sec, "sent": sent, "paid_on": paid, "paid_by": "FLO02", "carcs": "", "cpts": "99309", "mods": ""}
q3 = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [ag3("9311", "BCBS", D(40), D(45)), ag3("9312", "AAR01", D(65), D(70)), ag3("9313", "BCBS", D(67), D(70)), ag3("9314", "TRI05", D(75), D(70))]}}, TODAY)
R3 = {r["visitid"]: (r["rule"], r.get("payer")) for r in q3["rows"]}
charge("79301", "9301", "9301", insbal=40.0, dos=D(80), billdate=D(70), pays=[(D(45), 110.0)],
       insbills=[{"carrier": "FLORIDA MEDICARE", "date": D(70)}, {"carrier": "FLORIDA BLUE", "date": D(45), "paperedi": "X", "run": "N/A"}])
CALLS.clear()
out = run([qrow("9301", "9301", "BILL-SECONDARY-1015", dos=D(80), secondary="BCBS", amount=40.0)], "--live")
check("F3 (finding 3) a secondary that already holds the claim (an X-marked crossover bill) is never moved or rebilled; the planner never bills a secondary again when the claim "
      "was billed on/after the primary's payment: its answer is awaited 61 days, then the Sunday claim status asks the secondary itself where it can be asked "
      "(William 12/5/2026, answer 3 - Florida Blue here), else William's card (AARP) - never a second claim",
      not CALLS and "SKIP v9301 BILL-SECONDARY-1015: the secondary already holds the claim" in "\n".join(out)
      and R3 == {"9311": ("WAIT-CROSSOVER-0921", "BCBS"), "9312": ("OWNER-CROSSOVER-SILENT-0921", "AAR01"), "9313": ("STATUS-SECONDARY-1205", "BCBS"), "9314": ("BILL-SECONDARY-1015", "FLO02")},
      (CALLS, out, R3))
# F4 - FLO99 on any line; every write-off line guarded before the first post; a post that breaks off is still recorded
charge("79401", "9401", "9401", insbal=70.0); charge("79402", "9401", "9401", carrier="FLO99", insbal=30.0)
charge("79403", "9403", "9403", insbal=70.0); charge("79404", "9403", "9403", carrier="ZZZ01", insbal=30.0)      # the second line has no carrier code
charge("79405", "9405", "9405", insbal=60.0); charge("79406", "9405", "9405", insbal=40.0); RAISE.add("79406")    # the second post breaks off
POSTS.clear()
out = run([qrow("9401", "9401", "WO-OLD-1102", code="WOINS"), qrow("9403", "9403", "WO-OLD-1102", code="WOINS", payer="ZZZ01"), qrow("9405", "9405", "WO-OLD-1102", code="WOINS")], "--live")
RAISE.clear(); J = "\n".join(out); l4 = lines_of("9405")
check("F4 (finding 4) FLO99 on ANY line holds the visit; every write-off line is guarded before the first post (nothing posted when one line fails); a post that breaks "
      "off midway is still recorded (ok=False)",
      "SKIP v9401 WO-OLD-1102: FLO99 balance on a line" in J and "REFUSED v9403" in J and not any("charge79401" in p or "charge79403" in p for p in POSTS)
      and len(l4) == 1 and l4[0]["ok"] is False and "c79405 WOINS $60.00 ok" in l4[0]["result"] and any("charge79405" in p for p in POSTS), (out, l4))
# F5 - the CO-151 re-date: a partial write is recorded at once and counts as acted; failures void what was written and card William
charge("79501", "9501", "9501", cpt="99487", dos=RD, billdate=D(35)); SA["newcharges_fault"] = True; n0 = NEWV[0]
out = run([qrow("9501", "9501", "FIX-REDATE-1004", dos=RD)], "--live"); out2 = run([qrow("9501", "9501", "FIX-REDATE-1004", dos=RD)], "--live")
SA["newcharges_fault"] = False
charge("79502", "9502", "9502", cpt="99487", dos=RD, billdate=D(35)); VOID_FAIL.add("79502")
out3 = run([qrow("9502", "9502", "FIX-REDATE-1004", dos=RD)], "--live")
VOID_FAIL.clear(); l1, l2 = lines_of("9501"), lines_of("9502")
check("F5 (finding 5) the CO-151 re-date records its new visit at once (wrote) and counts it as acted - a second start makes no second new visit; a failed charge step and "
      "an old line that cannot be voided end ok=False with William's card",
      NEWV[0] - n0 == 2 and any(e.get("wrote") and e.get("new_visit") for e in l1) and "SKIP v9501" in "\n".join(out2)
      and [e["ok"] for e in l1 if e["action"] == "REDATE"] == [False, False] and any(e["action"] == "CARD" and e["rule"] == "OWNER-REDATE-1004" for e in l1)
      and [e["ok"] for e in l2 if e["action"] == "REDATE"] == [False, False] and any(e["action"] == "CARD" and e["rule"] == "OWNER-REDATE-1004" and "not voided" in e["result"] for e in l2),
      (out, out2, out3, l1, l2))
# F6 - overlapping runs: the repository's registers merged in right before the live pass; the prompts' lock
os.makedirs("repo_regs", exist_ok=True)
open("repo_regs/work_queue_act_2026-11-26T0215Z.jsonl", "w").write(json.dumps({"at": TODAY.isoformat() + "T02:20:00Z", "stamp": "2026-11-26T0215Z", "visit": "9601", "pid": "9601",
    "action": "RESEND", "rule": "RESEND-NOT-ON-FILE-1110", "dollars": 100.0, "result": "freq1 + rebill seq 1 -> 204", "ok": True, "live": True}) + "\n")
open("repo_regs/rebill_log.jsonl", "w").write(json.dumps({"at": TODAY.isoformat() + "T02:20:00Z", "visit": "9601", "charge": "79601", "seq": 1, "status": 204, "by": "freq1_visit.py"}) + "\n")
m1 = wq.merge_registers("repo_regs", "registers"); m2 = wq.merge_registers("repo_regs", "registers")
charge("79601", "9601", "9601", dos=D(120), billdate=D(100)); CALLS.clear()
out = run([qrow("9601", "9601", "RESEND-NOT-ON-FILE-1110", dos=D(120))], "--live")
prompts = [open(os.path.join(ROOT, "nightly", "live", f)).read() for f in ("billing_button.txt", "columns.txt", "cascade.txt")]
check("F6 (finding 6) overlapping runs: `work_queue.py merge` adds the repository's act-register and rebill_log lines to the workspace (once, nothing removed) so this workspace "
      "skips a visit another run rebilled; the three prompts take the Drive 'work queue RUNNING' lock and pull + merge right before the live pass",
      m1 == (2, 1, 1) and m2 == (0, 0, 0) and not [c for c in CALLS if c[0] == "freq1"] and "SKIP v9601" in "\n".join(out)
      and all("work queue RUNNING" in t and "pull --ff-only" in t and "work_queue.py merge" in t for t in prompts), (m1, m2, out))
# F7 - frequency 7 only with THAT payer's well-formed claim number
charge("79701", "9701", "9701", dos=D(100), billdate=D(90))
charge("79702", "9702", "9702", dos=D(100), billdate=D(90), pays=[{"date": D(70), "amt": 0.0, "carrier": "BCBS", "check": "B77", "icn": "BCBSICN0001"}])
CALLS.clear()
out = run([qrow("9701", "9701", "FIX-DX-0914", dos=D(100), icn="   "), qrow("9702", "9702", "FIX-DX-0914", dos=D(100))], "--live")
import freq7_visit
J = "\n".join(out)
check("F7 (finding 7) frequency 7 only with THAT payer's well-formed claim number: a blank ICN and another payer's ICN -> William's OWNER-NO-ICN card, nothing sent; "
      "freq7_visit.run refuses a blank claim number",
      not [c for c in CALLS if c[0] == "dx"] and "CARD v9701 pat9701 OWNER-NO-ICN" in J and "CARD v9702 pat9702 OWNER-NO-ICN" in J
      and freq7_visit.run("9702", "79702", "1", "   ") == "REFUSED freq7: no payer claim number", (CALLS, out))
# F8 - the step its rule names; the code its rule names
charge("79801", "9801", "9801", dos=D(120), billdate=D(100)); CALLS.clear()
bad = qrow("9801", "9801", "HOLD-AET12-0921", dos=D(120)); bad["step"] = "RESEND"      # a damaged row: the AET12 hold with a RESEND step
out = run([bad], "--live")
check("F8 (finding 8) the action is the step its RULE names (a HOLD row whose step says RESEND is refused) and each write-off code is the one its rule names "
      "(WO-CCM-MEDICAID-0911 is WONCS; WO-OLD-1102 takes the code of its aging rule)",
      not CALLS and "REFUSED v9801 HOLD-AET12-0921: step RESEND does not match its rule" in "\n".join(out)
      and refused("WOINS", "WO-CCM-MEDICAID-0911", "MCAD") and not refused("WONCS", "WO-CCM-MEDICAID-0911", "MCAD")
      and refused("WOCLTREQ", "WO-OLD-1102", "FLO02", aging_rule=AGING_TXT["WOINS"]) and not refused("WOINS", "WO-OLD-1102", "FLO02", aging_rule=AGING_TXT["WOINS"]), (CALLS, out))
# F9 - AdvancedMD's fault text stays out of the register
charge("79901", "9901", "9901"); FAULTPOST.add("79901")
out = run([qrow("9901", "9901", "WO-OLD-1102", code="WOINS")], "--live")
FAULTPOST.clear(); l9 = lines_of("9901"); lp = os.path.join("logs", "work_queue_act_2026-11-26T0900Z.log")
log9 = open(lp).read() if os.path.exists(lp) else ""
check("F9 (finding 9) AdvancedMD's fault text never reaches the register or the report line (cut at FAILED / FAULT); the whole answer is only in the workspace log",
      len(l9) == 1 and l9[0]["result"].endswith("FAILED") and not re.search(r"INVENTED|19500101", json.dumps(l9) + "\n".join(out)) and "INVENTED" in log9, (l9, out[-2:]))
# F10 - a dry start buys nothing outside: no date-of-death look-up, no eligibility
LOOK, ELIG = [], []
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (LOOK.append(allow_lookup), (False, ""))[1]
import elig_amd
_run_plan = elig_amd.run_plan; elig_amd.run_plan = lambda pid, insid, force=False: ELIG.append(pid) or {"status": "ACTIVE"}
charge("79951", "9951", "9951", dos=D(130), billdate=D(110)); charge("79952", "9952", "9952", cpt="99487", dos=RD, billdate=D(35))
out = run([qrow("9951", "9951", "RESEND-SILENT-NOROUTE-1015", dos=D(130)), qrow("9952", "9952", "FIX-REDATE-1004", dos=RD)])      # no --live
elig_amd.run_plan = _run_plan; deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (False, "no death on record")
J = "\n".join(out)
check("F10 (finding 10) a dry start buys no date-of-death look-up (the guard is asked with allow_lookup=False and says 'date of death not checked') and asks no eligibility "
      "(RESEND-SILENT-NOROUTE prints its DRY line before the free checks)",
      LOOK and not any(LOOK) and not ELIG and "DRY free checks" in J and "DRY - date of death not checked" in J, (LOOK, ELIG, out))
# F11 - the deceased guard before any helper edits a visit it will send
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (str(pid) == "9971", "blocked")
charge("79971", "9971", "9971", dos=D(100), billdate=D(90)); CALLS.clear()
r11 = qrow("9971", "9971", "FIX-HOSPICE-0920", dos=D(100))
out = run([r11], "--live"); out2 = run([r11], "--live")
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (False, "no death on record")
l11 = lines_of("9971")
q11 = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("9971", "9971", "B9", carrier="FLO02", dos=D(100))]}, "acted": wq.last_actions(wq.act_lines(["registers"]))}, TODAY)
check("F11 (finding 11) the deceased guard is asked before any helper edits a visit it will send: a block = no edit, a HOLD-DEATH line, the visit on the date-of-death list; "
      "the next start and the planner hold it",
      not CALLS and [e["action"] for e in l11] == ["HOLD-DEATH"] and os.path.exists("outbox/work_queue_death_2026-11-26T0900Z.json")
      and "SKIP v9971 FIX-HOSPICE-0920: held" in "\n".join(out2) and [r["rule"] for r in q11["rows"]] == ["HOLD-DEATH"], (CALLS, l11, out, out2, q11["rows"]))

# ------------------------------------------------------------------ R. the recovered block
mon, sun = wq.week_of(TODAY)
lines = [{"at": (mon - datetime.timedelta(days=3)).isoformat() + "T01:00:00Z", "visit": "1", "pid": "9", "action": "RESEND", "rule": "RESEND-NOT-ON-FILE-1110", "dollars": 150.0, "ok": True, "live": True},
         {"at": mon.isoformat() + "T01:00:00Z", "visit": "2", "pid": "9", "action": "SECONDARY", "rule": "BILL-SECONDARY-1015", "dollars": 40.0, "ok": True, "live": True},
         {"at": mon.isoformat() + "T02:00:00Z", "visit": "3", "pid": "9", "action": "WRITE_OFF", "rule": "WO-OLD-1102", "dollars": 75.5, "ok": True, "live": True, "code": "WOINS"}]
worked = wq.worked_visits(lines)
pays = {"1": [((mon - datetime.timedelta(days=5)).isoformat(), 99.0), (mon.isoformat(), 120.0)], "2": [(mon.isoformat(), 30.0)], "3": [(mon.isoformat(), 10.0)]}
b = wq.recovered_block(worked, pays, lines, TODAY, {"rebills": 507, "visits": 486, "paid_visits": 10, "paid_after": 1234.5})
check("R1 recovered: insurance money posted this week AFTER the queue's action on the claims it worked (a payment before the action and a written-off claim do not count)",
      b["recovered"] == 120.0 and b["claims"] == 1, b)
check("R2 re-sent this week and written off by code", b["resent"] == 40.0 and b["written_off"] == {"WOINS": 75.5}, b)
check("R3 paid_since per worked visit and the baseline in the line", wq.paid_since(pays["1"], worked["1"]["at"]) == 120.0 and "507 rebills" in b["line"] and b["line"].startswith("Recovered this week"), b["line"])
dr = open(os.path.join(ROOT, "tools", "button", "denials_refresh.py")).read()
check("R4 denials_refresh writes paid_since and the recovered block", 'v["paid_since"]' in dr and 'out["recovered"] = _wq.recovered_block' in dr and open(os.path.join(ROOT, "scripts", "helpers", "denials_refresh.py")).read() == dr)

# ------------------------------------------------------------------ X. the prompts agree
cl = open(os.path.join(ROOT, "nightly", "live", "columns.txt")).read().splitlines()[16]
check("X1 columns.txt agrees with billing_button.txt: no freq1_visit.run after dx_primary_fix", "never follow them with freq1_visit.run" in cl and "when the denial is a primary-position diagnosis, then freq1_visit.run" not in cl, cl[:200])
for f in ("billing_button.txt", "columns.txt"):
    t = open(os.path.join(ROOT, "nightly", "live", f)).read()
    check("X2 %s runs the planner, then the actor live" % f, "python3 work_queue.py" in t and "work_queue_act.py --live" in t)

# ------------------------------------------------------------------ C. William 11/26/2026: at most 15 new cards a day across all runs, biggest dollars first
_cwd_c = os.getcwd(); os.chdir(tempfile.mkdtemp(dir=os.environ.get("TMPDIR") or None))      # registers of their own: the cards of the checks above do not count today
os.makedirs("registers", exist_ok=True); os.makedirs("outbox", exist_ok=True)
cap_rows = [qrow(str(9900 + i), str(9900 + i), "OWNER-NO-RULE", amount=float(100 + 10 * i)) for i in range(20)]
o1 = run(cap_rows, "--live", "--board-file", "outbox/board_cap1.json")
c1 = "\n".join(l for l in o1 if l.startswith("CARD v99"))
o2 = run(cap_rows, "--live", "--board-file", "outbox/board_cap2.json")
c2 = [l for l in o2 if l.startswith("CARD v99")]
os.chdir(_cwd_c)
check("C1 at most 15 new cards a day across all runs, the largest dollars first (William 11/26/2026); a second run the same day adds none",
      c1.count("CARD v99") == 15 and all(("CARD v%d " % (9900 + i)) in c1 for i in range(5, 20)) and not any(("CARD v%d " % (9900 + i)) in c1 for i in range(5)) and not c2,
      (c1.count("CARD v99"), len(c2), o2[-1:]))

# 11/27/2026: a secondary balance the unpaid list hid (aging_refresh's Mass Write-off source) that the secondary already holds - billed
#   on/after the primary's payment, the crossover - is HELD (no resend, no card per visit); one billed before the primary paid keeps its rule.
_x = lambda vid, sent, paid_on: dict(ag(vid, vid, "CORRECT & RESEND", "secondary unanswered > 60 days -> check status, resend as original (verify the plan first)",
                                       payer="TRI05", sent=sent, paid_by="FLO02"), paid_on=paid_on)
_xb = lambda vid, sent, paid_on: dict(_x(vid, sent, paid_on), payer="BCBS")
qx = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_x("9601", D(80), D(80)), _x("9602", D(150), D(120)), _xb("9603", D(80), D(80))]},
               "wd": {"asof": TODAY.isoformat(), "visits": []}, "era": []}, TODAY)
Rx = {r["visitid"]: r["rule"] for r in qx["rows"]}
check("XC1 money first (William 11/27/2026): a crossover the secondary holds is never re-sent - no claim-status route (TRICARE For Life) = HOLD-CROSSOVER-1127, "
      "a route (Florida Blue) = STATUS-CROSSOVER-1127; billed before the primary paid keeps its resend rule",
      Rx.get("9601") == "HOLD-CROSSOVER-1127" and Rx.get("9603") == "STATUS-CROSSOVER-1127" and Rx.get("9602") == "RESEND-SILENT-NOROUTE-1015", Rx)

# 11/27/2026: a visit on the enrollment-hold list (Pam's Humana enrollment) is held until its date - no resend, write-off or card
qh = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_x("9701", D(80), D(80)), _x("9702", D(80), D(80))]}, "wd": {"asof": TODAY.isoformat(), "visits": []}, "era": [],
               "enroll_hold": {"9701": TODAY + datetime.timedelta(days=90), "9702": TODAY - datetime.timedelta(days=1)}}, TODAY)
Rh = {r["visitid"]: r["rule"] for r in qh["rows"]}
check("EH1 the enrollment-hold list holds a visit until its date (HOLD-ENROLLMENT-1127); past the date the visit's own rule applies again",
      Rh.get("9701") == "HOLD-ENROLLMENT-1127" and Rh.get("9702") == "HOLD-CROSSOVER-1127", Rh)
check("EH2 enrollment_holds reads the register shape", wq.enrollment_holds(os.devnull) == {})

# ------------------------------------------------------------------ SG. 12/5/2026: never a secondary claim the payer or AdvancedMD refuses
def ag_s(vid, sec, sent, paid, dos=D(90), payer="FLO02"):
    return dict(ag3(vid, sec, sent, paid), dos=dos, payer=payer, paid_by=payer)
qs = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    ag_s("9801", "VACCN", D(75), D(70)), ag_s("9802", "UHCMA", D(75), D(70)), ag_s("9803", "TRI05", D(75), D(30), dos=D(600)),
    ag_s("9804", "TRI05", D(420), D(400), dos=D(430)), ag_s("9805", "BCBS", D(40), D(20)), ag_s("9806", "BCBS", D(75), D(70)),
    ag_s("9807", "TRI05", D(75), D(70)), ag_s("9808", "VACCN", D(75), D(70), payer="UNI20")]}}, TODAY)
RS = {r["visitid"]: r for r in qs["rows"]}
check("SG1 the planner: VA or UHC Dual Complete behind Medicare -> the insurance look-up first (LOOKUP-SEC-VA-MA-1205, William 12/5/2026, answer 4); a primary payment over 12 months old -> "
      "HOLD-SEC-WINDOW-1205, but one dated 13+ months after the DOS (a re-posted remit) is billed (12/5 sweep: Humana paid such claims); Florida Blue behind Medicare "
      "waits for the crossover (61 days from Medicare's payment, then the Sunday claim status asks Florida Blue itself - never a direct claim); a Medigap without such a rule, and VA behind a plan that "
      "is not Medicare, are still billed",
      {k: (v["rule"], v.get("payer")) for k, v in RS.items()} == {
          "9801": ("LOOKUP-SEC-VA-MA-1205", "FLO02"), "9802": ("LOOKUP-SEC-VA-MA-1205", "FLO02"), "9803": ("BILL-SECONDARY-1015", "FLO02"), "9804": ("HOLD-SEC-WINDOW-1205", "FLO02"),
          "9805": ("WAIT-CROSSOVER-0921", "BCBS"), "9806": ("STATUS-SECONDARY-1205", "BCBS"), "9807": ("BILL-SECONDARY-1015", "FLO02"), "9808": ("BILL-SECONDARY-1015", "UNI20")}
      and "over 12 months" in RS["9804"].get("why", "") and "crossover" in RS["9805"].get("why", ""),
      {k: (v["rule"], v.get("payer"), v.get("why")) for k, v in RS.items()})
GOOD = {"date": D(60), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]}      # Medicare: paid 50 + CO45 30 + PR2 20 = the fee 100; the cost-share is 20
def sec_case(vid, sec, carn, pays=(GOOD,), insbal=20.0, dos=D(100), billdate=D(90), begin="", end=""):
    charge("7" + vid, vid, vid, dos=dos, billdate=billdate, insbal=insbal, pays=list(pays))
    PLANS[vid] = [("car1", "1", "", ""), (carn, "2", begin, end)]
    return qrow(vid, vid, "BILL-SECONDARY-1015", dos=dos, secondary=sec)
rows_s = [sec_case("9821", "UNI20", "car4", begin=D(50)), sec_case("9822", "VACCN", "car5"), sec_case("9823", "UHCMA", "car6"),
          sec_case("9824", "UNI20", "car4", pays=(GOOD, {"date": D(30), "amt": 0.0, "carrier": "UNI20", "reasons": [("PR27", 100.0)]})),
          sec_case("9825", "UNI20", "car4", pays=({"date": D(100), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]},), dos=D(600), billdate=D(590)),
          sec_case("9826", "UNI20", "car4", pays=({"date": D(400), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]},), dos=D(430), billdate=D(425)),
          sec_case("9827", "UNI20", "car4", pays=({"date": D(60), "amt": 50.0},)), sec_case("9828", "UNI20", "car4", insbal=50.0), sec_case("9829", "BCBS", "car2")]
CALLS.clear()
out = run(rows_s, "--live"); J = "\n".join(out)
want = {"9822": "VA is never a secondary to Medicare", "9823": "Medicare Advantage plan behind Original Medicare",
        "9826": "over 12 months old", "9827": "reason codes missing or not balancing",
        "9828": "the contractual write-off is missing", "9829": "Florida Blue takes Medicare's crossover"}
miss = [v for v, w in want.items() if not any(l.startswith("SKIP v%s BILL-SECONDARY-1015:" % v) and w in l for l in out)]
miss += [v for v, w in {"9821": "its plan is not in force on the DOS", "9824": "no coverage with it on this date (PR27"}.items()
         if not any(l.startswith("CASCADE v%s pat%s LOOKUP-DEAD-SECONDARY-1205 " % (v, v)) and w in l for l in out)]
check("SG2 the actor: no move and no rebill when the secondary's plan does not cover the DOS (start date), VA or an Advantage plan sits behind Medicare, the secondary "
      "already answered $0, the primary's payment is over 12 months old, a posting's reason codes do not balance (AdvancedMD refuses the claim), the balance "
      "is more than the primary's PR cost-share (an inflated line), or the secondary is Florida Blue behind Medicare (the crossover); a primary payment dated long "
      "after the DOS (a re-posted remit, 12/5 sweep) is billed; (12/5/2026, William's rule 3) the plan not in force and the PR-27 answer go to the insurance "
      "look-up - the PR-27 plan end-dated the day before its first no-coverage DOS",
      CALLS == [("enddate", "9824", "ins2", mdy(D(101))), ("move", "79825", "1,2", False, False), ("freq1", "9825", "2")] and not miss, (CALLS, miss, out))
DEDUCT = {"date": D(60), "amt": 0.0, "reasons": [("CO45", 30.0), ("PR1", 70.0)]}      # Medicare: $0 paid, the whole allowed 70 to the deductible
rows_d = [sec_case("9861", "UNI20", "car4", pays=(DEDUCT,), insbal=70.0), sec_case("9862", "BCBS", "car2", pays=(DEDUCT,), insbal=70.0),
          sec_case("9863", "UNI20", "car4", pays=({"date": D(60), "amt": 0.0, "reasons": [("CO50", 100.0)]},), insbal=100.0)]
CALLS.clear()
out = run(rows_d, "--live"); J = "\n".join(out)
check("SG3 a $0 Medicare answer is an answer: all to the deductible (PR-1) -> the Medigap is billed (its share is the PR line, not an 'inflated line'); Florida Blue "
      "behind it still waits for the crossover; a $0 denial with no patient share (CO only) -> no secondary claim",
      CALLS == [("move", "79861", "1,2", False, False), ("freq1", "9861", "2")]
      and any(l.startswith("SKIP v9862 BILL-SECONDARY-1015:") and "Florida Blue takes Medicare's crossover" in l for l in out)
      and any(l.startswith("SKIP v9863 BILL-SECONDARY-1015:") and "paid nothing and left no patient share" in l for l in out), (CALLS, out))
# RS - a $0 answer of the payer after the last bill is an answer, not silence; one before the last bill does not stop the resend
charge("79831", "9831", "9831", dos=D(130), billdate=D(100), pays=[{"date": D(50), "amt": 0.0, "reasons": [("PR1", 100.0)]}])
charge("79832", "9832", "9832", dos=D(130), billdate=D(40), pays=[{"date": D(60), "amt": 0.0, "reasons": [("CO16", 100.0)]}])
CALLS.clear()
out = run([qrow("9831", "9831", "RESEND-NOT-ON-FILE-1110", dos=D(130)), qrow("9832", "9832", "RESEND-NOT-ON-FILE-1110", dos=D(130))], "--live"); J = "\n".join(out)
check("RS1 a resend never goes when the payer posted a $0 answer after the last bill (a PR-1 deductible is an answer); an answer before the last bill does not stop it",
      "SKIP v9831 RESEND-NOT-ON-FILE-1110: FLO02 answered $0 after the last bill" in J and CALLS == [("freq1", "9832", "1")], (CALLS, out))
# RS2 - 12/5/2026 (the second review): an old remit - its check dated before the rebill - posted after it is no answer to the rebill (the ageing
#   engine dates a denial by the check); a $0 posting with no reasons (a zero post, a write-off line) is no answer either
charge("79833", "9833", "9833", dos=D(130), billdate=D(40), pays=[{"date": D(60), "createtime": D(20), "amt": 0.0, "reasons": [("CO16", 100.0)]}])
charge("79834", "9834", "9834", dos=D(130), billdate=D(40), pays=[{"date": D(20), "amt": 0.0, "reasons": []}])
CALLS.clear()
out = run([qrow("9833", "9833", "RESEND-NOT-ON-FILE-1110", dos=D(130)), qrow("9834", "9834", "RESEND-NOT-ON-FILE-1110", dos=D(130))], "--live"); J = "\n".join(out)
check("RS2 a remit dated before the last bill but posted after it, and a code-less $0 posting, do not stop the resend (the planner reads silence for both)",
      CALLS == [("freq1", "9833", "1"), ("freq1", "9834", "1")], (CALLS, out))
# SG4 - the cost-share charge by charge: Medicare paid one line and put the other wholly to the deductible - the Medigap is billed, not held as inflated
charge("79891", "9891", "9891", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD])
charge("79892", "9891", "9891", dos=D(100), billdate=D(90), insbal=70.0, pays=[DEDUCT])
PLANS["9891"] = [("car1", "1", "", ""), ("car4", "2", "", "")]; CALLS.clear()
out = run([qrow("9891", "9891", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")], "--live"); J = "\n".join(out)
check("SG4 a two-line visit - one line paid with a PR-2 coinsurance, the other all to the PR-1 deductible - owes both PR lines: the Medigap gets ONE claim",
      CALLS == [("move", "79891", "1,2", False, False), ("freq1", "9891", "2")], (CALLS, out))
# HS - a hospice GV re-send goes to Original Medicare only; a hospice denial from another plan goes to the insurance look-up
charge("79841", "9841", "9841", carrier="HUM01", dos=D(100), billdate=D(90)); CALLS.clear()
out = run([qrow("9841", "9841", "FIX-HOSPICE-0920", payer="HUM01", dos=D(100))], "--live"); J = "\n".join(out)
check("HS1 a hospice denial from a plan that is not Original Medicare is listed for the RULE C look-up - no GV re-send to it", not CALLS and "CASCADE v9841" in J and "not Original Medicare" in J, (CALLS, out))
charge("79842", "9842", "9842", carrier="UHCMA", dos=D(100), billdate=D(90)); PLANS["9842"] = [("car6", "1", "", ""), ("car1", "2", "", "")]; CALLS.clear()
out = run([qrow("9842", "9842", "FIX-HOSPICE-0920", payer="", dos=D(100))], "--live"); J = "\n".join(out)
check("HS2 (12/5/2026) a hospice row with no payer is judged by the carrier the visit is billed to: an Advantage plan -> the look-up, never a GV re-send to the first plan of the order",
      not CALLS and "CASCADE v9842" in J and "hospice denial from UHCMA" in J, (CALLS, out))
CALLS.clear()
out = run([qrow("9842", "9842", "FIX-HOSPICE-0920", payer="", dos=D(100))], "--live", "--reroute", "9842=2,1"); J = "\n".join(out)
check("HS3 --reroute finds a hospice row the actor lists for the look-up (its step stays HOSPICE_GV in the plan): ONE re-route with the given order",
      CALLS == [("reroute", "9842", "2,1", False)], (CALLS, out))
charge("79843", "9843", "9843", carrier="UNI20", dos=D(130), billdate=D(100)); CALLS.clear()
out = run([qrow("9843", "9843", "RESEND-SILENT-NOROUTE-1015", payer="UNI20", dos=D(130))], "--live", "--reroute", "9843=2,1"); J = "\n".join(out)
check("HS4 --reroute finds a resend the actor listed for the look-up (its plan read INACTIVE): ONE re-route with the given order, no resend",
      CALLS == [("reroute", "9843", "2,1", False)], (CALLS, out))
# HS5 - 12/5/2026: a hospice denial of a visit whose billable lines already went out with GV (the charge import puts GV on a hospice chart's visit lines at
#   entry since 12/5/2026, never on its reporting lines) is never sent again unchanged: William's card OWNER-HOSPICE-GV-1205, ONE card (a second start
#   makes none); a visit that went out without GV still gets GV and ONE frequency-1 rebill. The real working_denials_act.act, the save a stand-in
charge("79981", "9981", "9981", dos=D(100), billdate=D(90)); CH["79981"]["mods"] = "mcode713"
charge("79982", "9981", "9981", cpt="1123F", dos=D(100), billdate=D(90), insbal=0.0)
charge("79983", "9983", "9983", dos=D(100), billdate=D(90)); charge("79984", "9983", "9983", cpt="1123F", dos=D(100), billdate=D(90), insbal=0.0)
def _hs5_save(cid, insorder=None, dry=False, expect=None, **kw):      # the save lands the modifier on every live charge of the visit
    for c_ in CH.values():
        if c_["vid"] == CH[str(cid)]["vid"]: c_["mods"] = kw["add_mod"]
    return "saved"
_hs5 = (working_denials_act.act, working_denials_act.save_visit); working_denials_act.act = _WDA_ACT; working_denials_act.save_visit = _hs5_save; CALLS.clear()
out = run([qrow("9981", "9981", "FIX-HOSPICE-0920", dos=D(100)), qrow("9983", "9983", "FIX-HOSPICE-0920", dos=D(100))], "--live", "--board-file", "outbox/board_hs5.json", "--items-dir", "board")
out2 = run([qrow("9981", "9981", "FIX-HOSPICE-0920", dos=D(100))], "--live", "--board-file", "outbox/board_hs5b.json", "--items-dir", "board")
working_denials_act.act, working_denials_act.save_visit = _hs5; J = "\n".join(out)
ops5 = [o for o in json.load(open("outbox/board_hs5.json"))["ops"] if o["id"] in ("denial-9981-9981", "denial-9983-9983")] if os.path.exists("outbox/board_hs5.json") else []
check("HS5 (12/5/2026) a hospice denial of a visit that already went out with GV on its billable lines (not on its 1123F line) is William's card "
      "OWNER-HOSPICE-GV-1205 - nothing sent, ONE card, none on a second start; a visit without GV gets GV and ONE frequency-1 rebill",
      CALLS == [("freq1", "9983", "1")] and "CARD v9981" in J and "OWNER-HOSPICE-GV-1205" in J and "CARD v9983" not in J
      and [o["id"] for o in ops5] == ["denial-9981-9981"] and "already on William's turn" in "\n".join(out2) and not os.path.exists("outbox/board_hs5b.json"), (CALLS, out, out2))
# RV - 12/5/2026 (the second review): a resend to a SECONDARY meets the secondary guard - no direct claim to Florida Blue, VA or an Advantage plan
#   behind Original Medicare, whether Medicare paid money or put the line to the deductible; a Medigap behind Medicare is still re-sent, and a
#   wrong plan's $0 denial (CO only) does not make the re-routed plan a secondary
MPAID = dict(GOOD, carrier="FLO02"); MDED = dict(DEDUCT, carrier="FLO02")
def rv(vid, code, carn, pays=(MPAID,), insbal=20.0, rule="RESEND-NOT-ON-FILE-1110", plans=None):
    charge("7" + vid, vid, vid, carrier=code, dos=D(100), billdate=D(90), insbal=insbal, pays=list(pays))
    PLANS[vid] = plans or [("car1", "1", "", ""), (carn, "2", "", "")]
    return qrow(vid, vid, rule, payer=code, dos=D(100))
rows_v = [rv("9871", "BCBS", "car2"), rv("9872", "VACCN", "car5", rule="RESEND-SILENT-NOROUTE-1015"), rv("9873", "UHCMA", "car6"),
          rv("9874", "BCBS", "car2", pays=(MDED,), insbal=70.0), rv("9875", "TRI05", "car7"),
          rv("9876", "UNI20", "car4", pays=({"date": D(60), "amt": 0.0, "carrier": "BCBS", "reasons": [("CO109", 100.0)]},), insbal=100.0,
             plans=[("car4", "1", "", ""), ("car2", "2", "", "")])]
CALLS.clear()
out = run(rows_v, "--live"); J = "\n".join(out)
want = {"9871": "Florida Blue takes Medicare's crossover", "9872": "VA is never a secondary to Medicare", "9873": "Medicare Advantage plan behind Original Medicare",
        "9874": "Florida Blue takes Medicare's crossover"}
miss = [v for v, w in want.items() if not any(l.startswith("SKIP v%s RESEND-" % v) and "a secondary on this visit, would not stand" in l and w in l for l in out)]
check("RV1 a resend to a secondary behind Original Medicare that a payer refuses never goes (Florida Blue - also behind a deductible-only answer -, VA, an Advantage "
      "plan); a Medigap behind Medicare is re-sent to its own sequence; a plan re-routed after a wrong plan's CO-only $0 denial is re-sent as the primary",
      not miss and CALLS == [("freq1", "9875", "2"), ("freq1", "9876", "1")], (miss, CALLS, out))
# RP - the planner: a RESEND whose payer is the secondary meets the holds of BILL-SECONDARY ('not found', or silent past 61 days)
_rp = lambda vid, payer, sent=D(150), paid=D(120), dos=D(160): dict(ag(vid, vid, "CORRECT & RESEND", "secondary unanswered > 60 days -> check status, resend as original (verify the plan first)",
                                                                       payer=payer, sent=sent, paid_by="FLO02", dos=dos), paid_on=paid)
_nf = lambda vid, payer: ("%s|%s" % (vid, payer), {"vid": vid, "pid": vid, "payer": payer, "answer": "not found", "final": False, "sent": D(150), "dos": D(160)})
qv = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_rp("9881", "BCBS"), _rp("9882", "UHCMA"), _rp("9883", "HUMMA1"), _rp("9884", "VET01"), _rp("9885", "VACCN"),
                                                             _rp("9886", "HUM01"), _rp("9887", "TRI05", sent=D(420), paid=D(400), dos=D(430)), _rp("9888", "TRI05"),
                                                             _rp("9889", "UHCMA", paid=D(120)), dict(_rp("9890", "VACCN"), paid_by="GEO04")]},
               "ledger": dict([_nf("9881", "BCBS"), _nf("9882", "UHCMA"), _nf("9883", "HUMMA1"), _nf("9884", "VET01"), _nf("9886", "HUM01")])}, TODAY)
RV = {r["visitid"]: (r["rule"], r.get("was", "")) for r in qv["rows"]}
check("RP1 the planner: 'not found' or a long silence does not make a direct claim to Florida Blue (the crossover card), an Advantage plan (UHC Dual Complete, Humana "
      "Gold Plus) or VA (VET01, VACCN - also behind Georgia Medicare) behind Original Medicare stand - VA / an Advantage plan goes to the insurance look-up (William "
      "12/5/2026, answer 4) -, nor one past the secondary's window; a Medigap is still re-sent",
      RV == {"9881": ("OWNER-CROSSOVER-SILENT-0921", ""), "9882": ("LOOKUP-SEC-VA-MA-1205", "RESEND-NOT-ON-FILE-1110"), "9883": ("LOOKUP-SEC-VA-MA-1205", "RESEND-NOT-ON-FILE-1110"),
             "9884": ("LOOKUP-SEC-VA-MA-1205", "RESEND-NOT-ON-FILE-1110"), "9885": ("LOOKUP-SEC-VA-MA-1205", "RESEND-SILENT-NOROUTE-1015"), "9886": ("RESEND-NOT-ON-FILE-1110", ""),
             "9887": ("HOLD-SEC-WINDOW-1205", "RESEND-SILENT-NOROUTE-1015"), "9888": ("RESEND-SILENT-NOROUTE-1015", ""),
             "9889": ("STATUS-BY-NEED-1110", ""), "9890": ("LOOKUP-SEC-VA-MA-1205", "RESEND-SILENT-NOROUTE-1015")}, RV)
# ------------------------------------------------------------------ SW. 12/5/2026: the secondary sweep (what the old sends showed)
# AG - the ageing engine (both copies, loaded offline from sandbox copies): a $0 answer that puts the line to the deductible WITH its contractual
#   line (PR-1 + CO-45) settles the primary like a PR-only $0 - it fell to 'sent > 120, no adjudication' and the queue re-sent it to Medicare
import importlib.util as _iu
_agd = tempfile.mkdtemp(prefix="wq_ag_", dir=TMP)
def _ag_case(reasons, plans=("FLO02", "AET12"), amount="0.00"):
    r_ = {"carriercode": "FLO02", "insbalance": "70.00", "dateofservice": D(200), "visitid": "990001", "patientid": "9901", "totalvisitamount": "100.00"}
    ch_ = [{"visit": "990001", "void": "0", "proccode": "99309", "modcodes": "", "billdate": mdy(D(190)),
            "payments": [{"void": "0", "amount": amount, "carrier": "FLO02", "date": mdy(D(150)), "reasons": list(reasons)}]}]
    return r_, ch_, [{"code": c, "seq": str(i + 1), "begin": None, "end": None} for i, c in enumerate(plans)]
_agres = {}
for _agp in (os.path.join(ROOT, "tools", "button", "aging_refresh.py"), os.path.join(ROOT, "scripts", "helpers", "aging_refresh.py")):
    _src = open(_agp).read().replace("/home/claude/unbilled", _agd).replace("/home/claude/practices", os.path.join(_agd, "practices"))
    _cp = os.path.join(_agd, "ag_%d.py" % len(_agres)); open(_cp, "w").write(_src)
    _old_mods = {k_: sys.modules.get(k_) for k_ in ("amd", "txh", "era_post", "requests")}; _argv0 = sys.argv
    try:
        for k_ in _old_mods: sys.modules[k_] = types.ModuleType(k_)      # never used offline
        sys.argv = ["aging_refresh.py", "--offline", "none.json", "x", "--today", TODAY.isoformat()]
        _sp = _iu.spec_from_file_location("wq_ag_%d" % len(_agres), _cp); _ag = _iu.module_from_spec(_sp); _sp.loader.exec_module(_ag)
    finally:
        sys.argv = _argv0
        for k_, v_ in _old_mods.items():
            if v_ is None: sys.modules.pop(k_, None)
            else: sys.modules[k_] = v_
    _agres[os.path.relpath(_agp, ROOT)] = [_ag.decide(*_ag_case(rs, **kw), None) for rs, kw in (
        ([("PR1", "70.00"), ("CO45", "30.00")], {}),                          # a: the deductible remit, a Medigap on the chart
        ([("PR1", "70.00"), ("CO45", "30.00")], {"plans": ("FLO02",)}),      # b: the same, no secondary
        ([("CO50", "100.00")], {}),                                           # c: a non-covered denial
        ([("PR1", "70.00"), ("CO45", "20.00"), ("CO97", "10.00")], {}),      # d: a deductible line beside a bundling denial
        ([("CO45", "100.00")], {}))]                                          # e: contractual only (no patient share)
for _rel, (a_, b_, c_, d_, e_) in _agres.items():
    check("AG1 %s: a $0 'PR-1 + CO-45' answer settles the primary - the cost-share goes to the chart's secondary (or the write-off when there is none), dated by the "
          "answer; a CO-50 $0 stays a denial, a deductible line beside a CO-97 stays the CO-97 denial, a contractual-only $0 is not settled" % _rel,
          a_["rule"].startswith("primary paid - cost-share belongs to the live secondary") and a_["secondary"] == "AET12" and abs(a_["pr"] - 70.0) < 0.01 and a_["denied"] == D(150)
          and b_["rule"].startswith("primary paid, no secondary on the chart") and c_["carcs"] == "50" and not c_["rule"].startswith("primary paid")
          and d_["carcs"] == "97" and d_["rule"].startswith("bundled") and not e_["rule"].startswith("primary paid") and e_["carcs"] == "",
          [(x["rule"][:60], x["carcs"], x["pr"], x["secondary"]) for x in (a_, b_, c_, d_, e_)])
# RS3 - the actor: a payer that ADJUDICATED the visit with a $0 cost-share answer (PR-1/2/3) gets no resend, even when the visit was billed again
#   after that answer (the 10 Medicare resends behind 5/28/2026 deductible answers); a $0 PR-27 before the last bill is no such answer
charge("79835", "9835", "9835", dos=D(130), billdate=D(40), pays=[{"date": D(110), "amt": 0.0, "reasons": [("CO45", 30.0), ("PR1", 70.0)]}])
charge("79836", "9836", "9836", dos=D(130), billdate=D(40), pays=[{"date": D(110), "amt": 0.0, "reasons": [("PR27", 100.0)]}])
CALLS.clear()
out = run([qrow("9835", "9835", "RESEND-NOT-ON-FILE-1110", dos=D(130)), qrow("9836", "9836", "RESEND-NOT-ON-FILE-1110", dos=D(130))], "--live"); J = "\n".join(out)
check("RS3 no resend to a payer whose $0 answer put the line to the deductible (PR-1 + CO-45), even dated before the last bill - the claim is on file and decided; "
      "a $0 PR-27 before the last bill does not stop the resend",
      "SKIP v9835 RESEND-NOT-ON-FILE-1110: FLO02 adjudicated the visit with a $0 cost-share answer" in J and CALLS == [("freq1", "9836", "1")], (CALLS, out))
# SG5 - the actor: the secondary's own $0 posted BEFORE the primary's latest posting (billed early: a CO-185 when it was billed as the primary)
#   does not stop the secondary claim - Humana paid 9 such claims on one chart; a $0 the secondary posted after the primary's remit still does
OLDSEC = {"date": D(120), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO185", 100.0)]}
NEWSEC = {"date": D(30), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO185", 100.0)]}
rows_5 = [sec_case("9896", "UNI20", "car4", pays=(OLDSEC, GOOD)), sec_case("9897", "UNI20", "car4", pays=(GOOD, NEWSEC))]
CALLS.clear()
out = run(rows_5, "--live"); J = "\n".join(out)
check("SG5 a secondary's $0 answer older than the primary's remit is no answer to the secondary claim (it is billed: ONE move + ONE claim); a $0 posted after "
      "the primary's remit still decides (no claim)",
      CALLS == [("move", "79896", "1,2", False, False), ("freq1", "9896", "2")]
      and any(l.startswith("SKIP v9897 BILL-SECONDARY-1015:") and "already answered $0" in l for l in out), (CALLS, out))
# SG6 - the actor: a COVERAGE answer from the secondary (PR-27 'coverage terminated') stops the claim even when it came BEFORE the primary's
#   remit (chart 44997, 12/5/2026: UNI20 said PR-27 on 9/4, Medicare paid 9/9), and even when the visit was billed again after it (a resend to
#   Medicare); a non-coverage $0 of that age (CO-185, SG5) does not
OLD27 = {"date": D(120), "amt": 0.0, "carrier": "UNI20", "reasons": [("PR27", 100.0)]}
OLD185 = {"date": D(120), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO185", 100.0)]}
rows_6 = [sec_case("9898", "UNI20", "car4", pays=(OLD27, GOOD), billdate=D(130)), sec_case("9899", "UNI20", "car4", pays=(OLD27, GOOD), billdate=D(100)),
          sec_case("9895", "UNI20", "car4", pays=(OLD185, GOOD), billdate=D(100))]
CALLS.clear()
out = run(rows_6, "--live"); J = "\n".join(out)
check("SG6 a secondary's PR-27 answer older than the primary's remit still stops the secondary claim (the member had no coverage with it on the DOS), also when "
      "the visit was billed again after that answer - the plan is end-dated and the visit goes to the look-up (rule 3); an old CO-185 of the same date does not (ONE move + ONE claim)",
      CALLS == [("enddate", "9898", "ins2", mdy(D(101))), ("enddate", "9899", "ins2", mdy(D(101))), ("move", "79895", "1,2", False, False), ("freq1", "9895", "2")]
      and all(any(l.startswith("CASCADE v%s pat%s LOOKUP-DEAD-SECONDARY-1205 " % (x, x)) and "no coverage with it on this date (PR27" in l for l in out) for x in ("9898", "9899")),
      (CALLS, [l[:160] for l in out if "v989" in l]))
# SG7 - the actor: the secondary's coverage answer on ANOTHER visit of the chart - PR-27 / PR-200 for an earlier DOS (coverage ended), PR-26
#   for a later one (not begun) - stops the claim, unless the plan paid a line dated past that answer's DOS (coverage resumed)
def sec_on(vid, pid, dos, pays=(GOOD,)):
    charge("7" + vid, pid, vid, dos=dos, billdate=D(90), insbal=20.0, pays=list(pays))
    PLANS[pid] = [("car1", "1", "", ""), ("car4", "2", "", "")]
    return qrow(vid, pid, "BILL-SECONDARY-1015", dos=dos, secondary="UNI20")
def other(vid, pid, dos, reasons, amt=0.0):
    charge("7" + vid, pid, vid, dos=dos, billdate=D(290), insbal=0.0, pays=[{"date": D(150), "amt": amt, "carrier": "UNI20", "reasons": list(reasons)}])
other("9901", "9900", D(300), [("PR27", 100.0)]);  rows_7 = [sec_on("9902", "9900", D(200))]                 # ended before this DOS -> held
other("9904", "9903", D(100), [("PR27", 100.0)]);  rows_7 += [sec_on("9905", "9903", D(200))]                # ended AFTER this DOS -> billed
other("9907", "9906", D(300), [("PR200", 100.0)]); other("9908", "9906", D(250), [("CO45", 30.0)], amt=70.0)
rows_7 += [sec_on("9909", "9906", D(200))]                                                                       # lapse, then paid since -> billed
other("9911", "9910", D(100), [("PR26", 100.0)]);  rows_7 += [sec_on("9912", "9910", D(200))]                # not begun by a later DOS -> held
CALLS.clear()
out = run(rows_7, "--live"); J = "\n".join(out)
check("SG7 the secondary's coverage answer on another visit of the chart stops the claim - coverage ended (PR-27) on an earlier DOS, or not begun (PR-26) on a "
      "later one; an ending dated after this DOS, or a lapse (PR-200) the plan has paid past, does not",
      CALLS == [("enddate", "9900", "ins2", mdy(D(301))), ("move", "79905", "1,2", False, False), ("freq1", "9905", "2"), ("move", "79909", "1,2", False, False), ("freq1", "9909", "2")]
      and any(l.startswith("CASCADE v9902 pat9900 LOOKUP-DEAD-SECONDARY-1205 ") and "coverage had ended (PR27 on visit 9901" in l and "end-dated" in l for l in out)
      and any(l.startswith("CASCADE v9912 pat9910 LOOKUP-DEAD-SECONDARY-1205 ") and "coverage had not begun (PR26 on visit 9911" in l and "not end-dated" in l for l in out), (CALLS, out))
# TS - the planner: VA and an Advantage plan are not a second live secondary behind Original Medicare; VA / an Advantage plan billed after
#   Medicare's payment is HELD, never a 'silent crossover' card
qt = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    ag3("9911", "TRI05 VACCN", D(75), D(70)), ag3("9912", "AAR01 UHCMA", D(75), D(70)), ag3("9913", "UHCMA VACCN", D(75), D(70)),
    ag3("9914", "AAR01 TRI05", D(75), D(70)), dict(ag3("9915", "TRI05 VACCN", D(75), D(70)), payer="UNI20", paid_by="UNI20"),
    ag3("9916", "VACCN", D(65), D(70)), ag3("9917", "UHCMA", D(65), D(70)), ag3("9918", "BCBS", D(65), D(70))]}}, TODAY)
RT = {r["visitid"]: (r["rule"], r.get("secondary")) for r in qt["rows"]}
check("TS1 two secondaries behind Medicare: VA / an Advantage plan is dropped and the other is billed (TRI05, AAR01); both VA and Advantage -> the insurance look-up (answer 4); two real "
      "secondaries -> the insurance look-up (William 12/5/2026, rule 4); behind a commercial primary VA is not dropped",
      RT.get("9911") == ("BILL-SECONDARY-1015", "TRI05") and RT.get("9912") == ("BILL-SECONDARY-1015", "AAR01") and RT.get("9913") == ("LOOKUP-SEC-VA-MA-1205", "UHCMA")
      and RT.get("9914") == ("LOOKUP-TWO-SECONDARIES-1205", "AAR01 TRI05") and RT.get("9915") == ("LOOKUP-TWO-SECONDARIES-1205", "TRI05 VACCN"), RT)
check("TS2 VA / an Advantage plan billed on/after Medicare's payment goes to the insurance look-up (no crossover reaches it - William 12/5/2026, answer 4), never "
      "OWNER-CROSSOVER-SILENT; Florida Blue silent 65 days since it got the claim is asked by the Sunday claim status (STATUS-SECONDARY-1205, answer 3)",
      RT.get("9916") == ("LOOKUP-SEC-VA-MA-1205", "VACCN") and RT.get("9917") == ("LOOKUP-SEC-VA-MA-1205", "UHCMA") and RT.get("9918") == ("STATUS-SECONDARY-1205", "BCBS"), RT)
check("TS3 the planner's version is 2026-12-05.5 and the re-post constant is gone", wq.WORK_QUEUE_VERSION == "2026-12-05.5" and not hasattr(wq, "REPOST_DAYS"))
# LK - William 12/5/2026, rules 3 and 4: a dead secondary is END-DATED and its visits go to the insurance look-up; two secondaries -> the look-up
#   picks, Medicaid plans always last. The planner reads the ENDDATE marker so a visit after the end date never reaches a cost-share write-off
dd = lambda n: TODAY - datetime.timedelta(days=n)
MK = [{"at": D(1) + "T00:00:00Z", "stamp": "x", "visit": "9951", "pid": "9951", "action": "ENDDATE", "rule": "LOOKUP-DEAD-SECONDARY-1205", "code": "UNI20",
       "enddate": mdy(D(400)), "first_dos": mdy(D(399)), "dollars": 0, "result": "end-dated", "ok": True, "live": True},
      {"at": D(1) + "T00:00:00Z", "stamp": "x", "visit": "9960", "pid": "9960", "action": "ENDDATE", "rule": "LOOKUP-DEAD-SECONDARY-1205", "code": "UNI20",
       "enddate": mdy(D(400)), "first_dos": mdy(D(399)), "dollars": 0, "result": "did not go through", "ok": False, "live": True}]
EM = wq.ended_markers(MK); LA = wq.last_actions(MK)
check("LK1 the ENDDATE marker: only a line that went through counts; it is not an action on the visit (no 30-day wait) and recovers nothing",
      set(EM) == {"9951"} and EM["9951"][0]["end"] == dd(400) and EM["9951"][0]["code"] == "UNI20" and LA["9951"]["acted"] is None and not wq.worked_visits(MK), (EM, LA))
NOSEC = "primary paid, no secondary on the chart -> WOCLTREQ cost-share (10/13 rule: nothing stays on the patient)"
LIVESEC = "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill"
def ag_paid(vid, rec, rule, dos, paid_on, secondary="", sent=D(90)):
    return dict(ag(vid, "9951", rec, rule, dos=dos, secondary=secondary, sent=sent, paid_by="FLO02"), paid_on=paid_on)
ql = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    ag_paid("9951", "WRITE OFF", NOSEC, D(380), D(80)), ag_paid("9952", "WRITE OFF", NOSEC, D(200), D(80)),
    ag_paid("9953", "WRITE OFF", "primary paid > 12 months ago, the secondary's window is closed -> WOCLTREQ", D(600), D(500)),
    ag_paid("9954", "WRITE OFF", NOSEC, D(450), D(80)), ag_paid("9955", "CORRECT & RESEND", LIVESEC, D(200), D(80), secondary="TRI05"),
    ag_paid("9956", "CORRECT & RESEND", LIVESEC, D(200), D(80), secondary="UNI20"),
    dict(ag("9957", "9957", "CORRECT & RESEND", LIVESEC, dos=D(200), secondary="AAR01 TRI05", sent=D(90), paid_by="FLO02"), paid_on=D(80)),
    dict(ag("9958", "9958", "CORRECT & RESEND", LIVESEC, dos=D(200), secondary="AAR01 TRI05", sent=D(90), paid_by="FLO02"), paid_on=D(80))]},
    "ended": EM, "acted": dict(LA, **{"9958": {"acted": None, "card": {"OWNER-LOOKUP-NONE-1205": TODAY}, "tries": 0},
                                      "9957": {"acted": None, "card": {"OWNER-TWO-SECONDARIES": dd(3)}, "tries": 0}})}, TODAY)
RL = {r["visitid"]: r for r in ql["rows"]}
got = {k: RL.get(k, {}).get("rule") for k in ("9951", "9952", "9953", "9954", "9955", "9956", "9957", "9958")}
check("LK2 the planner: a visit after a marked end date whose primary paid under 12 months ago goes to the look-up - past 12 months from the DOS "
      "(never WO-OLD-1102 or OWNER-PAST-12M) and inside them (never WAIT-COSTSHARE-12M), also when the ageing file still names the dead plan; the "
      "secondary's window closed, a DOS before the end date, or another live secondary -> the old rules",
      got == {"9951": "LOOKUP-DEAD-SECONDARY-1205", "9952": "LOOKUP-DEAD-SECONDARY-1205", "9953": "WO-OLD-1102", "9954": "WO-OLD-1102", "9955": "BILL-SECONDARY-1015",
              "9956": "LOOKUP-DEAD-SECONDARY-1205", "9957": "LOOKUP-TWO-SECONDARIES-1205", "9958": "HOLD-OPEN-CARD"}
      and RL["9951"]["step"] == "CASCADE" and RL["9951"]["turn"] == "run" and RL["9951"].get("secondary") == "UNI20" and "--reroute" in RL["9951"].get("why", ""), got)
check("LK3 two secondaries: the look-up picks even where an old 'which secondary' card is up; once the look-up found nothing (its card), the look-up is not bought again",
      got["9957"] == "LOOKUP-TWO-SECONDARIES-1205" and got["9958"] == "HOLD-OPEN-CARD" and RL["9958"].get("was") == "LOOKUP-TWO-SECONDARIES-1205", (RL.get("9957"), RL.get("9958")))
# the actor: the end-date once per chart, never when the plan paid a later date or on a 177, never in a dry start
PR27 = lambda n: {"date": D(n), "amt": 0.0, "carrier": "UNI20", "reasons": [("PR27", 100.0)]}
charge("79931", "9931", "9931", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
charge("79932", "9931", "9932", dos=D(150), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
PLANS["9931"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9931", "9931", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20"), qrow("9932", "9931", "BILL-SECONDARY-1015", dos=D(150), secondary="UNI20")], "--live"); J = "\n".join(out)
regl = [json.loads(l) for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl") if '"ENDDATE"' in l and '"9931"' in l]
check("LK4 the actor: a secondary's PR-27 answers end-date its plan ONCE per chart - the day before the first no-coverage DOS - and each visit goes to the look-up; "
      "the ENDDATE line carries the carrier, the end date and the first DOS",
      CALLS == [("enddate", "9931", "ins2", mdy(D(151)))] and "CASCADE v9931 pat9931 LOOKUP-DEAD-SECONDARY-1205" in J and "CASCADE v9932 pat9931 LOOKUP-DEAD-SECONDARY-1205" in J
      and len(regl) == 1 and regl[0]["code"] == "UNI20" and regl[0]["enddate"] == mdy(D(151)) and regl[0]["first_dos"] == mdy(D(150)) and regl[0]["ok"], (CALLS, regl, out))
charge("79941", "9941", "9941", dos=D(200), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
charge("79942", "9941", "9942", dos=D(100), billdate=D(90), insbal=0.0, pays=[{"date": D(70), "amt": 40.0, "carrier": "UNI20", "reasons": [("CO45", 60.0)]}])
PLANS["9941"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79943", "9943", "9943", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD, {"date": D(30), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO177", 100.0)]}])
PLANS["9943"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9941", "9941", "BILL-SECONDARY-1015", dos=D(200), secondary="UNI20"), qrow("9943", "9943", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")], "--live"); J = "\n".join(out)
check("LK5 no end-date when the plan paid a later DOS (the coverage went on) or the answer is 177 'not eligible' - the visit still goes to the look-up",
      not CALLS and all(any(l.startswith("CASCADE v%s " % x) and "not end-dated" in l for l in out) for x in ("9941", "9943")), (CALLS, out))
charge("79944", "9944", "9944", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
PLANS["9944"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9944", "9944", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")]); J = "\n".join(out)
check("LK6 a dry start writes no end-date (no AdvancedMD call; the line goes to the dry register only)",
      not CALLS and "ENDDATE UNI20" in J and "[DRY]" in J and PLANS["9944"][1][3] == ""
      and any('"ENDDATE"' in l and '"9944"' in l for l in open("registers/work_queue_act_2026-11-26T0900Z_dry.jsonl"))
      and not any('"ENDDATE"' in l and '"9944"' in l for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl")), (CALLS, out))
# --reroute behind a paid Medicare: the look-up's plan is billed as the secondary through every guard, in exactly the order given, Medicaid last
def rr_case(vid, plans):
    charge("7" + vid, vid, vid, dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD]); PLANS[vid] = plans
DEADU = ("car4", "2", "", D(200))
rr_case("9961", [("car1", "1", "", ""), DEADU, ("car7", "3", "", "")]); rr_case("9962", [("car1", "1", "", ""), DEADU, ("car2", "3", "", "")])
rr_case("9963", [("car1", "1", "", ""), DEADU, ("car7", "3", "", "")]); rr_case("9964", [("car1", "1", "", ""), ("car8", "2", "", ""), ("car7", "3", "", "")])
CALLS.clear()
out = run([qrow("9961", "9961", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20"), qrow("9962", "9962", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20"),
           qrow("9963", "9963", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20"), qrow("9964", "9964", "LOOKUP-TWO-SECONDARIES-1205", dos=D(100), secondary="MCAD TRI05")],
          "--live", "--reroute", "9961=1,3", "--reroute", "9962=1,3", "--reroute", "9963=3,1", "--reroute", "9964=1,2,3"); J = "\n".join(out)
check("LK7 --reroute <visit>=1,3 behind a paid Medicare bills seq 3 as the secondary (the order set to 1,3 with no rebill, then ONE frequency-1 claim) through "
      "every guard of a secondary claim (Florida Blue at seq 3: refused - the crossover); an order with an unpaid plan ahead of the payer that paid is refused; "
      "a SECONDARY row the actor listed is taken by the --reroute pass; a Medicaid plan ahead of another plan goes last (1,3,2)",
      CALLS == [("move", "79961", "1,3", False, False), ("freq1", "9961", "3"), ("move", "79964", "1,3,2", False, False), ("freq1", "9964", "3")]
      and any(l.startswith("SKIP v9962 ") and "Florida Blue takes Medicare's crossover" in l for l in out)
      and any(l.startswith("REFUSED v9963 ") and "ahead of a plan that paid" in l for l in out) and "sent as 1,3,2" in J, (CALLS, out))
CALLS.clear()
out = run([qrow("9965", "9965", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20", ended=D(200)), qrow("9966", "9966", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")],
          "--live", "--no-plan", "9965,9966"); J = "\n".join(out)
NEED = {c["visit"]: c["need"] for c in json.load(open("outbox/work_queue_cards_2026-11-26T0900Z.json"))["cards"]}
check("LK8 --no-plan on a look-up row (and on a SECONDARY row the actor listed) is William's INSURANCE LOOK-UP card asking for the member id or the face sheet - "
      "nothing sent", not CALLS and "CARD v9965 pat9965 OWNER-LOOKUP-NONE-1205" in J and "CARD v9966 pat9966 OWNER-LOOKUP-NONE-1205" in J
      and all("member id or the face sheet" in NEED.get(x, "") for x in ("9965", "9966")) and "UNI20 said no coverage, end-dated" in NEED.get("9965", ""), (CALLS, NEED, out))
charge("79971", "9971", "9971", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD]); charge("79972", "9971", "9972", dos=D(110), billdate=D(90), insbal=20.0, pays=[GOOD])
CALLS.clear()
out = run([qrow("9971", "9971", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20"), qrow("9972", "9971", "LOOKUP-DEAD-SECONDARY-1205", dos=D(110), secondary="UNI20")],
          "--live", "--no-plan", "9971,9972"); J = "\n".join(out)
CL = [{"at": D(0) + "T01:00:00Z", "visit": "9971", "pid": "9971", "action": "CARD", "rule": "OWNER-LOOKUP-NONE-1205", "ok": True, "live": True}]
qc = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [dict(ag("9973", "9971", "WRITE OFF", NOSEC, dos=D(120), paid_by="FLO02"), paid_on=D(80))]},
               "ended": {"9971": [{"code": "UNI20", "end": dd(400), "first": dd(399), "at": TODAY}]}, "lookup_cards": wq.lookup_card_charts(CL)}, TODAY)
check("LK9 ONE insurance look-up card per chart: a second visit of the chart named in --no-plan waits on the same card, and the planner holds the chart's "
      "look-up rows while the card is up (no look-up bought again)",
      not CALLS and "CARD v9971 pat9971 OWNER-LOOKUP-NONE-1205" in J and any(l.startswith("SKIP v9972 ") and "one card per chart" in l for l in out)
      and [r["rule"] for r in qc["rows"]] == ["HOLD-OPEN-CARD"], (out, qc["rows"]))
# BC - the newest board file by its stamp's digits, whichever spelling the name uses
bdir = tempfile.mkdtemp(prefix="bc_", dir=TMP)
json.dump({"rows": [{"charts": ["111"]}]}, open(os.path.join(bdir, "board_turn_20261203T0040Z.json"), "w"))
json.dump({"rows": [{"charts": ["222"]}]}, open(os.path.join(bdir, "board_turn_2026-12-05T0039Z.json"), "w"))
check("BC1 board_charts reads the newest board file by its stamp (12/05 over 12/03, whichever spelling)", wq.board_charts([bdir]) == ({"222"}, "board_turn_2026-12-05T0039Z.json"), wq.board_charts([bdir]))
# WD - working_denials_act reads the visit back before the claim goes out: GV on every live charge, no charge dropped
_saved = (working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges)
_mods = {"m": "", "after": ""}      # the charge's modifiers before the save, and what the save leaves on it
working_denials_act.charge_state = lambda pid, vid: [{"cid": "charge1", "pays": 0, "wos": [], "insbal": 100.0, "patbal": 0.0, "cpt": "99309"}]
working_denials_act.save_visit = lambda cid, insorder=None, dry=False, **kw: (_mods.update(m=_mods["after"]), "saved: 1 live charges (was 1)")[1]
resave.visit_charges = lambda cid: (ET.fromstring('<visit id="vst1"/>'), ET.fromstring('<patient id="pat1"/>'), [ET.fromstring('<charge id="charge1" modcodes="%s"/>' % _mods["m"])])
CALLS.clear()
item = {"who": "t", "pid": "1", "vid": "9851", "cid": "1", "seq": "1", "fix": "hospice"}
_mods.update(m="", after=""); r_bad = _WDA_ACT(item, False); n_bad = len(CALLS)      # the save did not put GV on
_mods.update(m="", after="mcode713"); r_good = _WDA_ACT(item, False)                    # it did
working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges = _saved
check("WD1 the hospice re-send is read back before it goes: GV missing on a live charge -> VERIFY-FAILED and no rebill; GV on every charge -> ONE frequency-1 rebill",
      str(r_bad).startswith("VERIFY-FAILED") and n_bad == 0 and CALLS == [("freq1", "9851", "1")] and str(r_good).endswith("-> 204"), (r_bad, r_good, CALLS))
# WD2-WD5 - 12/5/2026 (the second review): nothing is saved unless the read holds every live charge of the tx history, and nothing is rebilled
#   unless the save landed whole (charge count, the dx change, the insurance order)
_saved = (working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges)
_vc = {"n": 1, "note": "", "dx": "dcode1 dcode2", "order": "1"}
def _vc_read(cid):
    resave.READ_NOTE = _vc["note"]
    return (ET.fromstring('<visit id="vst1" insorder="%s"/>' % _vc["order"]), ET.fromstring('<patient id="pat1"/>'),
            [ET.fromstring('<charge id="charge%d" modcodes="" diagcodes="%s"/>' % (i, _vc["dx"])) for i in range(_vc["n"])])
_st2 = [{"cid": "charge0", "pays": 0, "wos": [], "insbal": 100.0, "patbal": 0.0, "cpt": "99309", "fee": "100.00"},
        {"cid": "charge1", "pays": 0, "wos": [], "insbal": 100.0, "patbal": 0.0, "cpt": "99489", "fee": "50.00"},
        {"cid": "charge9", "pays": 0, "wos": [], "insbal": 0.0, "patbal": 0.0, "cpt": "99309", "fee": "-100.00"}]      # a reversal line: not a live charge to echo
working_denials_act.charge_state = lambda pid, vid: list(_st2)
resave.visit_charges = _vc_read
item2 = {"who": "t", "pid": "1", "vid": "9852", "cid": "1", "seq": "1", "fix": "order", "insorder": "2,1"}
CALLS.clear(); res2 = []
for n, note in ((1, ""), (0, ""), (2, "gettxhistory page 2 for visit vst1 of chart pat1 answered a Fault")):      # short, empty, a READ_NOTE
    _vc.update(n=n, note=note); res2.append(_WDA_ACT(item2, False))
_vc.update(n=2, note="")
check("WD2 a short read is refused BEFORE the save (one of two live charges, none, or a READ_NOTE) - nothing saved, nothing rebilled; a reversal line is not counted",
      all(str(r).startswith("REFUSED") for r in res2) and not CALLS and "1 live charge(s) read, 2 live in the tx history" in res2[0] and "not all read" in res2[2], (res2, CALLS))
working_denials_act.save_visit = lambda cid, insorder=None, dry=False, **kw: "saved"
_vc.update(n=1); r3 = _WDA_ACT(item2, False)
check("WD3 a save that leaves a charge out (1 live after, 2 in the tx history) is not rebilled", str(r3).startswith("VERIFY-FAILED") and "1 live charge(s) after the save, 2" in r3 and not CALLS, (r3, CALLS))
_vc.update(n=2, order="1,2"); r4 = _WDA_ACT(item2, False); n4 = len(CALLS)
_vc.update(order="2, 1"); r4b = _WDA_ACT(item2, False)
check("WD4 an order fix whose insurance order did not land is not rebilled; once it reads back (spacing aside) ONE frequency-1 rebill",
      str(r4).startswith("VERIFY-FAILED") and "insurance order is 1,2" in r4 and n4 == 0 and CALLS == [("freq1", "9852", "1")], (r4, r4b, CALLS))
item5 = {"who": "t", "pid": "1", "vid": "9853", "cid": "1", "seq": "1", "fix": "dx", "dx_map": {"dcode1": "dcode7"}, "dx_last": "dcode2"}
CALLS.clear(); _vc.update(order="1", dx="dcode1 dcode2"); r5 = _WDA_ACT(item5, False)
_vc.update(dx="dcode2 dcode7"); r5b = _WDA_ACT(item5, False); n5 = len(CALLS)
_vc.update(dx="dcode7 dcode2"); r5c = _WDA_ACT(item5, False)
working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges = _saved; resave.READ_NOTE = ""
check("WD5 a dx fix that did not land (the old code still there, or the code to move last not last) is not rebilled; the corrected claim gets ONE rebill",
      "dcode1 is still on a live charge" in str(r5) and "dcode2 is not last" in str(r5b) and n5 == 0 and CALLS == [("freq1", "9853", "1")], (r5, r5b, r5c, CALLS))
# WD6 - 12/5/2026: a hospice re-send whose BILLABLE lines all carry GV already (GV at entry since 12/5/2026 leaves 1123F / M0004 without it) would go out
#   unchanged: GV-ALREADY - no write-off voided, nothing saved, nothing rebilled. GV only on a reporting line, or on no line: GV and ONE rebill as before
_saved = (working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges, void_tx.void_writeoff)
_g6 = {}; DONE6 = []
working_denials_act.charge_state = lambda pid, vid: [{"cid": "charge1", "pays": 0, "wos": [("wo1", "WOINS", "100.00")], "insbal": 0.0, "patbal": 0.0, "cpt": "99309", "fee": "100.00"},
                                                     {"cid": "charge2", "pays": 0, "wos": [], "insbal": 0.0, "patbal": 0.0, "cpt": "1123F", "fee": "0.00"},
                                                     {"cid": "charge3", "pays": 0, "wos": [], "insbal": 0.0, "patbal": 0.0, "cpt": "M0004", "fee": "0.01"}]
def _g6_read(cid):
    resave.READ_NOTE = ""
    return (ET.fromstring('<visit id="vst1" insorder="1"/>'), ET.fromstring('<patient id="pat1"/>'),
            [ET.fromstring('<charge id="charge%d" modcodes="%s"/>' % (i, _g6.get(i, ""))) for i in (1, 2, 3)])
resave.visit_charges = _g6_read
working_denials_act.save_visit = lambda cid, insorder=None, dry=False, **kw: (DONE6.append(("save", kw.get("add_mod"))), _g6.update({1: GV_, 2: GV_, 3: GV_}), "saved")[2]
void_tx.void_writeoff = lambda pid, cid, woid: (DONE6.append(("void", cid, woid)), (True, "voided"))[1]
GV_ = "mcode713"; item6 = {"who": "t", "pid": "1", "vid": "9856", "cid": "1", "seq": "1", "fix": "hospice"}; res6 = []
for m6 in ({1: GV_}, {1: "mcode25 " + GV_}, {1: GV_, 2: GV_, 3: GV_}, {2: GV_, 3: GV_}, {}):      # billable only, among others, every line; reporting lines only; none
    _g6.clear(); _g6.update(m6); del DONE6[:]; CALLS.clear()
    res6.append((str(_WDA_ACT(item6, False)), list(DONE6), list(CALLS)))
working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges, void_tx.void_writeoff = _saved; resave.READ_NOTE = ""
_sent6 = ([("void", "charge1", "wo1"), ("save", GV_)], [("freq1", "9856", "1")])
check("WD6 (12/5/2026) GV already on every billable line (alone, among other modifiers, or on every line) -> GV-ALREADY: no write-off voided, nothing saved or "
      "rebilled; GV only on the reporting lines, or nowhere -> GV on, ONE frequency-1 rebill",
      all(r_.startswith("GV-ALREADY") and not d_ and not c_ for r_, d_, c_ in res6[:3]) and all(r_.endswith("-> 204") and (d_, c_) == _sent6 for r_, d_, c_ in res6[3:]), res6)

# ------------------------------------------------------------------ XS. William 12/5/2026 (answer 3): the Sunday claim status asks the SECONDARY of a crossover
import ast as _ast, cs_rules as _csr
_c2s = next(_ast.literal_eval(n.value) for n in _ast.parse(open(os.path.join(ROOT, "scripts", "helpers", "precheck.py")).read()).body
            if isinstance(n, _ast.Assign) and any(getattr(t, "id", "") == "CAR2STEDI" for t in n.targets))
_routable = {c for c in set(_c2s) | set(_csr.CS_ROUTE_EXTRA) if _csr.route(c, _c2s)[0]}
check("XS1 the secondaries the planner sends to the Sunday claim status (CS_SECONDARY_ROUTE) are exactly the payers cs_rules.route can ask (precheck.CAR2STEDI "
      "less CS_OFF / CS_NO_ROUTE, plus CS_ROUTE_EXTRA); NO_CS_ROUTE is CS_NO_ROUTE + CS_OFF",
      set(wq.CS_SECONDARY_ROUTE) == _routable and wq.NO_CS_ROUTE == set(_csr.CS_NO_ROUTE) | set(_csr.CS_OFF), (sorted(set(wq.CS_SECONDARY_ROUTE) ^ _routable), wq.NO_CS_ROUTE))
xr = [ag3("9511", "UNI20", D(70), D(75)), dict(ag3("9512", "BCBS", D(80), D(70)), carcs="CO45", denied=D(70)), ag3("9513", "AAR01", D(70), D(75)),
      ag3("9514", "TRI05", D(70), D(75)), ag3("9515", "VACCN", D(70), D(75)), ag3("9516", "UHCMA", D(70), D(75)), ag3("9517", "UNI20", D(80), D(75)),
      ag3("9518", "UNI20", D(380), D(390)), dict(ag3("9519", "UNI20", D(70), D(75)), carcs="CO22", denied=D(20)), ag3("9520", "UNI20", D(40), D(45))]
XR = {r["visitid"]: r for r in wq.crossover_status_rows(xr, TODAY)}
x1 = XR.get("9511") or {}
check("XS2 the claim status's crossover rows: billed on/after Medicare's payment (UNI20) or Florida Blue behind Medicare (its crossover, from Medicare's payment) - "
      "the SECONDARY as the payer, sent and paid_on the day it got the claim, 'crossover' the primary, no 'primary paid' rule, old denial codes blanked; never "
      "a payer with no claim-status route (AARP, TRICARE For Life), VA / an Advantage plan behind Medicare, a claim billed before the primary paid, or one a "
      "year old; cs_rules asks it at 60 days (70 days silent: due; 40 days: not yet) under the key visit|secondary",
      set(XR) == {"9511", "9512", "9519", "9520"} and x1.get("payer") == "UNI20" and x1.get("sent") == D(70) and x1.get("paid_on") == D(70) and x1.get("crossover") == "FLO02"
      and x1.get("paid_by") == "FLO02" and not str(x1.get("rule")).startswith("primary paid") and XR["9512"]["sent"] == D(70) and XR["9512"]["carcs"] == "" and XR["9519"]["carcs"] == "CO22"
      and _csr.key(x1) == "9511|UNI20" and _csr.posted(x1) == ("", None) and _csr.need(x1, TODAY)[0] and not _csr.need(XR["9520"], TODAY)[0]
      and not _csr.need(XR["9519"], TODAY)[0], (sorted(XR), x1, _csr.need(x1, TODAY), _csr.need(XR["9520"], TODAY)))
def _xl(vid, sec, ans, final=False, sent=D(70), **kw):
    return ("%s|%s" % (vid, sec), dict({"vid": vid, "pid": vid, "payer": sec, "answer": ans, "final": final, "sent": sent, "dos": D(90), "asked": D(3)}, **kw))
xa = [ag3(v, s, D(70), D(75)) for v, s in (("9521", "UNI20"), ("9522", "UNI20"), ("9523", "UNI20"), ("9524", "BCBS"), ("9525", "UNI20"), ("9526", "UNI20"),
                                           ("9528", "MCAD"), ("9529", "UNI20"), ("9530", "UNI20"), ("9531", "UNI20"), ("9532", "UNI20"))]
xa += [dict(ag3("9527", "UNI20", D(380), D(400)), dos=D(410)), ag3("9533", "UNI20", D(40), D(45)),
       ag("9534", "9534", "CORRECT & RESEND", "sent 61-90 days ago, no answer -> claim-status check; no record at the payer = resend as original", sent=D(70))]
xled = dict([_xl("9521", "UNI20", "paid", True), _xl("9522", "UNI20", "not eligible"), _xl("9523", "UNI20", "not found"), _xl("9524", "BCBS", "not found"),
             _xl("9525", "UNI20", "not found", history=[[D(80), "not found"], [D(3), "not found"]]), _xl("9526", "UNI20", "not found"),
             _xl("9527", "UNI20", "not found", sent=D(380)), _xl("9528", "MCAD", "finalized at $0", True, status="F1/65"), _xl("9529", "UNI20", "denied", True, status="F2/96"),
             _xl("9530", "UNI20", "no usable answer", stopped=D(3)), _xl("9531", "UNI20", "not found", sent=D(100)), _xl("9532", "AET07", "not found"),
             _xl("9533", "UNI20", "denied", True, sent=D(40), status="F2/88"), _xl("9534", "UNI20", "not found")])
xcs = {"9521": {"checks": ["CHKM", "CHKS"], "paid_on": D(10), "paid": 100.0, "icn": "", "carrier": "FLO02",
                "by": {"FLO02": {"checks": ["CHKM"], "paid_on": D(40), "paid": 80.0, "icn": ""}, "UNI20": {"checks": ["CHKS"], "paid_on": D(10), "paid": 20.0, "icn": ""}}}}
qa = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": xa}, "ledger": xled, "cs": xcs,
               "acted": {"9526": {"acted": dd(70), "card": {}, "tries": 1, "rules": {"BILL-SECONDARY-NOTFOUND-1205": dd(70)}}}}, TODAY)
XA = {r["visitid"]: r for r in qa["rows"]}
got = {k: (v["rule"], v.get("payer")) for k, v in XA.items()}
check("XS3 the planner reads the SECONDARY's own answer (ledger key visit|secondary): paid -> WOINSBANK with the secondary's checks only; not eligible or a coverage "
      "status (88) -> the insurance look-up; not found -> ONE secondary claim (BILL-SECONDARY-NOTFOUND-1205), but Florida Blue behind Medicare, a second 'not "
      "found' (history) or one after that claim -> William's card; the window closed -> HOLD-SEC-WINDOW; Medicaid's $0 -> WOCAID2ND; another final $0 / denial -> "
      "William; a hand-off -> William; an answer from before the secondary got this claim, or another payer's, is not this crossover's (claim status next); "
      "a ledger row of another payer on a visit that is no crossover is never the visit's answer (the primary is not re-sent)",
      got == {"9521": ("WO-PAID-NOT-POSTED-1102", "UNI20"), "9522": ("LOOKUP-DEAD-SECONDARY-1205", "UNI20"), "9523": ("BILL-SECONDARY-NOTFOUND-1205", "UNI20"),
              "9524": ("OWNER-CROSSOVER-SILENT-0921", "BCBS"), "9525": ("OWNER-CROSSOVER-SILENT-0921", "UNI20"), "9526": ("OWNER-CROSSOVER-SILENT-0921", "UNI20"),
              "9527": ("HOLD-SEC-WINDOW-1205", "UNI20"), "9528": ("WO-CROSSOVER-0911", "MCAD"), "9529": ("OWNER-NO-RULE", "UNI20"), "9530": ("OWNER-HANDOFF-1110", "UNI20"),
              "9531": ("STATUS-SECONDARY-1205", "UNI20"), "9532": ("STATUS-SECONDARY-1205", "UNI20"), "9533": ("LOOKUP-DEAD-SECONDARY-1205", "UNI20"),
              "9534": ("WAIT-SILENT", "FLO02")}
      and XA["9521"].get("code") == "WOINSBANK" and XA["9521"].get("checks") == ["CHKS"] and XA["9528"].get("code") == "WOCAID2ND"
      and str(XA["9524"].get("cs_note")).startswith("Florida Blue has no record") and XA["9525"].get("cs_note") == XA["9526"].get("cs_note") == "'not found' again after the one secondary claim"
      and XA["9523"]["step"] == "SECONDARY" and XA["9523"].get("secondary") == "UNI20", got)
qg = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [ag3("9541", "UNI20", D(70), D(75)), ag3("9542", "UNI20", D(20), D(75))]},
               "ledger": dict([_xl("9542", "UNI20", "not found", sent=D(20), asked=D(1), history=[[D(40), "not found"], [D(1), "not found"]])]),
               "acted": {"9541": {"acted": dd(20), "card": {}, "tries": 1, "rules": {"BILL-SECONDARY-1015": dd(20)}},
                         "9542": {"acted": dd(25), "card": {}, "tries": 1, "rules": {"BILL-SECONDARY-NOTFOUND-1205": dd(25)}}}}, TODAY)
XG = {r["visitid"]: r for r in qg["rows"]}
check("XS4 a claim sent since the snapshot waits for its answer (WAIT-CROSSOVER-0921, 61 days from that send) before the claim status is bought; an answer asked "
      "AFTER that send is its answer - a second 'not found' goes to William at once",
      XG["9541"]["rule"] == "WAIT-CROSSOVER-0921" and XG["9541"].get("was") == "STATUS-SECONDARY-1205" and XG["9541"].get("last_action") == D(20)
      and XG["9542"]["rule"] == "OWNER-CROSSOVER-SILENT-0921", {k: (v["rule"], v.get("was")) for k, v in XG.items()})
_rs = lambda vid, sent: dict(ag(vid, vid, "CORRECT & RESEND", "secondary unanswered > 60 days -> check status, resend as original (verify the plan first)",
                                payer="UNI20", sent=sent, paid_by="FLO02", dos=D(160)), paid_on=D(120))
qr = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_rs("9551", D(100)), _rs("9552", D(50)), _rs("9553", D(100))]},
               "ledger": dict([_xl("9551", "UNI20", "not found", sent=D(100), history=[[D(60), "not found"], [D(5), "not found"]]),
                               _xl("9552", "UNI20", "not found", sent=D(50), asked=D(5)), _xl("9553", "UNI20", "not found", sent=D(100), asked=D(5))]),
               "acted": {"9552": {"acted": dd(50), "card": {}, "tries": 1, "rules": {"RESEND-NOT-ON-FILE-1110": dd(50)}},
                         "9553": {"acted": dd(130), "card": {}, "tries": 1, "rules": {"RESEND-NOT-ON-FILE-1110": dd(130)}}}}, TODAY)
XQ = {r["visitid"]: r["rule"] for r in qr["rows"]}
check("XS5 a secondary that has no record of the claim gets ONE resend: a second 'not found' (its history) or one after a resend sent since the primary's payment "
      "-> William's card; a resend from before the primary's payment does not count",
      XQ == {"9551": "OWNER-CROSSOVER-SILENT-0921", "9552": "OWNER-CROSSOVER-SILENT-0921", "9553": "RESEND-NOT-ON-FILE-1110"}, XQ)
XBILL = [{"carrier": "FLORIDA MEDICARE", "date": D(80)}, {"carrier": "UNITED HEALTHCARE", "date": D(75), "paperedi": "X", "run": "N/A"}]
MP75 = {"date": D(75), "amt": 50.0, "carrier": "FLO02", "reasons": [("CO45", 30.0), ("PR2", 20.0)]}
charge("79561", "9561", "9561", insbal=20.0, dos=D(90), billdate=D(80), pays=[MP75], insbills=XBILL); PLANS["9561"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79562", "9562", "9562", insbal=10.0, dos=D(90), billdate=D(80), pays=[MP75, {"date": D(40), "amt": 10.0, "carrier": "UNI20", "reasons": [("CO45", 0.0)]}], insbills=XBILL)
PLANS["9562"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79563", "9563", "9563", carrier="UNI20", insbal=20.0, dos=D(90), billdate=D(70), pays=[MP75], insbills=XBILL); PLANS["9563"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79564", "9564", "9564", carrier="UNI20", insbal=20.0, dos=D(90), billdate=D(70), pays=[MP75], insbills=XBILL); PLANS["9564"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9561", "9561", "BILL-SECONDARY-NOTFOUND-1205", dos=D(90), secondary="UNI20", payer="UNI20"),
           qrow("9562", "9562", "BILL-SECONDARY-NOTFOUND-1205", dos=D(90), secondary="UNI20", payer="UNI20"),
           qrow("9563", "9563", "RESEND-NOT-ON-FILE-1110", dos=D(90), payer="UNI20"), qrow("9564", "9564", "RESEND-SILENT-NOROUTE-1015", dos=D(90), payer="UNI20")], "--live"); J = "\n".join(out)
check("XS6 the actor: the secondary's 'not found' sends ONE claim to it even though an X-marked crossover bill is on the visit (move_to_ins, then ONE frequency-1 "
      "claim) - not once it has paid on the visit; a RESEND-NOT-ON-FILE to a secondary that holds the crossover goes, any other resend of it does not",
      CALLS == [("move", "79561", "1,2", False, False), ("freq1", "9561", "2"), ("freq1", "9563", "2")]
      and any(l.startswith("SKIP v9562 BILL-SECONDARY-NOTFOUND-1205: the secondary already holds the claim (UNI20 already paid") for l in out)
      and any(l.startswith("SKIP v9564 RESEND-SILENT-NOROUTE-1015: the secondary already holds the claim (an insurance bill marked X") for l in out), (CALLS, [l[:170] for l in out if "v956" in l]))
json.dump([{"visitid": "9571", "carrier": "FLO02", "payments": [{"check": "CHKM", "date": D(40), "amount": 80.0, "payerClaim": "ICNM"}]},
           {"visitid": "9571", "carrier": "UNI20", "payments": [{"check": "CHKS", "date": D(10), "amount": 20.0, "payerClaim": "ICNS"}]}], open("cs_by_1205.json", "w"))
CB = wq.claimstatus_rows(["cs_by_1205.json"]).get("9571") or {}
check("XS7 the claim-status payments are kept by the payer asked as well ('by'): a visit asked of Medicare's crossover secondary keeps each payer's checks apart",
      CB.get("checks") == ["CHKM", "CHKS"] and (CB.get("by") or {}).get("UNI20") == {"checks": ["CHKS"], "paid_on": D(10), "paid": 20.0, "icn": "ICNS"}
      and CB["by"]["FLO02"]["checks"] == ["CHKM"], CB)
# ------------------------------------------------------------------ VM. William 12/5/2026 (answer 4): VA / an Advantage plan behind Medicare - the look-up first
CALLS.clear()
out = run([qrow("9581", "9581", "LOOKUP-SEC-VA-MA-1205", dos=D(200), secondary="VACCN")], "--live", "--no-plan", "9581"); J = "\n".join(out)
regn = lines_of("9581"); LAn = wq.last_actions(regn)
check("VM1 --no-plan on a VA / Advantage look-up row: a NOPLAN line (no card, nothing sent) - the planner reads it; it is not an action on the visit (no 30-day "
      "wait, nothing recovered)", not CALLS and "NOPLAN v9581 pat9581 VACCN" in J and "CARD v9581" not in J and "no plan found 1" in J
      and [(e["action"], e["rule"], e["ok"]) for e in regn] == [("NOPLAN", "LOOKUP-SEC-VA-MA-1205", True)] and LAn["9581"].get("noplan") == TODAY
      and LAn["9581"]["acted"] is None and not wq.worked_visits(regn), (CALLS, out[-3:], regn))
NP = {"acted": None, "card": {}, "tries": 0, "rules": {}, "noplan": TODAY}
qn = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    dict(ag3("9582", "VACCN", D(75), D(70)), dos=D(200)), dict(ag3("9583", "UHCMA", D(75), D(70)), dos=D(400)), dict(ag3("9584", "VACCN", D(420), D(400)), dos=D(500)),
    dict(ag3("9585", "VACCN", D(420), D(400)), dos=D(500)), dict(ag3("9586", "VACCN", D(75), D(70)), dos=D(200))]},
    "acted": {"9582": NP, "9583": NP, "9584": NP}}, TODAY)
RN = {r["visitid"]: r for r in qn["rows"]}
check("VM2 the planner: VA / an Advantage plan behind a paid Medicare -> the look-up (LOOKUP-SEC-VA-MA-1205, CASCADE); once it found no plan (NOPLAN) -> the usual "
      "cost-share rule: WAIT-COSTSHARE-12M until the visit is a year old, then WO-COSTSHARE-1205 (WOCLTREQ) - also when the secondary's window has closed since; "
      "with no look-up answer a closed window is HOLD-SEC-WINDOW",
      {k: v["rule"] for k, v in RN.items()} == {"9582": "WAIT-COSTSHARE-12M", "9583": "WO-COSTSHARE-1205", "9584": "WO-COSTSHARE-1205", "9585": "HOLD-SEC-WINDOW-1205",
                                                "9586": "LOOKUP-SEC-VA-MA-1205"}
      and RN["9582"].get("code") == "WOCLTREQ" and RN["9582"]["due"] == (dd(200) + datetime.timedelta(days=366)).isoformat() and RN["9583"].get("code") == "WOCLTREQ"
      and RN["9583"]["step"] == "WRITE_OFF" and RN["9586"]["step"] == "CASCADE" and RN["9586"]["turn"] == "run" and "--no-plan" in RN["9586"].get("why", ""),
      {k: (v["rule"], v.get("code"), v.get("due")) for k, v in RN.items()})
charge("79587", "9587", "9587", insbal=20.0, dos=D(400), billdate=D(380), pays=[MPAID]); POSTS.clear(); CALLS.clear()
out = run([qrow("9587", "9587", "WO-COSTSHARE-1205", code="WOCLTREQ", dos=D(400), secondary="VACCN")], "--live")
check("VM3 WO-COSTSHARE-1205 names WOCLTREQ and no other code; the actor posts it on the insurance balance",
      not refused("WOCLTREQ", "WO-COSTSHARE-1205", "FLO02") and refused("WOINS", "WO-COSTSHARE-1205", "FLO02") and refused("WOCAID2ND", "WO-COSTSHARE-1205", "FLO02")
      and len(POSTS) == 1 and 'code="WOCLTREQ"' in POSTS[0] and "charge79587" in POSTS[0] and 'amount="20.00"' in POSTS[0], (POSTS, out[-2:]))
charge("79588", "9588", "9588", insbal=20.0, dos=D(100), billdate=D(90), pays=[MPAID]); PLANS["9588"] = [("car1", "1", "", ""), ("car6", "2", "", ""), ("car8", "3", "", "")]
charge("79589", "9589", "9589", insbal=20.0, dos=D(100), billdate=D(90), pays=[MPAID]); PLANS["9589"] = [("car1", "1", "", ""), ("car6", "2", "", ""), ("car8", "3", "", "")]
CALLS.clear()
out = run([qrow("9588", "9588", "LOOKUP-SEC-VA-MA-1205", dos=D(100), secondary="UHCMA"), qrow("9589", "9589", "LOOKUP-SEC-VA-MA-1205", dos=D(100), secondary="UHCMA")],
          "--live", "--reroute", "9588=2,3", "--reroute", "9589=1,3"); J = "\n".join(out)
NEED2 = {c["visit"]: c["need"] for c in json.load(open("outbox/work_queue_cards_2026-11-26T0900Z.json"))["cards"]}
qo = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [dict(ag3("9588", "UHCMA", D(75), D(70)), dos=D(100))]},
               "acted": {"9588": {"acted": None, "card": {"OWNER-PAID-LEFT-OUT-1205": TODAY}, "tries": 0, "rules": {}}}}, TODAY)
check("VM4 --reroute that leaves out the plan which paid (the Advantage plan in force where Medicare paid) is William's PLAN IN FORCE card - nothing sent, and "
      "the planner holds the visit's look-up while it is up; the look-up's Medicaid plan behind Medicare is billed as the secondary (1,3)",
      CALLS == [("move", "79589", "1,3", False, False), ("freq1", "9589", "3")] and "CARD v9588 pat9588 OWNER-PAID-LEFT-OUT-1205" in J
      and "PLAN IN FORCE" in NEED2.get("9588", "") and "FLO02 already paid" in NEED2.get("9588", "") and "say which plan was live" in NEED2.get("9588", "")
      and [(r["rule"], r.get("was")) for r in qo["rows"]] == [("HOLD-OPEN-CARD", "LOOKUP-SEC-VA-MA-1205")], (CALLS, NEED2.get("9588"), qo["rows"], [l[:170] for l in out if "v958" in l]))

print("\n%d check(s) failed" % len(FAILS) if FAILS else "\nall checks passed")
sys.exit(1 if FAILS else 0)
