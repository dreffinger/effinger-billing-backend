// PLAIN ENGLISH: turns the ehpa Main Dashboard page (tools/db/main_dashboard_page.html - ONE html file, the same one that is
// published as a claude.ai page) into what this website can serve at /dashboard, without keeping a second copy of the page.
// It reads the page, checks it, and writes src/generated/dashboard-bundle.ts (git-ignored, like the hub's client bundle):
//   - the page's html with every inline <script> block moved out, in place and in order, to its own script of this site
//     (/dashboard/page-1.js, /dashboard/page-2.js ...: the site's Content-Security-Policy refuses inline scripts; one file per
//     block, so a failure in one cannot stop the other, and the block in <head> stays in <head>);
//   - the Google Fonts tags removed (the site ships no web fonts: the page's own fallback font stack is used);
//   - the site's own script (src/client/dashshim.ts, bundled here) added BEFORE the page's first script: it gives the page the
//     database it asks for - window.claude.use('db') - fed from GET /api/dash behind the site's sign-in; and a small guard
//     (src/client/dashguard.ts) added AFTER the page's last script: it speaks up when the site's own script did not arrive;
//   - the list of collections the site serves (COLLECTIONS below - the ONE place it is written): src/maindash.ts serves
//     exactly the list that is in the generated file;
//   - <meta name="robots" content="noindex,nofollow">, and the page's fingerprint (sha256) in a meta tag and as DASH_PAGE_SHA;
//   - two places on <html> the server fills in: data-auth-url and data-idle-minutes (src/maindash.ts escapes both).
// It REFUSES (exit 1, one sentence per problem, nothing written) a page that holds anything the site would break or silently
// change: an inline event handler, a javascript: address, <script src>, <iframe>, <object>, <embed>, <base>, <form>, an outside
// resource other than the Google Fonts tags (also one named in a stylesheet outside url(...) or set by the script), eval( or
// new Function(, HTML written from text, a network call of its own, a use of window.claude other than use('db'), a database call
// other than .collection(name).orderBy('at','desc').limit(1).onSnapshot(next, error), a collection the site does not serve (a
// name that is not written as a text is followed back to the page's own list; one that cannot be followed is refused), an
// answer read in a way the site's answer does not offer (OFFER below), a <script> where a browser and this bundler could read
// the page differently (inside <svg>, <math> or <template>, written "<script/>", or the text "<script" inside a comment, an
// attribute or a block of text), a script that names, as a text, something that belongs to the site (SITE_KEYS below), or -
// /dashboard is public - a claude.ai address, an e-mail address or a dollar figure written into the page. Before anything is
// written the bundler also checks its own work: the html it made must hold exactly the site's script tags, in order and empty,
// and no other.
// Reads: the page (--page <path>, else the environment's DASH_PAGE, else <repository>/tools/db/main_dashboard_page.html) and
// src/client/dashshim.ts and src/client/dashguard.ts with what they import. Writes: src/generated/dashboard-bundle.ts (or
// --out <path>; --check writes nothing). Never touches: the page itself, Neon, the network, the practice database.
// scripts/bundle-function.mjs asks this file (builtProblem) whether that generated file is there, whole and made from the page as
// it is now, and refuses to bundle the Function when it is not - so a deploy can never carry a missing or an older page unnoticed.
// Run: node scripts/bundle-dashboard.mjs [--page <path>] [--out <path>] [--check]      (npm run build:dashboard)
import { build } from "esbuild";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const repo = resolve(root, "..", "..");
export const DEFAULT_PAGE = resolve(repo, "tools/db/main_dashboard_page.html");
export const DEFAULT_OUT = resolve(root, "src/generated/dashboard-bundle.ts");
export const SHIM_PATH = "/dashboard/shim.js";
export const GUARD_PATH = "/dashboard/guard.js";
export const scriptPath = (n) => "/dashboard/page-" + n + ".js";
// The collections the site serves - written HERE and nowhere else: this file puts the list into the generated bundle
// (DASH_COLLECTIONS), src/maindash.ts asks the database for exactly that list, and a page that asks for any other name is refused.
export const COLLECTIONS = ["status", "series", "lists", "amd", "cred"];
// What belongs to the site in the browser and a script of the page may not name: the storage keys of the home page and of the
// session (the page shares the browser's storage with them), the session's channel, the sign-in client's own note, the mark the
// site's script leaves on <html>, and (12/10/2026) the id of the one link the site's script adds to the page's header - the
// Applications link, the way to the practice's other applications. The rule looks at the texts a script of the page holds (a
// storage key it reads, an id it asks the document for); the same name written in the page's markup or its style sheet is not
// looked for. tools/selftest/test_ehpadb_app.py checks this list against the site's source.
export const SITE_KEYS = ["ehpa-palette", "ehpa-win", "ehpa-feed-win", "ehpa-recon-filter", "ehpa-db-coll", "ehpa-signout-pending", "ehpa-session", "better-auth.message", "data-ehpa-shim", "ehpa-apps"];
// What an answer of the site offers the page (src/client/dashshim.ts builds exactly this; scripts/test-maindash.mjs holds the two
// together). A page that reads anything else off an answer would wait for ever on the site, so it is refused here.
export const OFFER = {
  answer: ["docs", "size", "empty", "metadata", "forEach", "docChanges"],
  document: ["id", "exists", "metadata", "data", "get"],
  change: ["type", "doc", "oldIndex", "newIndex"],
  metadata: ["fromCache", "hasPendingWrites"],
};
const OFFER_WORDS = "an answer offers docs, size, empty, metadata, forEach(...) and docChanges(); a document id, exists, metadata, data() and get(field); a change type, doc, oldIndex and newIndex; metadata fromCache and hasPendingWrites";
const OFFER_NAME = { answer: "the answer", document: "a document of the answer", change: "a change of the answer", metadata: "the answer's metadata" };
const tagFor = (path) => '<script src="' + path + '"></script>';
const SERVED = ".collection(name).orderBy('at','desc').limit(1).onSnapshot(next, error)";

// ---- reading the html: tags, attributes and the raw text inside <script> and <style> ------------------------------------------------
const RAW_TEXT = new Set(["script", "style", "textarea", "title", "xmp", "noembed", "noframes", "noscript"]);
const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", colon: ":", tab: "\t", newline: "\n", sol: "/", lpar: "(", rpar: ")", nbsp: " " };
const decode = (s) => s.replace(/&(#[xX][0-9a-fA-F]+|#[0-9]+|[A-Za-z]+);?/g, (m, k) => {
  if (k[0] === "#") { const n = /^#[xX]/.test(k) ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10); return n > 0 && n < 0x110000 ? String.fromCodePoint(n) : m; }
  return ENTITIES[k.toLowerCase()] ?? m; });

function readStartTag(html, lt) {
  const n = html.length; let i = lt + 1;
  while (i < n && !/[\s/>]/.test(html[i])) i++;
  const name = html.slice(lt + 1, i).toLowerCase(), attrs = [];
  for (;;) {
    while (i < n && /\s/.test(html[i])) i++;
    if (i >= n) return null;                                                   // the tag never closes
    if (html[i] === ">") return { name, attrs, end: i + 1 };
    if (html[i] === "/") { i++; continue; }
    const a0 = i; while (i < n && !/[\s/>=]/.test(html[i])) i++;
    if (i === a0) { i++; continue; }
    const aName = html.slice(a0, i).toLowerCase(); let value = "", j = i;
    while (j < n && /\s/.test(html[j])) j++;
    if (html[j] === "=") {
      j++; while (j < n && /\s/.test(html[j])) j++;
      const q = html[j];
      if (q === '"' || q === "'") { const e = html.indexOf(q, j + 1); if (e < 0) return null; value = html.slice(j + 1, e); i = e + 1; }
      else { const v0 = j; while (j < n && !/[\s>]/.test(html[j])) j++; value = html.slice(v0, j); i = j; }
    }
    attrs.push({ name: aName, value: decode(value) });
  }
}

// every tag of the document, in order: { name, attrs, start, end, foreign, inert, slash } and, for the raw-text elements,
// bodyStart / bodyEnd / close. Read the way a browser reads html, so that the bundler and the browser agree on where a script is:
//   - a comment ends at "-->" and also at "--!>"; "<!-->" and "<!--->" are whole (empty) comments;
//   - a raw-text element (script, style, title ...) runs to its closing tag also when its start tag is written "<script/>" -
//     html has no self-closing script (slash: true marks such a start tag);
//   - inside <svg> and <math> the rules are different (no raw text, "/>" does close a tag): foreign: true marks a tag found there;
//   - inside <template> nothing runs: inert: true marks a tag found there.
// stray: every </script> and </style> that closes nothing (the sign of a block that was ended early by one written inside it).
function scanHtml(html) {
  const tags = [], broken = [], stray = []; let i = 0, foreign = 0, inert = 0; const n = html.length;
  while (i < n) {
    const lt = html.indexOf("<", i); if (lt < 0) break;
    if (html.startsWith("<!--", lt)) {
      const a = html.indexOf("-->", lt + 2), b = html.indexOf("--!>", lt + 4);
      const e = a >= 0 && (b < 0 || a < b) ? a + 3 : b >= 0 ? b + 4 : -1;
      if (e < 0) { broken.push({ at: lt, what: "a comment that is opened here never closes" }); break; }
      i = e; continue;
    }
    const c = html[lt + 1] || "";
    if (c === "/") {
      const m = /^<\/([a-zA-Z][a-zA-Z0-9]*)(?=[\s/>])/.exec(html.slice(lt, lt + 16)), name = m ? m[1].toLowerCase() : "";
      if (name === "svg" || name === "math") { if (foreign > 0) foreign--; }
      else if (name === "template") { if (inert > 0) inert--; }
      else if ((name === "script" || name === "style") && !foreign) stray.push({ at: lt, name });
      const e = html.indexOf(">", lt); i = e < 0 ? n : e + 1; continue;
    }
    if (c === "!" || c === "?") { const e = html.indexOf(">", lt); i = e < 0 ? n : e + 1; continue; }
    if (!/[a-zA-Z]/.test(c)) { i = lt + 1; continue; }
    const tag = readStartTag(html, lt);
    if (!tag) { broken.push({ at: lt, what: "a tag that is opened here never closes" }); break; }
    const slash = html[tag.end - 2] === "/";
    const t = { name: tag.name, attrs: tag.attrs, start: lt, end: tag.end, foreign: foreign > 0, inert: inert > 0, slash };
    if ((t.name === "svg" || t.name === "math") && !slash) foreign++;
    if (t.name === "template" && !t.foreign) inert++;
    // raw text: everything up to the closing tag is the element's text. Inside <svg> / <math> only <style> is read that way
    // here, so that its stylesheet is still checked.
    if (RAW_TEXT.has(t.name) && (!t.foreign || (t.name === "style" && !slash))) {
      const close = new RegExp("</" + t.name + "(?=[\\s/>])", "ig"); close.lastIndex = tag.end;
      const m = close.exec(html);
      if (!m) { broken.push({ at: lt, what: "<" + t.name + "> is never closed" }); tags.push(t); break; }
      const gt = html.indexOf(">", m.index);
      t.bodyStart = tag.end; t.bodyEnd = m.index; t.close = gt < 0 ? n : gt + 1;
      i = t.close;
    } else i = tag.end;
    tags.push(t);
  }
  return { tags, broken, stray };
}

// ---- the rules -------------------------------------------------------------------------------------------------------------------------
const FONT_HOSTS = new Set(["fonts.googleapis.com", "fonts.gstatic.com"]);
const REFUSED_TAGS = { iframe: "a frame", frame: "a frame", frameset: "a frame set", object: "a plug-in object", embed: "an embedded plug-in", applet: "an applet", portal: "a portal",
  base: "a <base> address (the site's policy is base-uri 'none')", form: "a form (the page has nowhere to send one)", plaintext: "a <plaintext> tag (a browser reads everything after it as text)" };
const URL_ATTRS = new Set(["src", "srcset", "href", "xlink:href", "action", "formaction", "poster", "data", "background", "ping", "manifest", "codebase", "cite", "longdesc", "imagesrcset", "icon"]);
const squash = (v) => v.replace(/[\u0000- ]+/g, "");
const isJsUrl = (v) => /^javascript:/i.test(squash(v));
const hostOf = (v) => { const m = /^(?:https?:)?\/\/([^/?#\s]+)/i.exec(v.trim()); return m ? m[1].toLowerCase().replace(/^[^@]*@/, "").replace(/:\d+$/, "") : ""; };
const short = (s, n = 70) => { const t = String(s).replace(/\s+/g, " ").trim(); return t.length > n ? t.slice(0, n - 1) + "…" : t; };
// an address of a claude.ai page, a Drive folder or a scheduled task: the public shell must name none (the links come from the data)
const PRIVATE_ADDRESS = /(?:https?:)?\/\/(?:[\w-]+\.)*claude\.ai(?![\w.-])|(?<![\w.-])claude\.ai\/[\w-]|drive\.google\.com|\btrig_0[A-Za-z0-9]+/gi;
// what reads as an e-mail address, and a dollar sign with a figure after it: /dashboard is public, so neither may be written into
// the page. The address is looked for around each "@", a few letters either way (one pattern over the whole page would crawl
// through a long picture carried inside it).
const DOLLAR_FIGURE = /\$\s?[0-9]/g;
function mailAddresses(html) {
  const out = [];
  for (let at = html.indexOf("@"); at >= 0; at = html.indexOf("@", at + 1)) {
    let a = at; while (a > 0 && at - a < 64 && /[A-Za-z0-9._%+-]/.test(html[a - 1])) a--;
    const m = a < at ? /^(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}/.exec(html.slice(at + 1, at + 256)) : null;
    if (m) out.push({ index: a, text: html.slice(a, at + 1) + m[0] });
  }
  return out;
}
const OUTSIDE = /^\s*(?:https?:)?\/\//i;

function cssProblems(css) {
  const out = [];
  if (/@import\b/i.test(css)) out.push("pulls in another stylesheet with @import");
  for (const m of css.matchAll(/url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\s*\)/gi)) {
    const v = (m[1] ?? m[2] ?? m[3] ?? "").trim();
    if (v.startsWith("#") || /^data:image\//i.test(v)) continue;
    out.push('loads "' + short(v, 50) + '" with url(...)');
  }
  // an address outside url(...): image-set("https://...") and the like load it all the same
  const rest = css.replace(/\/\*[\s\S]*?\*\//g, " ").replace(/url\(\s*(?:"[^"]*"|'[^']*'|[^)]*)\s*\)/gi, " ");
  const m = /(?:https?:)?\/\/[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+[^\s"');,]*/i.exec(rest);
  if (m) out.push('names the address "' + short(m[0], 50) + '" outside url(...)');
  return out;
}

let tsLib = null;
function typescript() {
  if (!tsLib) { try { tsLib = createRequire(import.meta.url)("typescript"); } catch { throw new Error("bundle-dashboard: the typescript package is missing (it reads the page's scripts) - run `npm ci` in apps/ehpadb"); } }
  return tsLib;
}

// one inline script block: what it may not do, and whether it reads the database the way the site serves it
function checkScript(text, blockNo, lineBase, say, facts) {
  const ts = typescript(), K = ts.SyntaxKind;
  const sf = ts.createSourceFile("page-" + blockNo + ".js", text, ts.ScriptTarget.ES2022, true, ts.ScriptKind.JS);
  const lineAt = (pos) => lineBase + sf.getLineAndCharacterOfPosition(pos).line;
  const bad = sf.parseDiagnostics || [];
  if (bad.length) { facts.unread++; say(lineAt(bad[0].start ?? 0), "script block " + blockNo + " does not read as JavaScript (" + short(ts.flattenDiagnosticMessageText(bad[0].messageText, " ")) + ")"); return; }
  const P = (node, sentence) => say(lineAt(node.getStart(sf)), sentence);
  const isStr = (e) => !!e && (ts.isStringLiteral(e) || ts.isNoSubstitutionTemplateLiteral(e));
  const nameOf = (e) => (ts.isPropertyAccessExpression(e) ? e.name.text : ts.isElementAccessExpression(e) && isStr(e.argumentExpression) ? e.argumentExpression.text : null);
  const isAccess = (e) => !!e && (ts.isPropertyAccessExpression(e) || ts.isElementAccessExpression(e));
  const isFn = (e) => !!e && (ts.isFunctionExpression(e) || ts.isArrowFunction(e));
  const calleeName = (call) => (ts.isIdentifier(call.expression) ? call.expression.text : isAccess(call.expression) ? nameOf(call.expression) : null);
  const outer = (node) => { let n = node; while (n.parent && ts.isParenthesizedExpression(n.parent)) n = n.parent; return n; };   // (x) counts as x
  const inner = (e) => { while (e && ts.isParenthesizedExpression(e)) e = e.expression; return e; };
  const src = (node) => short(node.getText(sf), 40);

  // -- whose name is it: every variable, parameter and function of the block, by the function it lives in. (A let inside a
  //    block counts for its whole function; two of one name in one function cannot be told apart, so such a name is not followed.)
  const fnOf = (node) => { let n = node.parent; while (n && !ts.isFunctionLike(n) && !ts.isSourceFile(n)) n = n.parent; return n || sf; };
  const declared = new Map();
  const declare = (owner, name, decl) => { let m = declared.get(owner); if (!m) declared.set(owner, (m = new Map())); if (!m.has(name)) m.set(name, []); m.get(name).push(decl); };
  const collect = (node) => {
    if ((ts.isVariableDeclaration(node) || ts.isBindingElement(node)) && ts.isIdentifier(node.name)) declare(fnOf(node), node.name.text, node);
    else if (ts.isParameter(node) && ts.isIdentifier(node.name)) declare(node.parent, node.name.text, node);
    else if ((ts.isFunctionDeclaration(node) || ts.isClassDeclaration(node)) && node.name) declare(fnOf(node), node.name.text, node);
    ts.forEachChild(node, collect);
  };
  collect(sf);
  const declOf = (id) => {
    for (let f = fnOf(id); f; f = ts.isSourceFile(f) ? null : fnOf(f)) {
      const list = declared.get(f) && declared.get(f).get(id.text);
      if (list) return list.length === 1 ? list[0] : null;
    }
    return null;
  };
  const isUse = (n) => {                                                        // a name that stands for its value (not x.NAME, not { NAME: ... })
    const p = n.parent;
    if (ts.isPropertyAccessExpression(p) && p.name === n) return false;
    if (ts.isBindingElement(p)) return p.initializer === n;
    if ((ts.isPropertyAssignment(p) || ts.isMethodDeclaration(p) || ts.isVariableDeclaration(p) || ts.isParameter(p) || ts.isFunctionDeclaration(p) || ts.isFunctionExpression(p) || ts.isClassDeclaration(p)) && p.name === n) return false;
    return !(ts.isLabeledStatement(p) || ts.isBreakStatement(p) || ts.isContinueStatement(p));
  };
  const refs = new Map();
  const refsOf = (decl) => {
    if (refs.has(decl)) return refs.get(decl);
    const name = decl.name.text, out = [];
    const walk = (n) => { if (ts.isIdentifier(n) && n.text === name && isUse(n) && declOf(n) === decl) out.push(n); ts.forEachChild(n, walk); };
    walk(sf); refs.set(decl, out); return out;
  };
  const isWrite = (node) => {                                                   // x = ..., x += ..., x++, for (x of ...), [x] = ...
    let me = outer(node), p = me.parent;
    while (p && (ts.isArrayLiteralExpression(p) || ts.isObjectLiteralExpression(p) || ts.isPropertyAssignment(p) || ts.isShorthandPropertyAssignment(p) || ts.isSpreadElement(p) || ts.isSpreadAssignment(p))) {
      const up = outer(p), q = up.parent;
      if (q && ts.isBinaryExpression(q) && q.left === up && q.operatorToken.kind === K.EqualsToken) return true;
      me = up; p = q;
    }
    me = outer(node); p = me.parent;
    if (ts.isBinaryExpression(p) && p.left === me && p.operatorToken.kind >= K.FirstAssignment && p.operatorToken.kind <= K.LastAssignment) return true;
    if ((ts.isPrefixUnaryExpression(p) || ts.isPostfixUnaryExpression(p)) && (p.operator === K.PlusPlusToken || p.operator === K.MinusMinusToken)) return true;
    return (ts.isForInStatement(p) || ts.isForOfStatement(p)) && p.initializer === me;
  };
  const unchanged = (decl) => refsOf(decl).every((r) => !isWrite(r));

  // -- which texts a value can be (the name handed to .collection(...)): a Set of them, or null when that cannot be told
  const LOOPS = new Set(["forEach", "map", "filter", "some", "every", "find", "findIndex", "flatMap"]);
  const READS = new Set([...LOOPS, "indexOf", "lastIndexOf", "includes", "length", "slice", "join", "concat", "keys", "values", "entries", "reduce", "reduceRight", "at"]);
  const union = (sets) => { const out = new Set(); for (const s of sets) { if (!s) return null; for (const x of s) out.add(x); } return out; };
  const busy = new Set();                                                       // what is being followed right now: a name that leads back to itself is given up
  const follow = (key, fn) => { if (busy.has(key) || busy.size > 20) return null; busy.add(key); try { return fn(); } finally { busy.delete(key); } };
  // a list that is only read: list.forEach(...), list[i], for (x of list), [...list] - never changed, never handed on
  const onlyRead = (decl) => refsOf(decl).every((r) => {
    const me = outer(r), p = me.parent;
    if (isAccess(p) && p.expression === me) {
      if (isWrite(p) || ts.isDeleteExpression(outer(p).parent)) return false;
      const m = nameOf(p);
      return m === null ? ts.isElementAccessExpression(p) : READS.has(m);
    }
    return (ts.isForOfStatement(p) && p.expression === me) || ts.isSpreadElement(p);
  });
  // what a parameter is handed: { value } for every call of its function by name, { each: list } when the function is the one
  // handed to list.forEach( and the like; null when that cannot be told (the function is kept, passed on or called another way)
  const given = (param) => {
    const fn = param.parent, i = fn.parameters.indexOf(param);
    if (param.dotDotDotToken || i < 0) return null;
    const loop = (node) => { const me = outer(node), call = me.parent;
      return ts.isCallExpression(call) && call.arguments[0] === me && isAccess(call.expression) && LOOPS.has(nameOf(call.expression) || "") ? call : null; };
    let named = null;
    if (ts.isFunctionDeclaration(fn) && fn.name) named = fn;
    else if (isFn(fn)) { const v = outer(fn).parent; if (ts.isVariableDeclaration(v) && v.initializer === outer(fn) && ts.isIdentifier(v.name)) named = v; }
    if (!named) { const call = isFn(fn) ? loop(fn) : null; return call && i === 0 ? [{ each: call.expression.expression }] : null; }
    if (declOf(named.name) !== named || !unchanged(named)) return null;
    const out = [];
    for (const r of refsOf(named)) {
      const me = outer(r), p = me.parent;
      if (ts.isCallExpression(p) && p.expression === me) {
        if (p.arguments.length <= i || p.arguments.some((a) => ts.isSpreadElement(a))) return null;
        out.push({ value: p.arguments[i] }); continue;
      }
      const call = loop(r);
      if (!call || i !== 0) return null;
      out.push({ each: call.expression.expression });
    }
    return out;
  };
  const elementsOf = (e0) => {
    const e = inner(e0);
    if (ts.isArrayLiteralExpression(e)) return union(e.elements.map((x) => (ts.isSpreadElement(x) ? elementsOf(x.expression) : ts.isOmittedExpression(x) ? null : namesOf(x))));
    if (!ts.isIdentifier(e)) return null;
    const d = declOf(e);
    if (!d || !onlyRead(d)) return null;
    return follow(d, () => {
      if (ts.isVariableDeclaration(d)) return d.initializer && !ts.isForOfStatement(d.parent.parent) && !ts.isForInStatement(d.parent.parent) ? elementsOf(d.initializer) : null;
      if (ts.isParameter(d)) { const g = given(d); return g && g.every((x) => x.value) ? union(g.map((x) => elementsOf(x.value))) : null; }
      return null;
    });
  };
  const namesOf = (e0) => {
    const e = inner(e0);
    if (isStr(e)) return new Set([e.text]);
    if (ts.isConditionalExpression(e)) return union([namesOf(e.whenTrue), namesOf(e.whenFalse)]);
    if (ts.isBinaryExpression(e) && (e.operatorToken.kind === K.BarBarToken || e.operatorToken.kind === K.QuestionQuestionToken)) return union([namesOf(e.left), namesOf(e.right)]);
    if (ts.isElementAccessExpression(e)) return elementsOf(e.expression);
    if (!ts.isIdentifier(e)) return null;
    const d = declOf(e);
    if (!d || !unchanged(d)) return null;
    return follow(d, () => {
      if (ts.isVariableDeclaration(d)) {
        const loop = d.parent.parent;                                           // for (const x of list): one of the list's texts
        if (ts.isForOfStatement(loop) && loop.initializer === d.parent) return elementsOf(loop.expression);
        return d.initializer && !ts.isForInStatement(loop) ? namesOf(d.initializer) : null;
      }
      if (ts.isParameter(d)) { const g = given(d); return g ? union(g.map((x) => (x.each ? elementsOf(x.each) : namesOf(x.value)))) : null; }
      return null;
    });
  };

  // -- what the page does with an answer: it may read only what the site's answer offers (OFFER)
  const judged = new Set();
  const judgeAnswer = (h0) => {
    let h = inner(h0);
    if (h && ts.isIdentifier(h)) { const d = declOf(h); h = d && ts.isFunctionDeclaration(d) ? d : d && ts.isVariableDeclaration(d) && d.initializer ? inner(d.initializer) : null; }
    if (!h || !(isFn(h) || ts.isFunctionDeclaration(h)) || !h.body || !h.parameters.length || !ts.isIdentifier(h.parameters[0].name) || judged.has(h)) return;
    judged.add(h);
    const role = new Map([[h.parameters[0], "answer"]]);                        // declaration -> answer | docs | document | changes | change | metadata
    const within = (d) => { for (let n = d; n; n = n.parent) if (n === h) return true; return false; };
    const roleOf = (e0) => {
      const e = inner(e0);
      if (!e) return undefined;
      if (ts.isIdentifier(e)) { const d = declOf(e); return d ? role.get(d) : undefined; }
      if (ts.isBinaryExpression(e)) {
        const op = e.operatorToken.kind;
        if (op === K.AmpersandAmpersandToken || op === K.EqualsToken) return roleOf(e.right);
        return op === K.BarBarToken || op === K.QuestionQuestionToken ? roleOf(e.left) || roleOf(e.right) : undefined;
      }
      if (ts.isConditionalExpression(e)) return roleOf(e.whenTrue) || roleOf(e.whenFalse);
      if (ts.isCallExpression(e)) return isAccess(e.expression) && nameOf(e.expression) === "docChanges" && roleOf(e.expression.expression) === "answer" ? "changes" : undefined;
      if (!isAccess(e)) return undefined;
      const r = roleOf(e.expression), m = nameOf(e);
      if (r === "answer") return m === "docs" ? "docs" : m === "metadata" ? "metadata" : undefined;
      if (r === "docs") return m === null ? "document" : undefined;             // docs[0], docs[i]
      if (r === "changes") return m === null ? "change" : undefined;
      if (r === "document") return m === "metadata" ? "metadata" : undefined;
      return r === "change" && m === "doc" ? "document" : undefined;
    };
    let grew = true;
    const learn = (n) => {
      const set = (d, r) => { if (d && r && !role.has(d) && within(d)) { role.set(d, r); grew = true; } };
      if (ts.isVariableDeclaration(n) && n.initializer && ts.isIdentifier(n.name)) set(n, roleOf(n.initializer));
      else if (ts.isBinaryExpression(n) && n.operatorToken.kind === K.EqualsToken && ts.isIdentifier(n.left)) set(declOf(n.left), roleOf(n.right));
      else if (ts.isCallExpression(n) && isAccess(n.expression) && LOOPS.has(nameOf(n.expression) || "")) {
        const on = roleOf(n.expression.expression), cb = inner(n.arguments[0]);
        const each = on === "docs" || (on === "answer" && nameOf(n.expression) === "forEach") ? "document" : on === "changes" ? "change" : undefined;
        if (each && isFn(cb) && cb.parameters[0] && ts.isIdentifier(cb.parameters[0].name)) set(cb.parameters[0], each);
      }
      ts.forEachChild(n, learn);
    };
    for (let round = 0; grew && round < 6; round++) { grew = false; learn(h.body); }
    const judge = (n) => {
      if (isAccess(n)) {
        const r = roleOf(n.expression), m = nameOf(n);
        if (m !== null && OFFER[r] && !OFFER[r].includes(m)) P(n, "reads ." + m + " of " + OFFER_NAME[r] + " - the site's answer does not offer it, so on the site the page would wait for ever (" + OFFER_WORDS + ")");
      }
      ts.forEachChild(n, judge);
    };
    judge(h.body);
  };

  // -- pass 1: every .collection(...) must be the start of exactly the served chain
  const served = new Set(), reported = new Set();
  const chainOf = (call) => {
    const links = []; let cur = call;
    for (;;) {
      const o = outer(cur), p = o.parent;
      if (isAccess(p) && p.expression === o && ts.isCallExpression(p.parent) && p.parent.expression === p) { links.push({ name: nameOf(p) ?? "[...]", call: p.parent }); cur = p.parent; }
      else return { links, loose: isAccess(p) && p.expression === o ? nameOf(p) ?? "[...]" : null };
    }
  };
  const judgeChain = (call) => {
    const { links, loose } = chainOf(call), [l1, l2, l3, l4] = links;
    links.forEach((l) => reported.add(l.call));
    const arg = call.arguments[0];
    if (call.arguments.length !== 1) return "calls .collection(...) with " + call.arguments.length + " values";
    if (isStr(arg) && !COLLECTIONS.includes(arg.text)) return 'asks for the collection "' + short(arg.text, 30) + '" - the site serves ' + COLLECTIONS.join(", ");
    if (!l1) return ".collection(...) is " + (loose ? "followed by ." + loose : "not followed by .orderBy('at','desc')");
    if (l1.name !== "orderBy") return ".collection(...) is followed by ." + l1.name + "(...)";
    const [f, d] = l1.call.arguments;
    if (l1.call.arguments.length !== 2 || !isStr(f) || !isStr(d) || f.text !== "at" || d.text !== "desc") return "orders by (" + l1.call.arguments.map(src).join(", ") + ") instead of ('at','desc')";
    if (!l2) return ".orderBy('at','desc') is " + (loose ? "followed by ." + loose : "not followed by .limit(1)");
    if (l2.name !== "limit") return ".orderBy('at','desc') is followed by ." + l2.name + "(...)";
    const lim = l2.call.arguments[0];
    if (l2.call.arguments.length !== 1 || !ts.isNumericLiteral(lim) || Number(lim.text) !== 1) return "asks for limit(" + l2.call.arguments.map(src).join(", ") + ") instead of limit(1)";
    if (!l3) return ".limit(1) is " + (loose ? "followed by ." + loose : "not followed by .onSnapshot(...)");
    if (l3.name !== "onSnapshot") return "ends in ." + l3.name + "(...) instead of .onSnapshot(next, error)";
    const n = l3.call.arguments.length;
    if (n < 1 || n > 2 || ts.isObjectLiteralExpression(l3.call.arguments[0])) return "calls .onSnapshot(...) with something other than (next) or (next, error)";
    if (l4) return ".onSnapshot(...) is followed by ." + l4.name + "(...)";
    // the name: a text, or something the bundler can follow back to texts - each one a collection the site serves
    const names = namesOf(arg);
    if (!names) return "asks for a collection by a name the bundler cannot follow back to a text (" + src(arg) + ") - write the name as a text, or take it from a plain list of texts that nothing changes, so that the build can tell the site serves it";
    const off = [...names].filter((x) => !COLLECTIONS.includes(x));
    if (off.length) return 'asks for the collection "' + short(off[0], 30) + '" (it reaches .collection(...) through ' + src(arg) + ") - the site serves " + COLLECTIONS.join(", ");
    names.forEach((x) => facts.asked.add(x));
    [l1, l2, l3].forEach((l) => served.add(l.call));
    facts.chains++;
    judgeAnswer(l3.call.arguments[0]);
    return "";
  };
  const pass1 = (node) => {
    if (ts.isCallExpression(node) && isAccess(node.expression) && nameOf(node.expression) === "collection") {
      facts.tried++;
      const why = judgeChain(node);
      if (why) P(node, "a database call outside what the site serves: " + why + " (served: " + SERVED + ")");
    }
    ts.forEachChild(node, pass1);
  };
  pass1(sf);

  // -- pass 2: everything else
  const QUERY = new Set(["orderBy", "limit", "onSnapshot", "where", "doc", "collectionGroup", "startAfter", "startAt", "endAt", "endBefore", "limitToLast", "withConverter", "runTransaction", "batch"]);
  const NETWORK = new Set(["fetch", "XMLHttpRequest", "WebSocket", "EventSource", "Worker", "SharedWorker", "importScripts", "sendBeacon"]);
  const MADE = new Set(["script", "iframe", "frame", "object", "embed", "base", "form", "link", "meta"]);
  const LOADS = new Set(["src", "srcset", "poster"]);                           // what makes a browser fetch (a link's href does not)
  const isDb = (e) => (ts.isIdentifier(e) && e.text === "db") || (isAccess(e) && nameOf(e) === "db");
  const textOf = (e) => (isStr(e) ? e.text : e && ts.isTemplateExpression(e) ? e.head.text : null);
  const outside = (node, how, v) => P(node, how + ' the outside address "' + short(v, 40) + "\" - the site serves only what is inside the page (a picture as data:), and its Content-Security-Policy would silently refuse the rest");

  // is a value only tested for being there (never kept, never handed on)?
  const tested = (node) => {
    for (let me = outer(node); ;) {
      const p = me.parent;
      if (ts.isTypeOfExpression(p)) return true;
      if (ts.isPrefixUnaryExpression(p) && p.operator === K.ExclamationToken) return true;
      if ((ts.isConditionalExpression(p) && p.condition === me) || ((ts.isIfStatement(p) || ts.isWhileStatement(p) || ts.isDoStatement(p)) && p.expression === me) || (ts.isForStatement(p) && p.condition === me)) return true;
      if (!ts.isBinaryExpression(p)) return false;
      const op = p.operatorToken.kind;
      if ([K.EqualsEqualsEqualsToken, K.ExclamationEqualsEqualsToken, K.EqualsEqualsToken, K.ExclamationEqualsToken].includes(op)) return true;
      if (op === K.AmpersandAmpersandToken && p.left === me) return true;
      if (op !== K.AmpersandAmpersandToken && op !== K.BarBarToken) return false;
      me = outer(p);                                                            // a && X, X || b: the value goes on - judged where it lands
    }
  };
  // window.claude: only tested for being there, or asked for use('db')
  const judgeClaude = (node) => {
    const me = outer(node), p = me.parent;
    if (tested(node)) return;
    if (isAccess(p) && p.expression === me) {
      const m = nameOf(p) ?? "[...]", use = outer(p), q = use.parent;
      if (m === "use") {
        if (tested(p)) return;
        if (ts.isCallExpression(q) && q.expression === use) {
          if (q.arguments.length === 1 && isStr(q.arguments[0]) && q.arguments[0].text === "db") { facts.useDb++; return; }
          return P(q, "asks window.claude for use(" + q.arguments.map(src).join(", ") + ") - on the site the page gets use('db') and nothing else");
        }
        return P(p, "reads window.claude.use without calling it (it is kept or handed on) - on the site the page may test it (typeof window.claude.use==='function') or call use('db'), nothing else");
      }
      return P(p, "uses window.claude." + m + " - on the site the page gets window.claude.use('db') and nothing else");
    }
    P(node, "uses window.claude for something other than use('db') (it is stored, passed on or changed)");
  };

  const pass2 = (node) => {
    if (ts.isCallExpression(node) || ts.isNewExpression(node)) {
      const name = calleeName(node), a0 = node.arguments && node.arguments[0], a1 = node.arguments && node.arguments[1];
      if (name === "eval" && (ts.isIdentifier(node.expression) || isAccess(node.expression))) P(node, "calls eval( - the site's Content-Security-Policy refuses code made from text");
      else if (name === "Function") P(node, "builds code from text with new Function( - the site's Content-Security-Policy refuses it");
      else if ((name === "setTimeout" || name === "setInterval") && a0 && (isStr(a0) || ts.isTemplateExpression(a0))) P(node, "hands " + name + " its code as text - the site's Content-Security-Policy refuses it");
      else if (name && NETWORK.has(name)) P(node, "makes a network call of its own (" + name + ") - on the site the page reads through window.claude.use('db') only");
      else if (name === "write" || name === "writeln") { if (isAccess(node.expression) && ts.isIdentifier(node.expression.expression) && node.expression.expression.text === "document") P(node, "writes HTML from text with document." + name + "( - the page must build what it shows with textContent and DOM methods"); }
      else if (name === "insertAdjacentHTML" || name === "setHTMLUnsafe" || name === "createContextualFragment") P(node, "writes HTML from text with " + name + "( - the page must build what it shows with textContent and DOM methods");
      else if (name === "createElement" && a0 && isStr(a0) && MADE.has(a0.text.toLowerCase())) P(node, "creates a <" + a0.text.toLowerCase() + "> element - the site refuses it in the page's html, so the script may not add one either");
      else if (name === "setAttribute" && a0 && isStr(a0) && /^on/i.test(a0.text)) P(node, 'sets the event handler "' + a0.text + '" as text - the site\'s Content-Security-Policy would silently switch it off');
      else if (name === "setAttribute" && a0 && isStr(a0) && LOADS.has(a0.text.toLowerCase()) && textOf(a1) !== null && OUTSIDE.test(textOf(a1))) outside(node, 'sets "' + a0.text + '" to', textOf(a1));
      else if (ts.isCallExpression(node) && isAccess(node.expression) && name && QUERY.has(name) && !served.has(node) && !reported.has(node))
        P(node, "a database call outside what the site serves: ." + name + "(...) away from the served chain (served: " + SERVED + ")");
    }
    if (node.kind === K.ImportKeyword && node.parent && ts.isCallExpression(node.parent)) P(node, "loads more code with import( - the page must stay one file");
    if (ts.isBinaryExpression(node) && [K.EqualsToken, K.PlusEqualsToken].includes(node.operatorToken.kind) && isAccess(node.left)) {
      const m = nameOf(node.left), v = textOf(node.right);
      if (m === "innerHTML" || m === "outerHTML" || m === "srcdoc") P(node, "writes HTML from text into ." + m + " - the page must build what it shows with textContent and DOM methods");
      else if (m && /^on[a-z]+$/.test(m) && (isStr(node.right) || ts.isTemplateExpression(node.right))) P(node, 'sets the event handler "' + m + '" as text - the site\'s Content-Security-Policy would silently switch it off');
      else if (m && LOADS.has(m) && v !== null && OUTSIDE.test(v)) outside(node, "sets ." + m + " to", v);
    }
    if ((isStr(node) || node.kind === K.TemplateHead) && isJsUrl(node.text || "")) P(node, "holds a javascript: address - the site's Content-Security-Policy would silently switch it off");
    if (isStr(node) && SITE_KEYS.includes(node.text)) P(node, 'names "' + node.text + '" - that name belongs to the site (a storage key of the home page or of the session, its channel, its mark on <html>, or the link it adds to the page\'s header); the page shares the browser with the site and must use a name of its own');
    if (ts.isPropertyAccessExpression(node) && node.name.text === "ehpaShim") P(node, "reaches for the site's mark on <html> (dataset.ehpaShim) - the site's own script sets it, the page must leave it alone");
    if (isAccess(node) && isDb(node.expression) && nameOf(node) !== "collection")
      P(node,"a database call outside what the site serves: db." + (nameOf(node) ?? "[...]") + " (served: db" + SERVED + ")");
    if (isAccess(node) && nameOf(node) === "claude") judgeClaude(node);
    else if (ts.isIdentifier(node) && node.text === "claude") {
      const p = node.parent;
      const isName = (ts.isPropertyAccessExpression(p) && p.name === node) || ((ts.isPropertyAssignment(p) || ts.isVariableDeclaration(p) || ts.isParameter(p) || ts.isFunctionDeclaration(p) || ts.isFunctionExpression(p) || ts.isBindingElement(p) || ts.isMethodDeclaration(p)) && p.name === node);
      if (!isName && !ts.isShorthandPropertyAssignment(p)) judgeClaude(node);
    }
    ts.forEachChild(node, pass2);
  };
  pass2(sf);
}

// ---- the page: checked, then rewritten ---------------------------------------------------------------------------------------------------
// Returns { problems: [{line, text}], parts: [before the auth address, between, after], scripts: [...], sha, fontsRemoved,
// fontFamilies: the families the removed Google Fonts tags named, asked: the collections the page asks for }.
// parts and scripts are only meaningful when problems is empty.
export function inspectPage(html) {
  const sha = createHash("sha256").update(html).digest("hex");
  const problems = [], starts = [0];
  for (let i = 0; i < html.length; i++) if (html.charCodeAt(i) === 10) starts.push(i + 1);
  const lineOf = (off) => { let lo = 0, hi = starts.length - 1; while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (starts[mid] <= off) lo = mid; else hi = mid - 1; } return lo + 1; };
  const say = (line, text) => problems.push({ line, text });
  const at = (off, text) => say(lineOf(off), text);
  const AUTH = "\u0001ehpa-auth-url\u0001", IDLE = "\u0001ehpa-idle-minutes\u0001";
  if (html.includes("\u0001")) say(0, "the page holds a control character (U+0001) the bundler uses as its own marker");

  for (const m of html.matchAll(PRIVATE_ADDRESS)) at(m.index, 'the page source carries the address "' + short(html.slice(m.index, m.index + 60).split(/["'\s<>)]/)[0], 60) + '" - /dashboard is a public page, so it must name no claude.ai page, Drive folder or scheduled task (links come from the data)');
  for (const m of mailAddresses(html)) at(m.index, 'the page source carries what reads as an e-mail address ("' + m.text.slice(0, 2) + "…" + m.text.slice(m.text.indexOf("@")) + '") - /dashboard is a public page: an address belongs in the data, never in the page');

  const { tags, broken, stray } = scanHtml(html);
  broken.forEach((b) => at(b.at, "the html cannot be read: " + b.what));
  stray.forEach((s) => at(s.at, "a </" + s.name + "> that closes nothing - most likely the block before it was ended early by a </" + s.name + "> written inside it, in a text or a comment (a browser ends the block there too): write <\\/" + s.name + "> inside the block"));
  const edits = [], scripts = [], facts = { useDb: 0, chains: 0, tried: 0, unread: 0, asked: new Set() };
  const count = (name) => tags.filter((t) => t.name === name).length;
  for (const name of ["html", "head", "body"]) if (count(name) !== 1) say(0, "the page must be one html document with one <" + name + "> tag (found " + count(name) + ")");
  let fontsRemoved = 0, firstScript = null, lastScript = null;
  const fontFamilies = [];

  for (const t of tags) {
    const get = (k) => { const a = t.attrs.find((x) => x.name === k); return a ? a.value : null; };
    const label = "<" + t.name + ">";
    if (REFUSED_TAGS[t.name]) at(t.start, "the page holds " + REFUSED_TAGS[t.name] + " (" + label + ") - the site does not serve one");
    for (const a of t.attrs) {
      if (/^on/.test(a.name)) at(t.start, label + " carries the inline event handler " + a.name + '="' + short(a.value, 30) + "\" - the site's Content-Security-Policy would silently switch it off (attach it from the script)");
      if (isJsUrl(a.value)) at(t.start, label + " carries a javascript: address in " + a.name + " - the site's Content-Security-Policy would silently switch it off");
      if (a.name === "style") cssProblems(a.value).forEach((p) => at(t.start, "the style of " + label + " " + p + " - an outside resource the site would refuse"));
      if (a.name === "srcdoc") at(t.start, label + " carries a page written as text (srcdoc)");
    }
    if (t.name === "html") {
      if (get("data-auth-url") !== null || get("data-idle-minutes") !== null || get("data-ehpa-shim") !== null) at(t.start, "<html> already carries data-auth-url, data-idle-minutes or data-ehpa-shim - the site writes those three itself");
      edits.push({ start: t.end - 1, end: t.end - 1, text: ' data-auth-url="' + AUTH + '" data-idle-minutes="' + IDLE + '"' });
      continue;
    }
    if (t.name === "head") {
      const next = tags[tags.indexOf(t) + 1], first = next && next.name === "meta" && next.attrs.some((a) => a.name === "charset") ? next.end : t.end;   // <meta charset> stays first
      edits.push({ start: first, end: first, text: '\n<meta name="robots" content="noindex,nofollow">\n<meta name="ehpa-page-sha" content="' + sha + '">' });
      continue;
    }
    if (t.name === "meta") {
      const eq = (get("http-equiv") || "").trim().toLowerCase();
      if (eq && eq !== "content-type" && eq !== "x-ua-compatible") at(t.start, 'the page sets <meta http-equiv="' + short(eq, 30) + '"> - the site sends its own headers and would not honour or want it');
      if ((get("name") || "").trim().toLowerCase() === "robots") edits.push({ start: t.start, end: html[t.end] === "\n" ? t.end + 1 : t.end, text: "" });   // the site's own robots tag replaces it
      continue;
    }
    if (t.name === "link") {
      const href = (get("href") || "").trim(), rel = (get("rel") || "").toLowerCase();
      if (FONT_HOSTS.has(hostOf(href))) {
        fontsRemoved++; edits.push({ start: t.start, end: html[t.end] === "\n" ? t.end + 1 : t.end, text: "" });
        for (const m of href.matchAll(/[?&]family=([^&:]+)/gi)) {                 // the families the page asks Google Fonts for
          let family = m[1].replace(/\+/g, " "); try { family = decodeURIComponent(family); } catch { /* kept as written */ }
          if (family.trim() && !fontFamilies.includes(family.trim())) fontFamilies.push(family.trim());
        }
      }
      else if (!(/\bicon\b/.test(rel) && /^data:image\//i.test(href))) at(t.start, 'the page loads an outside resource: <link rel="' + short(rel, 20) + '" href="' + short(href, 50) + '"> - only the Google Fonts tags are known (and removed)');
      continue;
    }
    if (t.name === "style") { if (t.bodyEnd !== undefined) cssProblems(html.slice(t.bodyStart, t.bodyEnd)).forEach((p) => at(t.start, "the page's stylesheet " + p + " - an outside resource the site would refuse")); continue; }
    if (t.name === "script") {
      const type = (get("type") || "").trim().toLowerCase(), extra = t.attrs.map((a) => a.name).filter((k) => k !== "type" && k !== "src");
      if (t.foreign) { at(t.start, "a <script> inside <svg> or <math> - there a browser reads a script by other rules than in html, so the bundler does not move it (put the script outside the picture)"); continue; }
      if (t.inert) { at(t.start, "a <script> inside <template> - it never runs there, and a script of the site must not land in one (take it out of the template)"); continue; }
      if (t.slash) { at(t.start, 'a script tag written "<script/>" - html has no self-closing script: a browser reads everything up to the next </script> as its code (write <script> ... </script>)'); continue; }
      if (get("src") !== null) { at(t.start, 'the page loads a script from an address (<script src="' + short(get("src"), 50) + '">) - its code must be inline in the one file, where this bundler moves it out'); continue; }
      if (type && !["text/javascript", "application/javascript", "application/ecmascript", "text/ecmascript"].includes(type)) { at(t.start, 'a <script type="' + short(type, 30) + '"> block - the bundler moves only plain inline scripts'); continue; }
      if (extra.length) { at(t.start, "a <script> tag with " + extra.join(", ") + " - the bundler moves only plain inline scripts and would drop that"); continue; }
      if (t.bodyEnd === undefined) continue;
      const body = html.slice(t.bodyStart, t.bodyEnd);
      if (body.includes("<!--")) at(t.bodyStart + body.indexOf("<!--"), "a script block holds <!-- , so where the block ends cannot be told safely");
      if (!body.trim()) { edits.push({ start: t.start, end: t.close, text: "" }); continue; }
      scripts.push(body);
      checkScript(body, scripts.length, lineOf(t.bodyStart), say, facts);
      lastScript = { start: t.start, end: t.close, text: (firstScript === null ? tagFor(SHIM_PATH) + "\n" : "") + tagFor(scriptPath(scripts.length)) };
      edits.push(lastScript);
      if (firstScript === null) firstScript = t;
      continue;
    }
    // every other tag: the addresses it carries
    for (const a of t.attrs) {
      if (!URL_ATTRS.has(a.name) || isJsUrl(a.value)) continue;
      const v = a.value.trim();
      if (v.startsWith("#")) continue;                                         // a place in this page
      if ((t.name === "a" || t.name === "area") && a.name === "href") { if (!/^https:\/\//i.test(v)) at(t.start, 'a link to "' + short(v, 50) + '" - written into the page, a link must be a full https:// address (on the site anything else points at a path the site does not serve; a mail address or a phone number belongs in the data)'); continue; }
      if (/^data:image\//i.test(v) && ["src", "href", "xlink:href", "poster"].includes(a.name)) continue;   // a picture carried inside the page
      at(t.start, label + ' loads "' + short(v, 50) + '" (' + a.name + ") - an outside resource the site would refuse (only pictures carried inside the page as data: are served)");
    }
  }
  if (lastScript) lastScript.text += "\n" + tagFor(GUARD_PATH);                // the guard: after the page's last script

  // the text "<script" anywhere but at the start of a script tag or inside a script's own code: the bundler leaves it where it is
  const scriptTags = tags.filter((t) => t.name === "script");
  for (const m of html.matchAll(/<script(?=[\s/>])/gi)) {
    if (scriptTags.some((t) => t.start === m.index || (t.bodyEnd !== undefined && m.index >= t.bodyStart && m.index < t.bodyEnd))) continue;
    at(m.index, 'the text "<script" stands where it is not a script tag (inside a comment, an attribute or a block of text) - the bundler leaves it where it is and cannot be sure a browser reads the page the same way there: take it out, or write it another way');
  }
  // a dollar figure written into the html itself (the scripts and the stylesheets aside: "$1" there is code)
  let plain = html;
  for (const t of tags) if ((t.name === "script" || t.name === "style") && t.bodyEnd !== undefined) plain = plain.slice(0, t.bodyStart) + " ".repeat(t.bodyEnd - t.bodyStart) + plain.slice(t.bodyEnd);
  for (const m of plain.matchAll(DOLLAR_FIGURE)) at(m.index, 'the page\'s html carries a dollar figure ("' + short(plain.slice(m.index, m.index + 12).split(/[<\s]/)[0], 12) + '") - /dashboard is a public page: figures come from the data, never from the page');

  if (!scripts.length) say(0, "the page holds no inline <script> block - this is not the Main Dashboard page");
  else if (!facts.unread) {                                                   // a block that could not be read says so itself: nothing is concluded from it
    if (!facts.useDb) say(0, "the page never calls window.claude.use('db') - on the site it would have no data");
    if (!facts.chains && !facts.tried) say(0, "the page never reads a collection through " + SERVED + " - on the site it would have no data");   // a call that was tried and refused says why itself
  }
  problems.sort((a, b) => a.line - b.line);

  let out = html;
  for (const e of edits.sort((a, b) => b.start - a.start || b.end - a.end)) out = out.slice(0, e.start) + e.text + out.slice(e.end);
  // the bundler's check of its own work: the html it made holds exactly the site's script tags - in order, empty, none of them
  // where it would not run - and not one "<script" more
  if (!problems.length) {
    const want = [tagFor(SHIM_PATH), ...scripts.map((_s, i) => tagFor(scriptPath(i + 1))), tagFor(GUARD_PATH)];
    const found = [...out.matchAll(/<script(?=[\s/>])/gi)].map((m) => m.index);
    const again = scanHtml(out).tags.filter((t) => t.name === "script");
    const good = found.length === want.length && found.every((off, k) => out.startsWith(want[k], off)) && (out.match(/<\/script/gi) || []).length === want.length
      && again.length === want.length && again.every((t, k) => !t.foreign && !t.inert && !t.slash && t.bodyEnd === t.bodyStart && out.slice(t.start, t.close) === want[k]);
    if (!good) say(0, "the bundler's own check failed: the html it made does not hold exactly the site's " + want.length + " script tags, in order and empty (it holds " + found.length + ") - a fault of the bundler, not of the page");
  }
  const a = out.indexOf(AUTH), b = out.indexOf(IDLE);
  const parts = a >= 0 && b > a ? [out.slice(0, a), out.slice(a + AUTH.length, b), out.slice(b + IDLE.length)] : ["", "", ""];
  return { problems, parts, scripts, sha, fontsRemoved, fontFamilies, asked: COLLECTIONS.filter((n) => facts.asked.has(n)) };
}

// the site's own two scripts for the page (src/client/dashshim.ts and src/client/dashguard.ts), bundled the way
// scripts/bundle-client.mjs bundles the hub's
async function buildSiteScript(file, plugins) {
  const result = await build({ entryPoints: [resolve(root, file)], bundle: true, minify: true, format: "iife", platform: "browser", target: ["es2022"],
    write: false, legalComments: "none", define: { "process.env.NODE_ENV": '"production"' }, plugins, logLevel: "silent" });
  return result.outputFiles[0].text;
}
export const buildShim = (plugins = []) => buildSiteScript("src/client/dashshim.ts", plugins);
export const buildGuard = (plugins = []) => buildSiteScript("src/client/dashguard.ts", plugins);

export function moduleText({ sha, parts, scripts, shim, guard }) {
  return "// generated by scripts/bundle-dashboard.mjs from the Main Dashboard page - do not edit\n" +
    "export const DASH_PAGE_SHA: string = " + JSON.stringify(sha) + ";\n" +
    "export const DASH_HTML: readonly [string, string, string] = " + JSON.stringify(parts) + ";\n" +
    "export const DASH_SCRIPTS: readonly string[] = " + JSON.stringify(scripts) + ";\n" +
    "export const DASH_SHIM_JS: string = " + JSON.stringify(shim) + ";\n" +
    "export const DASH_GUARD_JS: string = " + JSON.stringify(guard) + ";\n" +
    "export const DASH_COLLECTIONS: readonly string[] = " + JSON.stringify(COLLECTIONS) + ";\n";
}

export class PageRefused extends Error {
  constructor(problems) { super("the Main Dashboard page was refused"); this.problems = problems; }
}
export const problemLines = (problems) => problems.map((p) => (p.line ? "line " + p.line + ": " : "page: ") + p.text);

// Reads the page, checks it and returns the generated module (text) with what it was made of. Throws PageRefused with the list.
export async function bundleDashboard({ page = process.env.DASH_PAGE || DEFAULT_PAGE, shimPlugins = [] } = {}) {
  let html;
  try { html = readFileSync(page, "utf8"); } catch { throw new PageRefused([{ line: 0, text: "the page file could not be read: " + page }]); }
  const seen = inspectPage(html);
  if (seen.problems.length) throw new PageRefused(seen.problems);
  const [shim, guard] = await Promise.all([buildShim(shimPlugins), buildGuard()]);
  return { ...seen, shim, guard, text: moduleText({ ...seen, shim, guard }) };
}

// What scripts/bundle-function.mjs asks before it bundles the Function: is the generated file there, whole, and made from the page
// as the page is now? Answers "" when it is, else ONE sentence that says what is wrong and what to run. Reads the two files only.
export function builtProblem({ out = DEFAULT_OUT, page = process.env.DASH_PAGE || DEFAULT_PAGE } = {}) {
  const fix = " - run `npm run build` in apps/ehpadb (or `node scripts/bundle-dashboard.mjs`), then bundle the Function again";
  let text;
  try { text = readFileSync(out, "utf8"); } catch { return "the Main Dashboard page has not been built: " + out + " is missing" + fix; }
  const made = {};
  for (const line of text.split("\n")) {
    const m = /^export const (DASH_[A-Z_]+)\b[^=]*= ([\s\S]*);$/.exec(line);
    if (m) { try { made[m[1]] = JSON.parse(m[2]); } catch { /* left out: counted as missing below */ } }
  }
  const html = made.DASH_HTML, scripts = made.DASH_SCRIPTS, sha = made.DASH_PAGE_SHA, served = made.DASH_COLLECTIONS;
  const whole = typeof sha === "string" && /^[0-9a-f]{64}$/.test(sha)
    && Array.isArray(html) && html.length === 3 && html.every((s) => typeof s === "string") && html[0] !== "" && html[2] !== ""
    && Array.isArray(scripts) && scripts.length > 0 && scripts.every((s) => typeof s === "string" && s.trim() !== "")
    && typeof made.DASH_SHIM_JS === "string" && made.DASH_SHIM_JS !== "" && typeof made.DASH_GUARD_JS === "string" && made.DASH_GUARD_JS !== ""
    && Array.isArray(served) && JSON.stringify(served) === JSON.stringify(COLLECTIONS);
  if (!whole) return out + " does not hold the whole Main Dashboard page (its html, its script blocks, the site's two scripts for it and the list of collections the site serves)" + fix;
  let now;
  try { now = createHash("sha256").update(readFileSync(page, "utf8")).digest("hex"); }
  catch { return "the Main Dashboard page file cannot be read (" + page + "), so the built copy of it cannot be checked against it"; }
  if (now !== sha) return out + " was made from another version of the page (it holds sha256 " + sha.slice(0, 12) + ", the page file is now " + now.slice(0, 12) + ")" + fix;
  return "";
}

// ---- the command ---------------------------------------------------------------------------------------------------------------------------
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2); let page, out = DEFAULT_OUT, check = false;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--page" && args[i + 1]) page = resolve(args[++i]);
    else if (args[i] === "--out" && args[i + 1]) out = resolve(args[++i]);
    else if (args[i] === "--check") check = true;
    else { console.error("bundle-dashboard: unknown option " + args[i] + " (use --page <path>, --out <path>, --check)"); process.exit(2); }
  }
  try {
    const r = await bundleDashboard(page ? { page } : {});
    if (!check) { mkdirSync(dirname(out), { recursive: true }); writeFileSync(out, r.text); }
    console.log("dashboard bundle: page %s (sha256 %s), %d script block(s) moved out, %d Google Fonts tag(s) removed, shim %d KB, collections asked: %s -> %s",
      page ? "given with --page" : process.env.DASH_PAGE ? "from DASH_PAGE" : "tools/db/main_dashboard_page.html", r.sha.slice(0, 12), r.scripts.length, r.fontsRemoved, Math.round(r.shim.length / 1024), r.asked.join(", ") || "none", check ? "(checked only, nothing written)" : out);
  } catch (e) {
    if (e instanceof PageRefused) {
      console.error("bundle-dashboard: REFUSED - " + e.problems.length + " problem(s) with the page; nothing was written:");
      for (const line of problemLines(e.problems)) console.error("  " + line);
      process.exit(1);
    }
    console.error("bundle-dashboard: " + (e && e.message ? e.message : String(e)));
    process.exit(1);
  }
}
