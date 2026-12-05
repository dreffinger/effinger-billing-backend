# PLAIN ENGLISH (nightly cascade 2026-12-05T0535Z, pre-check rule (a)): Medicare says chart 17471619 is on an Anthem
#   Medicare Advantage PPO on DOS 12/03/2026 but gives no member number. ONE Stedi insurance discovery call (name + DOB + state)
#   to find the Anthem member number. Never touches AMD. Patient identity is read from argv (never stored in git).
# Usage: python3 disc_1205.py <pid> <first> <last> <yyyymmdd dob> <yyyymmdd dos>
import sys, json, stedi
pid, first, last, dob, dos = sys.argv[1:6]
with stedi._asking(pid, "nightly cascade disc_1205"):
    j = stedi.disc(first, last, dob, "FL", dos)
json.dump(j, open("disc_%s_1205.json" % pid, "w"), indent=1)
print("coveragesFound:", j.get("coveragesFound"), "errors:", [(e.get("code"), e.get("description")) for e in j.get("errors") or []])
for it in j.get("items") or []:
    p = it.get("payer") or {}; s = it.get("subscriber") or {}
    print("payer:", p.get("name"), "| member:", s.get("memberId"), "| plan:", (it.get("planInformation") or {}).get("planDescription") or (it.get("planInformation") or {}).get("groupDescription"), "| dates:", it.get("planDateInformation"), "| status:", [b.get("name") for b in (it.get("benefitsInformation") or [])[:2]])
