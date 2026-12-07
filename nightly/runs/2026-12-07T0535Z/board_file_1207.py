import json, sys
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
from board_ops import clean_file
at = "2026-12-07T05:50:00Z"; stamp = "2026-12-07T0535Z"
ops = [{"op": "upsert", "collection": "items", "id": "[name]-17471619", "set": {},
        "append": {"notes": [{"who": "Claude", "text": "Nightly cascade 12/07: one more hospital visit (12/04/2026, 111 dollars) arrived billed to Medicare; the pre-claim check (cached Medicare answer) still shows the Anthem Medicare Advantage PPO for all of 2026. Still waiting on the Anthem member number - three hospital visits (12/02-12/04) sit at Medicare until the plan is on the chart. No AdvancedMD change tonight.", "at": at}],
                   "checks": [{"ok": "no", "src": "Stedi API - Medicare 271 (precheck, cached) DOS 12/04/2026", "result": "ADVANTAGE PLAN on DOS: ANTHEM INSURANCE COMPANIES, INC. (COB 20250101-20261231) - no member number", "when": "12/7"}]}}]
doc = {"schema": "irb-board-updates/1", "source": "nightly cascade %s" % stamp, "created": "2026-12-07T05:52:00Z", "asof": "2026-12-07T05:45:00Z", "ops": ops}
doc = clean_file(doc)
json.dump(doc, open("/home/claude/unbilled/outbox/board_updates_%s.json" % stamp, "w"), indent=1)
print(len(doc["ops"]), "ops")
