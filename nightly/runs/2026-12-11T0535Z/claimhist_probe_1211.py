# PLAIN ENGLISH: READ-ONLY probe of AdvancedMD's Claims Submission > Historical tab (William captured getclaimrequests 12/11/2026).
# Saves the raw answer under claimhistory/ and prints its shape. Never submits, moves or completes anything.
# Usage: python3 claimhist_probe_1211.py list <MM/DD/YYYY start> <MM/DD/YYYY end>
#        python3 claimhist_probe_1211.py one  <MM/DD/YYYY start> <MM/DD/YYYY end> <requestid>
import sys, os, re, amd
mode, s, e = sys.argv[1:4]
os.makedirs("claimhistory", exist_ok=True)
a = {"mode": "History", "startdate": s, "enddate": e, "nocookie": "1"}
if mode == "one":
    a.update({"requestid": sys.argv[4], "singlerequest": "1"})
x = amd.post(amd.msg("getclaimrequests", "claimbuilder", a))
fn = "claimhistory/%s_%s.xml" % (mode, sys.argv[4] if mode == "one" else "window")
open(fn, "w").write(x)
print(fn, len(x), "bytes")
print("tags:", sorted(set(re.findall(r"<(\w+)[ >]", x)))[:40])
print(x[:1500])
