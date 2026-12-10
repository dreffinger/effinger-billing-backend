# PLAIN ENGLISH (chart 17476865 - card rowantree-[first]-17476865-medicare-match, William's 12/9/2026 answer 'File all 14')
# Decides: nothing. Two tasks the card states. (1) The care-management line of 8/23/2026 (charge 23362986, v19452633, $206) is dated after
#   Medicare's date of death [DOB]: after a live read shows NO Medicare payment with money on it (it carries only Medicare's $0 CO13
#   answer and a WOINS write-off), the write-off and the $0 posting are voided and the charge is voided (void_tx - William's after-death
#   rule of 10/4 and 11/25/2026), then read back void. A payment with money on it = nothing is changed, said on the card.
#   (2) The two visits BEFORE the date of death that Medicare answered CO24 (an Advantage plan is responsible) - 6/18/2026 (v19445391) and
#   6/25/2026 (v19446155) - go to Florida Blue BlueMedicare (carrier BCBS1 car303217, member <on the chart>, plan 4/01/2026-7/29/2026):
#   the plan is added (add_ins - no group number) and end-dated at the date of death (ins_update), then co24_restore.run voids the $0 CO24
#   postings and their write-offs and bills each visit ONCE to that plan (the deceased guard inside amd.rebill_charge; both dates are
#   before the date of death).
# --dry (default) reads and prints; --live writes. Register registers/rowantree_2026-12-10T0745Z[_dry].json.
# Never touches: any other charge or plan; nothing dated after 7/29/2026 is ever billed.
# Usage: cd /home/claude/unbilled && python3 rowantree_1210.py [--live]
import json as _j; IDS = _j.load(open("/home/claude/unbilled/patient_db/run_ids_1210.json"))  # member numbers live in the workspace (PHI), never in git

import amd, void_tx, add_ins, ins_update, co24_restore, elig_amd, re, json, sys, time
LIVE = "--live" in sys.argv; S = "2026-12-10T0745Z"; PID = "17476865"; CID = "23362986"
amd.login_cached(); reg = []
ch, wos, pays = void_tx.charge_state(CID)
money = [p for p in pays if p.get("void") != "1" and abs(float(p.get("amount") or 0)) > 0.005]
reg.append({"task": 1, "charge": CID, "void": ch.get("void"), "money_payments": [(p.get("id"), p.get("amount")) for p in money],
            "zero_payments": [(p.get("id"), p.get("amount")) for p in pays if p.get("void") != "1" and p not in money],
            "writeoffs": [(w.get("id"), w.get("amount")) for w in wos if w.get("void") != "1"]})
print(reg[-1])
if ch.get("void") == "1":
    reg.append({"task": 1, "result": "charge already void"}); print(reg[-1])
elif money:
    reg.append({"task": 1, "result": "A Medicare payment with money is on the charge - nothing changed; card back to William with the amount"}); print(reg[-1])
elif LIVE:
    for w in wos:
        if w.get("void") != "1":
            r = void_tx.void_writeoff(PID, CID, w["id"]); reg.append({"task": 1, "void_writeoff": w["id"], "result": str(r)[:120]}); print(reg[-1]); time.sleep(0.5)
    for p in pays:
        if p.get("void") != "1":
            r = void_tx.void_payment(PID, CID, p["id"]); reg.append({"task": 1, "void_payment": p["id"], "result": str(r)[:120]}); print(reg[-1]); time.sleep(0.5)
    r = void_tx.void_charge(PID, CID); time.sleep(0.8)
    ch2, _, _ = void_tx.charge_state(CID)
    reg.append({"task": 1, "void_charge": CID, "result": str(r)[:120], "read_back_void": ch2.get("void")}); print(reg[-1])
else:
    reg.append({"task": 1, "result": "DRY - would void write-off, $0 posting and the charge"}); print(reg[-1])
# task 2
a, pl = elig_amd.plans(PID)
have = [p for p in pl if p.get("carrier") == "car303217"]
if have:
    seq = have[0]["sequence"]; reg.append({"task": 2, "plan": "BCBS1 already on the chart", "insid": have[0]["id"], "seq": seq}); print(reg[-1])
elif LIVE:
    insid, seq = add_ins.add(PID, "car303217", IDS["BCBS1_ROWANTREE"], "04/01/2026")
    reg.append({"task": 2, "add plan BCBS1 " + IDS["BCBS1_ROWANTREE"] + " begin 04/01/2026": True, "insid": insid, "seq": seq}); print(reg[-1])
    if insid:
        r = ins_update.update(PID, re.sub(r"\D", "", insid), enddate="07/29/2026")
        reg.append({"task": 2, "end date 07/29/2026 (date of death)": str(r)[:160]}); print(reg[-1])
else:
    seq = "<new>"; reg.append({"task": 2, "result": "DRY - would add BCBS1 " + IDS["BCBS1_ROWANTREE"] + " 04/01/2026-07/29/2026"}); print(reg[-1])
if LIVE and seq and seq != "<new>":
    out = co24_restore.run(PID, seq, "06/18/2026", "06/25/2026", dry=False)
    for l in out: reg.append({"task": 2, "co24_restore": l}); print(reg[-1])
else:
    out = co24_restore.run(PID, "0", "06/18/2026", "06/25/2026", dry=True)
    for l in out: reg.append({"task": 2, "co24_restore": l}); print(reg[-1])
json.dump(reg, open("registers/rowantree_%s%s.json" % (S, "" if LIVE else "_dry"), "w"), indent=1)
print("RESULT rowantree_1210 %s" % ("LIVE" if LIVE else "DRY"))
