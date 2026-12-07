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
#   in `order`; `by_label`, `by_ask` and `default` send cards only to lists in `order`. The text may not hold the characters that
#   end a page's script early. A name or an ask is read from its first character to its last (one that ends in a line break is none).
#   `denial_id` must be a plain pattern from its ^ to its $ - no backslash, no (? group, no {m,n}, no repeat of a repeat: Python and
#   a browser each write those their own way - because the page and the dashboard both test a card's WHOLE id with it; and
#   `label_pattern` must be exactly the text the dashboard reads a label with (LABEL_PATTERN below): with any other the page would
#   file cards by labels the dashboard does not see. `top_labels` and `top_ask`, when the file has them, must be objects.
#   Three more, because the page and the dashboard would otherwise part ways without a word (the page falls back to its built-in
#   order or skips the step it cannot read, the dashboard's load_categories() refuses the whole file and shows no lists): `order`
#   must name the list "denials" (the denial card id rule files its cards there); `rule_order`, when the file has one, must be
#   exactly face_sheet, by_ask, by_label and denial_id, each once, in the order they are asked; and `face_sheet` - the evening
#   e-mail's own test for a face-sheet card, as data (12/7/2026: William wants the e-mail and the Insurance list to show the same
#   cards) - must be complete: a list in `order`, a sub-group label, the asks that mean yes and no (plain small-letter words, none
#   in both), four patterns each with its flags ("" or "i"), and three whole numbers for the cut. Each of the four patterns must
#   be PORTABLE: made only of what Python, a browser and PostgreSQL read the same way (letters, digits, blanks, #, \s, \b, [\s\S],
#   a plain [...] class, groups, (?= ), | ^ $ and the repeats ? * + {m,n}), because the page, the dashboard and the dashboard's
#   database question each read the same text. The pieces that decide all this - the patterns, portable(), face_sheet_problem(),
#   id_pattern_ok() and LABEL_PATTERN - are kept word for word the same as in tools/db/main_dashboard.py
#   (tools/selftest/test_main_dashboard.py fails when the two differ).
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
STEPS = ("face_sheet", "by_ask", "by_label", "denial_id")   # the four questions of the rule; `rule_order` puts them in order
ASK_WORD = re.compile(r"^[a-z][a-z0-9_-]*$")          # an ask as the face_sheet test compares it: a plain word in small letters
PORTABLE_TOKEN = re.compile(r"\\[sb]|\[\\s\\S\]|\[\^?[A-Za-z0-9 .!?:#,/&]+\]|\(\?[:=]|[()|^$]|[?*+]\??|\{[0-9]{1,3}(?:,[0-9]{1,3})?\}\??|[A-Za-z0-9 #:,/&-]")
ID_PATTERN = re.compile(r"\^[ -~]*\$")                # the denial_id pattern as every reader takes it: plain characters from its ^ to its $
LABEL_PATTERN = r"^\s*([A-Z][A-Z0-9 '&/-]*?)\s*[(:]"


def id_pattern_ok(p):
    """True when `denial_id` is a pattern Python and a browser read the same way, from an id's first character to its last: it
    starts with ^ and ends with $, holds no backslash, no (? group, no {m,n} repeat, no empty class and no repeat of a repeat
    (each reader has its own writing for those), and compiles."""
    if not (isinstance(p, str) and ID_PATTERN.fullmatch(p)) or re.search(r"\\|\(\?|\{|\[\^?\]|[*+?]\+", p):
        return False
    try:
        re.compile(p)
    except re.error:
        return False
    return True


def portable(p):
    """The pieces of a pattern that Python, a browser and PostgreSQL all read the same way, in order; None when the pattern
    holds anything else, repeats something that cannot be repeated everywhere, or does not compile."""
    if not isinstance(p, str) or not p:
        return None
    out, i, groups, last = [], 0, [], ""
    while i < len(p):
        m = PORTABLE_TOKEN.match(p, i)
        if not m:
            return None
        t = m.group(0)
        i = m.end()
        if t[0] in "?*+{":                             # a repeat: only after a letter, a class, \s or a closed plain group
            if last not in ("atom", "group") or any(int(n) > 255 for n in re.findall(r"[0-9]+", t)):
                return None
            last = "repeat"
        elif t in ("(", "(?:", "(?="):
            groups.append(t)
            last = "open"
        elif t == ")":
            if not groups:
                return None
            last = "look" if groups.pop() == "(?=" else "group"
        elif t in ("|", "^", "$", "\\b"):
            last = "mark"
        else:
            last = "atom"
        out.append(t)
    try:
        re.compile(p)
    except re.error:
        return None
    return None if groups else out


def face_sheet_problem(fs, order):
    """None when `face_sheet` is complete and every reader can use it, else a few words that say why not."""
    if not isinstance(fs, dict):
        return "`face_sheet` must be an object (the evening e-mail's test for a face-sheet card)"
    if fs.get("list") not in order:
        return "`face_sheet.list` must be a list in `order`"
    if not (isinstance(fs.get("label"), str) and 0 < len(fs["label"].strip()) <= 40):
        return "`face_sheet.label` must name the sub-group in 40 characters or fewer"
    yes, no = fs.get("ask_yes"), fs.get("ask_no")
    if not (isinstance(yes, list) and isinstance(no, list) and all(isinstance(a, str) and ASK_WORD.fullmatch(a) for a in yes + no)
            and not set(yes) & set(no)):
        return "`face_sheet.ask_yes` and `face_sheet.ask_no` must list plain small-letter words, none in both"
    head = fs.get("headline") if isinstance(fs.get("headline"), dict) else {}
    for name, part in (("words_yes", fs.get("words_yes")), ("words_no", fs.get("words_no")),
                       ("headline.prefix", head.get("prefix")), ("headline.first_sentence", head.get("first_sentence"))):
        if not (isinstance(part, dict) and portable(part.get("pattern")) and part.get("flags") in ("", "i")):
            return "`face_sheet.%s` must be a pattern every reader reads the same way, with its flags (\"\" or \"i\")" % name
    if re.compile(head["first_sentence"]["pattern"]).groups < 1:
        return "`face_sheet.headline.first_sentence` must have one group, the sentence"
    nums = [head.get(k) for k in ("cut_min", "cut_at", "max_len")]
    if not (all(isinstance(n, int) and not isinstance(n, bool) for n in nums) and 0 <= nums[0] < nums[1] <= nums[2] <= 10000 and nums[0] < 255):
        return "`face_sheet.headline` must give whole numbers with cut_min < cut_at <= max_len (cut_min under 255, max_len 10000 at most)"
    return None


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
    if not (isinstance(order, list) and order and all(isinstance(c, str) and PLAIN_NAME.fullmatch(c) and c != "all" for c in order)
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
    why = face_sheet_problem(j.get("face_sheet"), order)
    if why:
        return why
    if not id_pattern_ok(j.get("denial_id")):
        return ("`denial_id` must be a plain pattern from its ^ to its $ that Python and a browser read the same way "
                "(no backslash, no (? group, no {m,n}, no repeat of a repeat)")
    if j.get("label_pattern") != LABEL_PATTERN:
        return "`label_pattern` must be exactly the text the dashboard reads a label with: " + LABEL_PATTERN
    for key in ("top_labels", "top_ask"):
        if j.get(key) is not None and not isinstance(j[key], dict):
            return "`%s` must be an object (or be left out): the dashboard refuses the whole file otherwise" % key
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
