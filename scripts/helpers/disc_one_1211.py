# PLAIN ENGLISH: one Stedi insurance discovery ($1.50) for one chart flagged by tonight's pre-claim check
# (Medicare says an Advantage plan holds the DOS but names no member id). Saves the raw answer under patient_db/<pid>/.
# Usage: python3 disc_one_1211.py <pid> <first> <last> <yyyymmdd dob> <state> <yyyymmdd dos>
import sys, json, os, stedi
pid, first, last, dob, state, dos = sys.argv[1:7]
with stedi._asking(pid=pid, who="nightly cascade disc_one"):
    j = stedi.disc(first, last, dob, state, dos)
os.makedirs("patient_db/%s" % pid, exist_ok=True)
json.dump(j, open("patient_db/%s/disc_%s.json" % (pid, dos), "w"), indent=1)
print(json.dumps(stedi.disc_summ(j), indent=1))
