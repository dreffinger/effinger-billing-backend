# PLAIN ENGLISH (embed_categories - copies the Insurance Refresh Board's list rule into the board page, 12/7/2026)
# Decides: nothing. The board page (boards/templates/tracker.html) shows its cards in three lists - Insurance / Denials / Billing
#   Questions - as tabs. Which list a card belongs to is written ONCE, in boards/templates/irb_categories.json; the ehpa Main
#   Dashboard's data step (tools/db/main_dashboard.py) reads the same file, so the dashboard's three squares and the board's three
#   tabs count the same cards. A page cannot read a repository file while it runs, so the page carries a COPY of that file between
#   two marker comments, /*IRB_CATEGORIES_START*/ and /*IRB_CATEGORIES_END*/, as one const. This tool makes the copy - nobody edits
#   it by hand:
#     python3 boards/embed_categories.py            rewrites the text between the markers from the file (writes only on a difference)
#     python3 boards/embed_categories.py --check    changes nothing; ends 1 with ONE line when the page's copy and the file differ
#   tools/selftest/test_board_page.js runs the --check, so a category file changed without this tool fails the page self-test.
# Rules it uses: the copy is the file's own text, character for character (the white space around it trimmed). Before it copies or
#   checks, it reads the file the way the page will: one JSON object; `order` lists plain lower-case names, each once, and not "all"
#   (they are the tab links - #insurance, #denials, #questions - and "all" is the page's own fourth tab); `titles` names every list
#   in `order`; `by_label`, `by_ask` and `default` send cards only to lists in `order`; `denial_id` and `label_pattern` are regular
#   expressions (`label_pattern` with one group, the label). The text may not hold the characters that end a page's script early.
#   Two more, because the page and the dashboard would otherwise part ways without a word (the page falls back to its built-in
#   order or drops the denial rule, the dashboard's load_categories() refuses the whole file and shows no lists): `order` must
#   name the list "denials" (the denial card id rule files its cards there), and `rule_order`, when the file has one, must be
#   exactly denial_id, by_label and by_ask, each once, in the order they are asked.
#   A file that fails any of these is refused in one line (ends 2) and the page is left exactly as it is.
# Never touches: the category file (it only reads it), the page outside the two markers, AdvancedMD, Drive, the live board (the
#   board is published by hand from the template), git.
# Usage: python3 boards/embed_categories.py [--check] [--page <page file>] [--map <category file>]
#   --page / --map name other files than the two above (the page self-test uses them on throwaway copies).
#   Ends 0: the page carries the file (written now, or already). 1: --check found a difference. 2: the file or the page cannot be used.
# ---
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = os.path.join(HERE, "templates", "tracker.html")
MAP = os.path.join(HERE, "templates", "irb_categories.json")
START, END = "/*IRB_CATEGORIES_START*/", "/*IRB_CATEGORIES_END*/"
PLAIN_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
ENDS_SCRIPT = ("</" + "script", "<!" + "--")          # written in two halves so this file never holds them either
STEPS = ("denial_id", "by_label", "by_ask")           # the three questions of the rule; `rule_order` puts them in order


def block(text):
    """What belongs between the two markers: one const whose text is the file's own."""
    return "\nconst IRB_CATEGORIES=" + text.strip() + ";\n  "


def problem(text):
    """None when the page can use this file, else a few words that say why not."""
    try:
        j = json.loads(text)
    except ValueError as e:
        return "it is not JSON (%s)" % e
    if not isinstance(j, dict):
        return "it is not one JSON object"
    order = j.get("order")
    if not (isinstance(order, list) and order and all(isinstance(c, str) and PLAIN_NAME.match(c) and c != "all" for c in order)
            and len(set(order)) == len(order)):
        return "`order` must list plain lower-case names, each once, and not 'all'"
    if "denials" not in order:
        return "`order` must name the list 'denials' (the denial card id rule files its cards there; the dashboard refuses a file without it)"
    titles = j.get("titles")
    if not (isinstance(titles, dict) and all(isinstance(titles.get(c), str) and titles[c].strip() for c in order)):
        return "`titles` must name every list in `order`"
    for key in ("by_label", "by_ask"):
        if not (isinstance(j.get(key), dict) and all(isinstance(v, str) and v in order for v in j[key].values())):
            return "`%s` must send every entry to a list in `order`" % key
    if j.get("default") not in order:
        return "`default` must be a list in `order`"
    ro = j.get("rule_order")
    if ro is not None and not (isinstance(ro, list) and all(isinstance(x, str) for x in ro) and sorted(ro) == sorted(STEPS)):
        return "`rule_order` must be exactly %s, each once, in the order they are asked (or be left out)" % ", ".join(STEPS)
    for key in ("denial_id", "label_pattern"):
        try:
            rx = re.compile(j[key]) if isinstance(j.get(key), str) else None
        except re.error:
            rx = None
        if rx is None or (key == "label_pattern" and rx.groups < 1):
            return "`%s` must be a regular expression%s" % (key, " with one group, the label" if key == "label_pattern" else "")
    if any(s in text.lower() for s in ENDS_SCRIPT):
        return "its text holds characters that would end the page's script early"
    return None


def shown(path):
    """A path as a person names it: from the repository's top when it lies inside, else as given."""
    p = os.path.abspath(path)
    return os.path.relpath(p, ROOT).replace(os.sep, "/") if p.startswith(ROOT + os.sep) else path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Copy boards/templates/irb_categories.json into the board page, or check the copy.")
    ap.add_argument("--check", action="store_true", help="change nothing; end 1 when the page's copy and the file differ")
    ap.add_argument("--page", default=PAGE, help="the page file (default: boards/templates/tracker.html)")
    ap.add_argument("--map", default=MAP, help="the category file (default: boards/templates/irb_categories.json)")
    a = ap.parse_args(argv)

    def end(code, line):
        print("embed_categories: " + line)
        return code
    try:
        with open(a.map, encoding="utf-8", newline="") as f:
            text = f.read()
        with open(a.page, encoding="utf-8", newline="") as f:
            html = f.read()
    except (OSError, UnicodeDecodeError) as e:
        return end(2, "cannot read a file it needs (%s) - nothing was changed" % e)
    why = problem(text)
    if why:
        return end(2, "%s cannot go into the page: %s - the page was left as it is" % (shown(a.map), why))
    if html.count(START) != 1 or html.count(END) != 1 or html.index(START) > html.index(END):
        return end(1 if a.check else 2, "%s does not carry the two markers %s and %s once each, in that order - nothing was changed"
                   % (shown(a.page), START, END))
    head, rest = html.split(START)
    old, tail = rest.split(END)
    new = block(text)
    if old == new:
        return end(0, "%s carries %s as it is now" % (shown(a.page), shown(a.map)))
    if a.check:
        return end(1, "%s does NOT carry %s as it is now - run: python3 boards/embed_categories.py" % (shown(a.page), shown(a.map)))
    with open(a.page, "w", encoding="utf-8", newline="") as f:
        f.write(head + START + new + END + tail)
    return end(0, "wrote %s into %s" % (shown(a.map), shown(a.page)))


if __name__ == "__main__":
    sys.exit(main())
