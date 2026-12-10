import json, sys
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
from board_ops import clean_file
stamp = "2026-12-08T0535Z"
src = "/home/claude/unbilled/outbox/cred_updates_payers_%s.json" % stamp
doc = json.load(open(src))
doc["source"] = "nightly cascade %s (run_alerts tracker)" % stamp
doc["created"] = "2026-12-08T05:48:00Z"
doc["asof"] = "2026-12-08T05:40:00Z"
doc = clean_file(doc)
json.dump(doc, open(src, "w"), indent=1)
print(len(doc["ops"]), "ops", [o["id"] for o in doc["ops"]])
