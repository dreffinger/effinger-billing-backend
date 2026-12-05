# Patient names in the public repository: inventory and choices, 5 Dec 2026

This file reports findings and proposals only. Nothing has been scrubbed, renamed, moved or made private, and git history has not been touched. William decides; the choices are in the pull request that adds this file.

It names no patient. It gives no per-file line numbers either, because a public index of lines would show readers of a public repository exactly where the real names are. The per-file inventory (counts and line numbers, names masked) was handed over privately.

## How this was counted

- The tracked files of `main` at `ba1835b9`.
- **No pseudonym map, no patient list.** The map (`secrets/pseudonyms.json`, Drive only) was not fetched. The read of the patient list in Neon was refused in this session. So a real surname cannot be told apart from one of the gate's older (9/8) pseudonyms, which look like real surnames, and every hit counts as possibly real.
- **Method 1, name context:** a word used as a person's name. That means a word beside a chart id, in a board-row slug, in AMD's LAST,FIRST form, before `'s` plus a code or visit, or in a helper's file name, plus what was found by reading the rules and live prompts.
- **Method 2, the gate's rules without the map:** the new read-only `phi_gate.py scan . --all` (see below). It finds LAST,FIRST values, board slugs and identifiers. It cannot find a bare surname, and it cannot tell a pseudonym LAST,FIRST (already mapped by a run's mirror) from a real one, so it over-counts in the files runs committed.

## Counts

| | files | lines |
|---|---:|---:|
| Method 1: a name word | 1,213 | 7,037 |
| Method 2: what the gate would replace | 1,007 | 9,257 |
| **Either method** | **1,704** | **12,419** |

Method 1 found 346 distinct name words:
- 86 come from the gate's own made-up list.
- 260 are other surnames or older pseudonyms. 66 of those are likely real: first added after the 10/6 history rewrite, or added through a pull request (pull requests are never gated), or found by reading. 985 lines carry one of the 66.
- The names in `tools/selftest` are invented stand-ins, as each test says.

By top folder (either method):

| folder | files | lines |
|---|---:|---:|
| reports/ | 482 | 5,259 |
| practices/ (registers, rules) | 201 | 3,419 |
| scripts/ (helpers) | 493 | 2,020 |
| nightly/ (runs, archived prompts, live prompts) | 459 | 1,440 |
| docs/ | 15 | 141 |
| billing/ | 28 | 47 |
| everything else | 26 | 93 |

The files called out in the request:
- `practices/ehpa/rules.md`: 9 rule lines.
- `nightly/live/`: 3 lines in 3 files. Two are standing flags (a hospice flag and a hold flag); one is a gate pseudonym.
- Archived prompts at the top of `nightly/`: 13 lines in 11 files.
- `nightly/runs/`: 1,423 lines in 445 files.
- 40 files carry a name in their own path (`scripts/helpers` 19, `practices/ehpa` 10, `nightly/runs` 6, `billing/rebill` 5).

### Identifiers besides names (method 2)

| kind | hits | what they are |
|---|---:|---|
| member id | 88 in 6 files | 87 values in the `member` field of 5 BCBS pre-0501 sweep registers look like real member ids; 1 is a likely false positive in a script |
| date | 7 in 6 files | 1 date of birth (a feed-match decisions register); 2 dates of death (a helper script, a report); 2 in a self-test fixture (invented); 2 false positives (a 2026 export file name in two billing scripts) |
| address | 8 in 1 file | false positives: template placeholders, no address |

## Proposed replacement for every line

The goal is that each rule line keeps its meaning without the name:

1. **The line already has the chart id:** drop the name and keep `pat<id>`.
2. **The name sits beside exactly one chart id elsewhere in the repository:** use that id.
3. **Clinical status (hospice, death, GV/GW):** use a neutral label in the rule, as draft PR 50 already does for the live flag ("a patient on hospice is never held for a GV/GW decision"). Which chart it is goes on a private list (Neon `census.billing_status` or Drive), not in git. A chart id is still an identifier: a medical record number is on the HIPAA Safe Harbor list, so `pat<id>` beside "hospice" in a public file is still PHI.
4. **A board-row citation:** "that board row" or "the card", with the chart id only where the rule needs it, and then under rule 3.
5. **Anything else:** "a patient".
6. **A name in a file's own path:** rename the file and fix what imports or reads it.
7. **Archived run files and prompts** (`nightly/runs`, `nightly/*.txt`, `reports/`): scrub them in a billing run where the map exists, or move them to Drive.

Pseudonyms are not a fix for a public repository. They are picked by hashing the real name over a short public list, so anyone with a guess can test it.

## The registers: counts that reveal hospice

- **Draft PR 50 (not merged):** it writes per-batch census counts (`gv_visits`, `gv_shown`, `gv_without`, `gv_refused`, and others) into the committed `feed_import_*` registers, whose rows carry the chart id. When a count equals the number of rows it can mean (one visit, or a GV-at-entry count of 1), a reader can tell which chart is on hospice.
- **Already on `main`:**
  - `hospice_gv_register.json` (about 13 chart ids) and the `hospice_reroute_*`, `hospice_medicare_*`, `hospice_humana_b9_*`, `hospice_move_*` and `gv_add_rebill_*` registers name charts together with their hospice GV billing.
  - `deceased_cache.json` (406 entries, 53 with a masked date of death) still shows which charts are deceased.
  - Another death register has a first name in its file name.
- **Proposed fix (recommended): keep clinical status out of git.**
  - Census counts and the hospice/GV and death registers live in Drive and Neon only, via `.gitignore`, the gate's Drive-only pattern, and `git rm --cached` for the ones already tracked.
  - Git keeps only a yes/no state with no counts ("GV at entry: proven" or "paused until <date>"), which is all a later run reads.
  - PR 50 changes before it merges.
- **Weaker alternative:** show a count only when it is 11 or more (the CMS small-cell rule), otherwise "<11". The rows beside it still carry chart ids, and a row-level hospice register still says hospice.

## The three choices: what each involves

- **Make the repository private.**
  - Exposure stops at once, history included.
  - The routines clone it as an attached source, so they keep working.
  - Actions used about 1,082 minutes (billing-button, 160 runs) and about 8 minutes (desktop-build, which counts double on Windows) since 11/5. That is inside the 2,000 free private minutes a month.
  - Three follow-ups: downloading the Windows installer from Releases will need sign-in; the Billing Button page's and the desktop app's tokens need private-repo access; the old `poll_slot_*.sh` helpers call the GitHub API without a token and would stop working.
- **Scrub the current files.**
  - `main` stops showing the names.
  - History, the 541 other branches, pull-request pages, forks and clones still hold them.
- **Also rewrite git history.** This needs William's explicit word: force-pushing `main` is his decision alone.
  - The routines (which push to `main` every few hours) must be paused.
  - All 541 branches must be rewritten or deleted (a cloud session cannot delete remote branches).
  - Pull-request refs and cached views need GitHub Support to purge.
  - Every clone must be cloned again.
  - It was done once before, on 10/6. Names came back because merged pull requests are not gated.

Whatever is chosen, the cause stays unless it is fixed. `mirror.py` gates a run's own commit, but the content of a merged pull request is never gated.

## Getting the exact inventory

In a billing run, where `secrets/pseudonyms.json` exists:

```
python3 tools/mirror/phi_gate.py scan . --all > <Drive folder>/phi_scan_<date>.txt
```

`scan` writes, moves and restores nothing. It prints each file tree mode would change: the path (through the map), the line numbers, and what would go there (a pseudonym, `[name]`, an identifier placeholder). With the map, the pseudonym lines are exactly the real names the map knows. Keep the output in Drive. Without the map, a path that holds a bare surname is printed as it is.
