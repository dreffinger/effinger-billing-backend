# PLAIN ENGLISH (nightly cascade 2026-12-05T0535Z): builds tonight's Insurance Refresh Board inbox file from a local draft
#   (outbox/board_draft_<stamp>.json: {"items": <inline board rows on the chart>, "rows": [new rows]}) through board_ops
#   plan_new_row + clean_file. Writes outbox/board_updates_<stamp>.json. Never touches AMD or the board itself.
# Usage: python3 board_file_1205.py <stamp> <asof iso>
import sys, json, datetime
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
from board_ops import clean_file, plan_new_row
stamp, asof = sys.argv[1], sys.argv[2]
d = json.load(open("outbox/board_draft_%s.json" % stamp))
now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
ops = []
for r in d["rows"]:
    ops += plan_new_row(d.get("items") or [], r, now=now)
doc = {"schema": "irb-board-updates/1", "source": "nightly cascade %s" % stamp, "created": now, "asof": asof, "ops": ops}
clean_file(doc)
json.dump(doc, open("outbox/board_updates_%s.json" % stamp, "w"), indent=1)
print("ops:", len(ops), [o["op"] + ":" + o["id"] for o in ops])
