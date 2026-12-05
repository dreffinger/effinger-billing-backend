#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test of the PHI gate's read-only scan mode, 12/5/2026)
# Decides: nothing. Builds throwaway git checkouts with invented sample names and identifiers and runs `phi_gate.py scan` on them the way
#   a billing run would. Scan must name every file and line tree mode would change, with the right line numbers and what would go there;
#   write, move and put back nothing; print no name, identifier or line of text; show a path that holds a name through the rules; find a
#   '.unreadable-' file and a Drive-only digest the way tree mode does; and end 0 when tree mode would change nothing, 2 when it would.
#   No AMD, no network. Every sample name is invented (none is in the practice's map), and every LAST,FIRST and identifier sample is
#   assembled at run time, so the tree gate, which scrubs this file like any other before a commit, leaves the test alone.
# Run: python3 tools/selftest/test_phi_scan.py   (exit 1 on any failure)
import contextlib, io, json, os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GATE = os.path.join(ROOT, "tools", "mirror", "phi_gate.py")
sys.path.insert(0, os.path.join(ROOT, "tools", "mirror")); import phi_gate
FAILS = []
MBI_S = "1EG4" + "TE5MK73"; DOB_S = "01/02/" + "1950"; DAY = "2026-11-" + "30"
def lf(last, first): return last + "," + first          # AMD's LAST,FIRST form, built so no literal sits here
def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + (("  " + extra) if extra and not cond else ""))
    if not cond: FAILS.append(name)

names = {"Zorbaz": "Simcoe", "Vantable": "Lowry"}                     # a stand-in map (the real one is PHI, Drive only)
fake_map = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump({"names": names}, fake_map); fake_map.close()
HINT = "(" + "Mira " + "Quorndale" + ")"                            # a possible name the map lacks, as tree mode's warning finds one
NEVER = ["Zorbaz", "ZORBAZ", "zorbaz", "Vantable", "vantable", "Quillon", "QUILLON", "Brisa", "BRISA", "Quorndale", "ZZTESTLAST", MBI_S, DOB_S, DAY, "marmalade"]

REG = os.path.join("practices", "ehpa", "registers", "sample_scan_register.json")
CLEAN = os.path.join("notes", "clean.md")
NAMED = os.path.join("scripts", "helpers", "zorbaz_rebill_0510.py")
NOTE = os.path.join("docs", "hint_note.md")
DIGEST = os.path.join("nightly", "runs", "2026-12-05T0710Z", "run digest.md")
UNREAD = os.path.join("practices", "ehpa", "registers", "deceased_cache.json.unreadable-20261205T0700Z")
REG_BODY = "\n".join([
    "{",
    '  "rows": [',
    '    {"pid": "pat10000001", "name": "%s", "note": "marmalade"},' % lf("QUILLON", "BRISA"),     # line 3: a name the map lacks -> [name]
    '    {"pid": "pat10000002", "note": "Zorbaz called about the marmalade"},',                     # line 4: a name the map holds -> pseudonym
    '    {"pid": "pat10000003", "note": "a clean row"},',                                           # line 5: nothing
    '    {"pid": "pat10000004", "note": "MBI %s and Vantable"},' % MBI_S,                           # line 6: [MBI] and a pseudonym
    '    {"pid": "pat10000005", "note": "DOB %s"}' % DOB_S,                                         # line 7: [DOB]
    "  ]",
    "}",
]) + "\n"

def write(root, rel, body):
    os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
    open(os.path.join(root, rel), "w").write(body)
def checkout(files):
    c = tempfile.mkdtemp(prefix="phi_scan_")
    for rel, body in files.items():
        write(c, rel, body)
    subprocess.run("git init -q . && git config user.email t@t && git config user.name t && git add -A && git commit -qm init", shell=True, cwd=c, capture_output=True, text=True)
    return c
def snap(root):
    """every file outside .git, byte for byte, and what git status says"""
    files = {}
    for a, dirs, fs in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in fs:
            files[os.path.relpath(os.path.join(a, f), root)] = open(os.path.join(a, f), "rb").read()
    return files, subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=root, capture_output=True, text=True).stdout
OUTPUTS, UNTOUCHED = [], []
def scan(root, *args):
    before = snap(root)
    r = subprocess.run([sys.executable, GATE, "scan"] + list(args) + ["--cwd"], cwd=root, capture_output=True, text=True, env=dict(os.environ, PHI_MAP=fake_map.name))
    OUTPUTS.append(r.stdout + r.stderr); UNTOUCHED.append(snap(root) == before)
    return r

c = checkout({REG: REG_BODY, CLEAN: "a clean note about the CPT 99309 rule\n", NAMED: "# rebill for Zorbaz\nx = 1\n", NOTE: "seen " + HINT + " on 12/1\n"})

# --- a committed checkout: nothing changed, so nothing for tree mode to do ---
r = scan(c, ".")
check("a checkout with nothing changed: exit 0 and the summary says nothing would be scrubbed or kept out", r.returncode == 0 and r.stdout.splitlines()[-1:] == ["scan: 0 text file(s) checked, 0 would be scrubbed, 0 kept out of the tree, 0 with a possible patient name the map lacks - nothing was written"], r.stdout + r.stderr[-300:])

# --- --all: every file, as `tree --all` would see it ---
r = scan(c, ".", "--all"); out = r.stdout.splitlines()
check("--all: exit 2 (tree mode would change files)", r.returncode == 2, r.stderr[-300:])
check("--all: the register's exact lines and what would go there - [name] for a name the map lacks, a pseudonym for one it holds, [MBI], [DOB]",
      "scan: practices/ehpa/registers/sample_scan_register.json - 4 line(s) would change: 3-4,6-7 ([DOB] 1, [MBI] 1, [name] 1, pseudonym 2)" in out, "\n".join(out))
check("--all: a path that holds a name is shown through the map and marked",
      "scan: scripts/helpers/simcoe_rebill_0510.py (path holds a name) - 1 line(s) would change: 1 (pseudonym 1)" in out, "\n".join(out))
check("--all: a possible name the map lacks is reported by line number, and alone it changes nothing",
      "scan: docs/hint_note.md - nothing would change; 1 line(s) with a possible patient name the map lacks: 1" in out, "\n".join(out))
check("--all: a clean file is not listed", not any("clean.md" in l for l in out), "\n".join(out))
check("--all: the summary counts the files", out[-1:] == ["scan: 4 text file(s) checked, 2 would be scrubbed, 0 kept out of the tree, 1 with a possible patient name the map lacks - nothing was written"], "\n".join(out[-1:]))

# --- --json ---
r = scan(c, ".", "--all", "--json")
try: d = json.loads(r.stdout)
except ValueError: d = None
rows = {f["path"]: f for f in (d or {}).get("files", [])}
check("--json parses, says the map was used, and counts what --all printed", d is not None and d["map"] is True and (d["checked"], d["would_change"], d["would_keep_out"], d["with_possible_names"]) == (4, 2, 0, 1), r.stdout[:300])
check("--json: the register's line numbers and kinds", rows.get(REG.replace(os.sep, "/"), {}).get("lines") == [3, 4, 6, 7] and rows.get(REG.replace(os.sep, "/"), {}).get("kinds") == {"[name]": 1, "pseudonym": 2, "[MBI]": 1, "[DOB]": 1}, str(rows.get(REG.replace(os.sep, "/"))))
check("--json: the named path is shown scrubbed with path_holds_name", rows.get("scripts/helpers/simcoe_rebill_0510.py", {}).get("path_holds_name") is True and NAMED.replace(os.sep, "/") not in rows, str(sorted(rows)))

# --- a path argument limits the scan as it limits tree mode ---
r = scan(c, "scripts", "--all"); out = r.stdout.splitlines()
check("a path argument: only the files under it", r.returncode == 2 and len([l for l in out if l.startswith("scan: ") and "text file(s) checked" not in l]) == 1 and "simcoe_rebill_0510.py" in out[0], "\n".join(out))

# --- changed files only (what mirror.py's tree run would see): a changed file, a new digest, a '.unreadable-' file ---
write(c, CLEAN, "a clean note about the CPT 99309 rule\nheld for %s until the card is back\n" % lf("QUILLON", "BRISA"))
write(c, DIGEST, "Zorbaz was seen on the 12/4 board\n")
write(c, UNREAD, '{"9501": {"dod": "%s", "name": "%s", "checked": "x"}, "95' % (DAY, lf("ZZTESTLAST", "ZZFIRST")))
r = scan(c, "."); out = r.stdout.splitlines()
check("changed files only: exit 2, the changed line by number", r.returncode == 2 and "scan: notes/clean.md - 1 line(s) would change: 2 ([name] 1)" in out, "\n".join(out))
check("changed files only: a new run digest would be kept out of the tree (Drive only)", "scan: nightly/runs/2026-12-05T0710Z/run digest.md - would be kept out of the tree (Drive only)" in out, "\n".join(out))
check("changed files only: a '.unreadable-' file would be kept out of the tree, found by its name as tree mode finds it",
      "scan: practices/ehpa/registers/deceased_cache.json.unreadable-20261205T0700Z - would be kept out of the tree (holds days of death)" in out, "\n".join(out))
check("changed files only: committed, unchanged files are not listed", not any("sample_scan_register" in l or "simcoe" in l for l in out), "\n".join(out))
check("changed files only: the summary", out[-1:] == ["scan: 2 text file(s) checked, 1 would be scrubbed, 2 kept out of the tree, 0 with a possible patient name the map lacks - nothing was written"], "\n".join(out[-1:]))
check("the digest and the '.unreadable-' file are where they were (scan moves and deletes nothing)", os.path.isfile(os.path.join(c, DIGEST)) and os.path.isfile(os.path.join(c, UNREAD)))

# --- without the map (the real one is never loaded here: the candidates point nowhere) ---
saved_env, saved_cands, buf = os.environ.pop("PHI_MAP", None), list(phi_gate.MAP_CANDIDATES), io.StringIO()
phi_gate.MAP_CANDIDATES[:] = [os.path.join(c, "no-such-map.json")]
try:
    before = snap(c)
    with contextlib.redirect_stdout(buf): rc = phi_gate.scan(["."], all_files=True, root=c)
    UNTOUCHED.append(snap(c) == before)
finally:
    phi_gate.MAP_CANDIDATES[:] = saved_cands
    if saved_env is not None: os.environ["PHI_MAP"] = saved_env
out = buf.getvalue().splitlines(); OUTPUTS.append(buf.getvalue())
check("without the map: the first line says bare surnames are not found", rc == 2 and out[:1] and out[0].startswith("WARN: no pseudonym map found"), "\n".join(out[:2]))
check("without the map: only the LAST,FIRST and identifier rules fire (no pseudonym line)",
      "scan: practices/ehpa/registers/sample_scan_register.json - 3 line(s) would change: 3,6-7 ([DOB] 1, [MBI] 1, [name] 1)" in out, "\n".join(out))

# --- a warning alone does not change the exit (as in tree mode) ---
c2 = checkout({NOTE: "seen " + HINT + " on 12/1\n"})
r = scan(c2, ".", "--all")
check("a checkout whose only finding is a possible name: exit 0, the line is still reported", r.returncode == 0 and "scan: docs/hint_note.md - nothing would change; 1 line(s) with a possible patient name the map lacks: 1" in r.stdout, r.stdout + r.stderr[-300:])

# --- what every run must hold ---
check("no run wrote, moved or put back anything: every file byte for byte, git status as it was", len(UNTOUCHED) == 7 and all(UNTOUCHED), str(UNTOUCHED))
leaked = sorted({w for w in NEVER for o in OUTPUTS if w in o})
check("no output holds a name, an identifier, a day or a line's text", not leaked, "found %d of the sample values" % len(leaked))
check("tree mode's warning list is unchanged by the shared helper", phi_gate.warn_names("x %s y (Claim Inspector) z %s" % (HINT, "(" + "Mira Simcoe" + ")"), names) == ["Mira" + " Quorndale"])

shutil.rmtree(c, ignore_errors=True); shutil.rmtree(c2, ignore_errors=True); os.unlink(fake_map.name)
print("\n%d failure(s)" % len(FAILS))
sys.exit(1 if FAILS else 0)
