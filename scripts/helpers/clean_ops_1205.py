# PLAIN ENGLISH (nightly cascade 2026-12-05T0535Z): passes a board inbox file through board_ops.clean_file (no `updated`
#   in any set), stamps created/asof, and writes it back. Never touches AMD or a board. Usage: python3 clean_ops_1205.py <file> <asof iso>
import sys, json, datetime
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
from board_ops import clean_file
p, asof = sys.argv[1], sys.argv[2]
d = json.load(open(p))
d.setdefault("created", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")); d.setdefault("asof", asof)
clean_file(d); json.dump(d, open(p, "w"), indent=1); print("clean:", p, len(d.get("ops", [])), "ops")
