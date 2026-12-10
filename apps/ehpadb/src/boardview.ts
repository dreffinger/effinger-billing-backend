// What the Insurance Refresh Board looks like in the app. The rules are the board's own (boards/templates/tracker.html: headline,
// kindOf, facEntries, facInfo, insIdOf, amt, the three lists, the filters, the counts, the sort, the line of other cards on the same
// chart) ported here so the Neon copy reads the same as the board.
// CHANGE BOTH when a rule changes: scripts/test-boardview.mjs runs the board's functions and these side by side and fails on a
// difference. Pure functions over plain data (no DOM, no network), so that test can run them under node. Read-only: no compose box,
// no Post, no Mark done - those stay on the board. Everything that comes from a card goes through esc() before it becomes HTML.
// Class names start with "rb-" so they cannot meet the hub's .card / .chip / .tile rules; the counts reuse the app's own tiles.
// THE THREE LISTS (12/07/2026: Insurance / Denials / Billing Questions, then All). Which list a card belongs to is NOT written in
// this file: it is the board's own map, boards/templates/irb_categories.json, read when the site is built (the same file the
// board page carries a copy of and the Main Dashboard's data step reads). catOf() below asks that map the way the board page's
// catOf() does. The server asks it (../board.ts) and sends each card with the name of its list; the browser only shows it.
import IRB_FILE from "../../../boards/templates/irb_categories.json";

export type Card = {
  id: string; patient: string | null; chart: string | null; dob: string | null; turn: string; need: string | null; why: string | null;
  amount: number | null; insid: string | null; inscarrier: string | null; mbi: string | null; insplans: string | null;
  facnow: unknown; facilities: string | null; lastfac: string | null; lastdos: string | null; facility: string | null; updated: string | null;
  notes_n: number; checks_n: number; api_n: number; is_new: boolean;
  last_note_who: string | null; last_note_at: string | null; last_note_text: string | null; last_note_more: boolean;
  list: string;          // the name of the card's list (catOf, worked out on the server)
  chargefac?: unknown;   // where the card's charge came from, when the board has it and it still belongs to the card (../board.ts)
  same_chart?: string;   // the other cards on the same AMD chart number, each with its state (sameChartLines, worked out on the server)
};
export type Board = { url: string; synced_at: string | null; changed_at: string | null; items: Card[] };
export type CardDetail = {
  id: string;
  notes: { who: string; at: string; text: string }[];
  checks: { k: string; src: string; res: string; when: string; at: string }[];
  api: { src: string; at: string; text: string }[];
};
export type DetailState = CardDetail | "loading" | { error: string };
export type BoardState = { filter: string; list: string; query: string; open: Set<string>; details: Map<string, DetailState> };
// cpt, visit, how, chartFrom and also are there only when the facility is the one the card's charge came from (src "charge")
export type FacInfo = { name: string; kind: string; dos: string; cpt?: string; visit?: string; how?: string; chartFrom?: string; also?: string[]; res: { name: string; kind: string } | null; src: string };

export const FILTERS: [string, string, string][] = [
  ["william", "Your turn", ""],
  ["new", "New for you", "Your-turn cards where Claude added something after your last note"],
  ["open", "Open", ""],
  ["claude", "Claude's turn", ""],
  ["done", "Done", ""],
  ["all", "Everything", ""],
];

export const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] as string);
const money = (n: unknown) => "$" + Math.round(Number(n) || 0).toLocaleString("en-US");
// The board's reading of an amount (its amt(), 11/25/2026): a number is that number; a text ("$315.00", "1,250.50") is the number
// it starts with once $ signs, commas and blanks are dropped; anything else counts as 0. The server reads each card's amount
// with this (../board.ts), so the dollars here add up as they do on the board.
export const amt = (v: unknown): number => { if (typeof v === "number") return isFinite(v) ? v : 0; const m = String(v ?? "").replace(/[$,\s]/g, "").match(/^-?\d+(?:\.\d+)?/); return m ? Number(m[0]) : 0; };
const when = (iso: unknown) => { if (!iso) return ""; const d = new Date(String(iso)); return isNaN(d.getTime()) ? "" : d.toLocaleString("en-US", { month: "numeric", day: "numeric", hour: "numeric", minute: "2-digit" }); };
const whenLong = (iso: unknown) => { if (!iso) return ""; const d = new Date(String(iso)); return isNaN(d.getTime()) ? "" : d.toLocaleString("en-US", { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }); };

// The one thing needed now: the first sentence of the need (its 'WILLIAM:' / 'DONE 9/14:' prefix dropped); the rest is listed under it.
export function headline(need: unknown): { h: string; rest: string } {
  const s = String(need || "").replace(/^\s*(?:WILLIAM(?: FLAG)?|CLAUDE|DONE[^:]{0,40}|RESOLVED[^:]{0,40}|CLOSED[^:]{0,40}|Rebilled[^:]{0,40})\s*:\s*/i, "").trim();
  if (!s) return { h: "", rest: "" };
  const m = s.match(/^([\s\S]{15,230}?[.!?])(?=\s|$)/);
  let h = m ? m[1] : s;
  if (h.length > 230) { const cut = h.lastIndexOf(" ", 215); h = h.slice(0, cut > 80 ? cut : 215) + "…"; }
  const rest = s.slice(h.endsWith("…") ? h.length - 1 : h.length).trim();
  return { h, rest };
}

// Insurance id: the run writes insid (+ inscarrier = the plan that bills first); older cards only have mbi.
export function insIdOf(c: Pick<Card, "insid" | "inscarrier" | "mbi">): { id: string; car: string } {
  if (c.insid) return { id: String(c.insid), car: String(c.inscarrier || "") };
  if (c.mbi) return { id: String(c.mbi), car: "" };
  return { id: "", car: "" };
}

// The kind of place, from its name (facility names of the practice, not patient data).
export const KIND_LABEL: Record<string, string> = { SNF: "SNF resident", ALF: "ALF resident", ALFSNF: "ALF or SNF resident", IL: "IL resident", ICF: "ICF resident", HOSP: "hospital inpatient", IRF: "inpatient rehab", HOME: "home visit", TELE: "telehealth", OFFICE: "office", OTHER: "" };
export function kindOf(name: unknown): string {
  const n = String(name || "").toUpperCase().replace(/&/g, " AND ").replace(/\s+/g, " ");
  if (!n) return "OTHER";
  // 1. assisted living (every ALF in the AMD facility list carries 'ALF' in its name)
  if (/\bALF\b|ASSISTED|MEMORY CARE|BROOKDALE|ALLEGRO|AZALEA|CANTERFIELD|CAPITAL SQUARE|GROVE AT CANOPY|HARBOR ?CHASE|PACIFICA|SODALIS|TAPESTRY|PARRY/.test(n)) return "ALF";
  // 2. the nursing facilities by name - before the hospital check, so 'Aviata (admit 9/25 from TMH)' stays the SNF.
  //    The board's list as of 11/12/2026: two names went out and SOUTHWOOD came in (the repository's privacy gate took two
  //    facility names for patient names); the home that lost its name is caught by HEALTH AND REHAB / REHABILITATION CENTER.
  if (/BRYNWOOD|SOUTHWOOD|ASPIRE|AVIATA|CENTRE POINTE|CENTER POINTE|EDEN SPRINGS|LAKE PARK|SEVEN HILLS|BERTRAND|HEALTH AND REHAB|REHABILITATION CENTER|NURSING/.test(n)) return "SNF";
  if (/HCA REHAB|INPATIENT REHAB|\bIRF\b/.test(n)) return "IRF";
  if (/HOSPITAL|\bHCA\b|\bTMH\b|MEMORIAL|MEDICAL CENTER|\bER\b|EMERGENCY/.test(n)) return "HOSP";
  if (/INDEPENDENT LIVING|\bIL\b/.test(n)) return "IL";
  if (/DEVELOPMENTAL|\bICF\b/.test(n)) return "ICF";
  if (/TELEHEALTH/.test(n)) return "TELE";
  if (/INDIVIDUAL PATIENT HOMES|\bHOME\b/.test(n)) return "HOME";
  if (/NORTH FLORIDA SENIOR CARE|\bOFFICE\b/.test(n)) return "OFFICE";
  // 5. generic nursing-facility tokens (the run's place-of-service guesses: 'SNF (99306 8/27/2026)', 'NF')
  if (/\bSNF\b|\bNF\b|\bLTC\b|SKILLED|REHAB|HEALTH CENTER|WESTMINSTER/.test(n)) return "SNF";
  return "OTHER";
}
// the facilities line: "Name m/yy-m/yy · Name m/yy (Pam)", newest first
export function facEntries(c: Pick<Card, "facilities">): { name: string; range: string; pam: boolean }[] {
  return String(c.facilities || "").split(" · ").map((x) => x.trim()).filter(Boolean).map((x) => {
    const m = x.match(/^(.*?)\s+(\d{1,2}\/\d{2}(?:[–-]\d{1,2}\/\d{2})?)(\s*\(Pam\))?$/);
    return m ? { name: m[1], range: m[2], pam: !!m[3] } : { name: x, range: "", pam: false };
  });
}
const RES_KIND = /^(SNF|ALF|IL|ICF)$/;
// The board's rule of 11/12/2026: a charge badge belongs to the chart(s) it was worked out on (its `chart`, comma-separated), and
// counts only while the card still has EVERY one of them. A card with no chart number of its own, and a badge that names no chart,
// pass. The server asks this with the card as the board stored it (../board.ts) and sends the badge without its chart list.
const chartList = (v: unknown) => String(v || "").split(",").map((s) => s.trim()).filter(Boolean);
const chartNums = (row: unknown) => { const out: string[] = []; for (const k of ["amdid", "pid", "chart"]) for (const n of String(((row || {}) as Record<string, unknown>)[k] || "").split(/\D+/)) if (n.length >= 4 && n.length <= 9 && !out.includes(n)) out.push(n); return out; };
export function cfOnCard(cf: unknown, row: unknown): boolean {
  const was = chartList(cf && typeof cf === "object" && typeof (cf as { chart?: unknown }).chart === "string" ? (cf as { chart: string }).chart : ""), now = chartNums(row);
  return !(was.length && now.length) || was.every((c) => now.includes(c));
}
// Where the patient is: the facility the card's CHARGE came from (chargefac, the board's rule of 11/12/2026), else the chart's newest
// visit (facnow), else the newest entry of the facilities line, else lastfac, else the text.
export function facInfo(c: Pick<Card, "facnow" | "facilities" | "lastfac" | "lastdos" | "facility" | "chargefac">): FacInfo | null {
  const cf = c.chargefac as { name?: unknown; kind?: unknown; dos?: unknown; cpt?: unknown; visit?: unknown; how?: unknown; chart_from?: unknown; also?: unknown; res?: { name?: unknown; kind?: unknown } } | null | undefined;
  if (cf && typeof cf === "object" && cf.name && cfOnCard(cf, c)) {
    const k = String(cf.kind || kindOf(cf.name)).toUpperCase();
    // where a hospital patient lives never shows under a home's own badge
    const res = !RES_KIND.test(k) && cf.res && typeof cf.res === "object" && cf.res.name && cf.res.name !== cf.name ? { name: String(cf.res.name), kind: String(cf.res.kind || kindOf(cf.res.name)).toUpperCase() } : null;
    const also = (Array.isArray(cf.also) ? (cf.also as unknown[]) : []).map(String).filter((x) => x && x !== cf.name);
    return { name: String(cf.name), kind: k, dos: String(cf.dos || ""), cpt: String(cf.cpt || ""), visit: String(cf.visit || ""), how: String(cf.how || ""), chartFrom: String(cf.chart_from || ""), also, res, src: "charge" };
  }
  const fn = c.facnow as { name?: unknown; kind?: unknown; dos?: unknown; res?: { name?: unknown; kind?: unknown } } | null;
  if (fn && typeof fn === "object" && fn.name) {
    const k = String(fn.kind || kindOf(fn.name)).toUpperCase();
    const res = fn.res && typeof fn.res === "object" && fn.res.name ? { name: String(fn.res.name), kind: String(fn.res.kind || kindOf(fn.res.name)).toUpperCase() } : null;
    return { name: String(fn.name), kind: k, dos: String(fn.dos || ""), res, src: "chart" };
  }
  const ents = facEntries(c);
  if (ents.length) {
    const top = ents[0], k = kindOf(top.name);
    const resEnt = RES_KIND.test(k) ? null : ents.find((e) => RES_KIND.test(kindOf(e.name)));
    return { name: top.name, kind: k, dos: top.range ? "thru " + top.range.split(/[–-]/).pop() : "", res: resEnt ? { name: resEnt.name, kind: kindOf(resEnt.name) } : null, src: "visits" };
  }
  if (c.lastfac) return { name: String(c.lastfac), kind: kindOf(c.lastfac), dos: String(c.lastdos || ""), res: null, src: "chart" };
  const t = String(c.facility || "").trim();
  if (t) {
    const generic = /^(SNF|ALF|NF|HCA|TMH)(\b|[\s\/(])/i.test(t);
    let k = kindOf(t);
    if (generic && /\bALF\b/i.test(t) && /\b(SNF|NF)\b/i.test(t)) k = "ALFSNF";   // the run's 'SNF / ALF' place-of-service guess: which one is not known yet
    return { name: t, kind: k, dos: "", res: null, src: generic ? "guess" : "text" };
  }
  return null;
}
// how the board found the charge, in the badge's tooltip - the board's own words. Maps, not plain objects: a word that is not
// listed (one spelled like a built-in name included) is simply unknown here
const HOW = new Map([["visit", "the visit named on this card"], ["dos", "the date of service named on this card"], ["facility id", "the facility id named on this card"],
  ["open balance", "the chart's newest charge still owing"], ["dos in notes", "a date of service in the notes"], ["newest charge", "the chart's newest charge"]]);
const CHART_FROM = new Map([["card id", " - the chart number was read from the end of this card's id (the card has no AMD chart number)"],
  ["card text", " - the chart number was read from pat<n> in this card's text (the card has no AMD chart number)"]]);
function facBadge(c: Card): string {
  const f = facInfo(c);
  if (!f) return c.chart && /^\d+$/.test(String(c.chart).trim()) ? `<div class="rb-fac unknown" title="No facility on this card yet. The backend fills it from the chart's visits."><span class="fname">facility not on file yet</span></div>` : "";
  const lbl = KIND_LABEL[f.kind] || "";
  const cls = String(f.kind || "other").toLowerCase().replace(/[^a-z]/g, "");
  const res = f.res ? `<span class="fres">resident at <b>${esc(f.res.name)}</b> · ${esc(KIND_LABEL[f.res.kind] || f.res.kind)}</span>` : "";
  // the charge's own badge (11/12/2026, as on the board): the date with the visit code, the other places billed, and how it was found
  const also = f.also && f.also.length ? `<span class="fres">also billed at <b>${esc(f.also.join(", "))}</b></span>` : "";
  const dos = f.src === "charge" ? [f.dos, f.cpt].filter(Boolean).join(" · ") : f.dos;
  const title = f.src === "charge"
    ? "Where this card's charge came from: AMD's facility on " + (HOW.get(f.how || "") || "the charge") + (f.visit ? " (visit " + f.visit + (f.dos ? ", " + f.dos : "") + ")" : "") + " - from the practice database" + (CHART_FROM.get(f.chartFrom || "") || "")
    : f.src === "guess" ? "Place-of-service type from the visit codes. The actual facility name lands when the backend reads the chart." : "From the AMD chart: the facility of the newest visit, with where the patient lives";
  return `<div class="rb-fac${f.src === "guess" ? " unknown" : ""}" title="${esc(title)}"><span class="fname">${esc(f.name)}</span>${lbl ? `<span class="fkind ${cls}">${esc(lbl)}</span>` : ""}${dos ? `<span class="fdos">${esc(dos)}</span>` : ""}${res}${also}</div>`;
}

// ---- "Also on this chart" (the board's chartSibs and sibsLine, William 11/02/2026) ---------------------------------------------------
// A card names the OTHER cards that carry the same AMD chart number, each with its state: the answer the card asks for may already
// be on one of them. The board page works this out over all its cards; here the server does (../board.ts cardsOf), with every card
// as the board stored it, and sends each card its finished line - the browser only shows it. The board's rule, word for word:
//   a chart number is the card's `amdid` with the blanks around it dropped, four digits or more (a number kept under `pid` does not
//   count); the other cards are the ones with the same number and another id, in the order of the cards; each reads
//   "<its id> (your turn)", "<its id> (open)" or "<its id> (done <the first ten characters of when it was last changed>)", and they
//   are joined by " · ".
// `id` is the card's id as the board page reads it and `amdid` is the stored field, whatever its kind; `turn` is the card's turn
// (done / william / anything else) - the board asks the stored status the same two questions; `updated` is when it last changed.
export type ChartCard = { id: unknown; amdid: unknown; turn: unknown; updated: unknown };
const CHART_NO = /^\d{4,}$/;
const asText = (v: unknown): string => { try { return String(v); } catch { return ""; } };   // a stored value that cannot be read as a text counts as nothing
export function sameChartLines(cards: ChartCard[]): string[] {
  const no = cards.map((c) => asText(c.amdid || "").trim()), byNo = new Map<string, number[]>();
  no.forEach((n, i) => { if (CHART_NO.test(n)) { const g = byNo.get(n); if (g) g.push(i); else byNo.set(n, [i]); } });
  return cards.map((me, i) => (byNo.get(no[i]) || []).filter((j) => cards[j].id !== me.id).map((j) => { const x = cards[j];
    return asText(x.id) + " (" + (x.turn === "done" ? "done " + asText(x.updated || "").slice(0, 10) : x.turn === "william" ? "your turn" : "open") + ")"; }).join(" · "));
}

// ---- the three lists: which list a card belongs to (the board's catOf, asked of the board's own map) ---------------------------------
// The map is boards/templates/irb_categories.json itself, bundled when the site is built - never a second copy written here. What
// follows is the board page's reading of it (CAT and catOf in boards/templates/tracker.html), step for step, so that a card is filed
// here exactly where the board files it. The first answer wins:
//   0. the card's own `cat`, when it names one of the lists;
//   then the map's four questions, in the map's own rule_order:
//   - face_sheet: a card the evening e-mail "current face sheets needed" counts as a face sheet goes to the map's face_sheet.list.
//     It is the e-mail's own test: the `ask` in small letters says yes or no; for any other ask the first sentence of `need` (its
//     status prefix dropped, a long one cut the way the e-mail cuts it - NOT the cut headline() above makes for the card's
//     display: this one counts whole characters) must not open like a decision and must name a face sheet, a card, a number or an
//     authorization;
//   - by_ask: the card's `ask`, looked up in by_ask;
//   - by_label: the leading label of `need` - the capitals it starts with, read in its first 300 characters - looked up in by_label;
//   - denial_id: a card id that fits the map's denial_id from its first character to its last goes to Denials;
//   and the map's default list when none of them answers.
// A part of the map that cannot be used (a pattern that does not compile, a list it does not name) skips that part, as on the board.
// A card's id, need, ask and cat are read only when they are TEXT, as the board reads them.
export const IRB_CATEGORIES: unknown = IRB_FILE;
type Rec = Record<string, unknown>;
export type ListQuestion = { id?: unknown; need?: unknown; ask?: unknown; cat?: unknown };
const CAT = (() => {
  const src: Rec = IRB_CATEGORIES && typeof IRB_CATEGORIES === "object" ? (IRB_CATEGORIES as Rec) : {};
  const obj = (v: unknown): Rec => (v && typeof v === "object" && !Array.isArray(v) ? (v as Rec) : {});
  // the lists, in the map's order: only plain lower-case names count, and 'all' is the view's own
  const names = (Array.isArray(src.order) ? (src.order as unknown[]) : []).filter((c, i, a): c is string => typeof c === "string" && /^[a-z][a-z0-9_-]*$/.test(c) && c !== "all" && a.indexOf(c) === i);
  // label_pattern is read from the start of the text; denial_id must fit the text to its end as well (end '$')
  const rx = (s: unknown, end: string) => { try { return typeof s === "string" && s ? new RegExp("^(?:" + s + ")" + end) : null; } catch { return null; } };
  const label = (s: unknown) => String(s ?? "").replace(/\s+/g, " ").trim().toUpperCase(), word = (s: unknown) => String(s ?? "").trim().toLowerCase();
  const table = (o: unknown, key: (k: string) => string) => { const out: Record<string, string> = Object.create(null); for (const [k, v] of Object.entries(obj(o))) { if (typeof v === "string" && names.includes(v)) out[key(k)] = v; } return out; };
  const titles: Record<string, string> = Object.create(null);
  for (const c of names) { const t = Object.prototype.hasOwnProperty.call(obj(src.titles), c) ? obj(src.titles)[c] : ""; titles[c] = typeof t === "string" && t.trim() ? t.trim() : c; }
  const steps = ["face_sheet", "by_ask", "by_label", "denial_id"], ro = src.rule_order;
  // the face-sheet test, from the map's face_sheet data: null when any piece of it is missing or unreadable (the step is then skipped)
  const face = (() => {
    const f = obj(src.face_sheet), hd = obj(f.headline), words = (v: unknown) => (Array.isArray(v) ? v.filter((a): a is string => typeof a === "string") : []);
    // a pattern with its flags; flag u counts whole characters, as the e-mail's Python does (without it where it will not compile)
    const pat = (p0: unknown, pre: string, post: string, more: string) => { const p = obj(p0); if (typeof p.pattern !== "string" || !p.pattern) return null; const s = pre + p.pattern + post, fl = (p.flags === "i" ? "i" : "") + more;
      try { return new RegExp(s, fl + "u"); } catch { try { return new RegExp(s, fl); } catch { return null; } } };
    const yes = pat(f.words_yes, "", "", ""), no = pat(f.words_no, "", "", ""), prefix = pat(hd.prefix, "", "", "g"), first = pat(hd.first_sentence, "^(?:", ")", "");
    const num = (k: string) => (Number.isInteger(hd[k]) ? (hd[k] as number) : -1), max = num("max_len"), at = num("cut_at"), min = num("cut_min");
    const list = f.list;
    if (!(typeof list === "string" && names.includes(list)) || !yes || !no || !prefix || !first || !(min >= 0 && min < at && at <= max)) return null;
    const askYes = words(f.ask_yes), askNo = words(f.ask_no);
    return { list, is: (it: ListQuestion) => {
      const k = typeof it.ask === "string" ? it.ask.toLowerCase() : "";
      if (askYes.includes(k)) return true;
      if (askNo.includes(k)) return false;
      const s = (typeof it.need === "string" ? it.need : "").replace(prefix, "").trim(); if (!s) return false;
      const m = first.exec(s); let h = m && typeof m[1] === "string" ? m[1] : s;
      if (h.length > max) { const a = Array.from(h); if (a.length > max) { const cut = a.lastIndexOf(" ", at - 1); h = a.slice(0, cut > min ? cut : at).join("") + "…"; } }
      return !no.test(h) && yes.test(h);
    } };
  })();
  return { names, titles, label, word, face, denial: rx(src.denial_id, "$"), lead: rx(src.label_pattern, ""), byLabel: table(src.by_label, label), byAsk: table(src.by_ask, word),
    order: (Array.isArray(ro) && ro.length === steps.length && steps.every((s) => ro.includes(s)) ? (ro as unknown[]) : steps),
    fallback: typeof src.default === "string" && names.includes(src.default) ? src.default : names[names.length - 1] || "all" };
})();
export function catOf(it: ListQuestion): string {
  const own = typeof it.cat === "string" ? CAT.word(it.cat) : ""; if (own && CAT.names.includes(own)) return own;
  for (const step of CAT.order) {
    if (step === "face_sheet") { if (CAT.face && CAT.face.is(it)) return CAT.face.list; }
    else if (step === "denial_id") { if (CAT.denial && CAT.names.includes("denials") && typeof it.id === "string" && !/[\n\r\u2028\u2029]/.test(it.id) && CAT.denial.test(it.id)) return "denials"; }
    else if (step === "by_label") { const m = CAT.lead && typeof it.need === "string" ? CAT.lead.exec(it.need.slice(0, 300)) : null, c = m ? CAT.byLabel[CAT.label(m[1])] : undefined; if (c) return c; }
    else { const c = typeof it.ask === "string" ? CAT.byAsk[CAT.word(it.ask)] : undefined; if (c) return c; }
  }
  return CAT.fallback;
}
// The row of lists: the map's lists in the map's order with the map's titles, then All (the whole board).
export const LIST_TABS: string[] = CAT.names.concat(["all"]);
export const listTitle = (c: string): string => (c === "all" ? "All" : CAT.titles[c] || c);
// No list chosen yet: Insurance, what the board was made for - the list the board page opens with as well.
export const DEFAULT_LIST: string = LIST_TABS.includes("insurance") ? "insurance" : LIST_TABS[0];
// The map's default list also keeps every card no rule places. Its button says so in its tooltip, and one line under the row says
// it while that list is open (the board's words).
const KEEPS = "every card that fits no other list: older cards, and cards Claude is only watching";
const listTip = (c: string) => c === "all" ? "Every list together: the number is every card on your turn, with the dollars"
  : "The number is the cards on your turn in this list, with their dollars" + (c === CAT.fallback ? ". This list also keeps " + KEEPS + "." : "");
export const keepsNote: string = CAT.names.includes(CAT.fallback) ? listTitle(CAT.fallback) + " also keeps " + KEEPS + "." : "";

// ---- which cards show, and in what order (the board's lists and filters; a search looks through every card) ----------------------
const hay = new WeakMap<Card, string>();
function haystack(c: Card): string {
  let h = hay.get(c);
  if (h === undefined) {
    const fn = c.facnow && typeof c.facnow === "object" ? (c.facnow as { name?: unknown }).name : "";
    const cf = c.chargefac && typeof c.chargefac === "object" ? (c.chargefac as { name?: unknown }).name : "";
    h = [c.patient, c.chart, c.dob, cf, fn, c.facilities, c.lastfac, c.facility, c.inscarrier, c.insid, c.mbi, c.insplans, c.need, c.why].map((x) => String(x ?? "")).join(" \n ").toLowerCase();
    hay.set(c, h);
  }
  return h;
}
export const queryTokens = (q: string) => q.toLowerCase().split(/\s+/).filter(Boolean);
// the filters: Your turn / New for you / Open / Claude's turn / Done / Everything
export function passes(c: Card, filter: string): boolean {
  if (filter === "all") return true;
  if (filter === "open") return c.turn !== "done";
  if (filter === "new") return c.turn === "william" && !!c.is_new;
  return c.turn === filter;
}
// The list picks the cards, the filter works inside it (the board's rule of 12/07/2026); a search looks through every card of
// every list.
export function visibleCards(b: Board, st: Pick<BoardState, "filter" | "list" | "query">): Card[] {
  const tokens = queryTokens(st.query);
  const pool = tokens.length ? b.items.filter((c) => { const h = haystack(c); return tokens.every((t) => h.includes(t)); })
    : (st.list === "all" ? b.items : b.items.filter((c) => c.list === st.list)).filter((c) => passes(c, st.filter));
  // A to Z by last name, then the larger amount first (William 9/14)
  return pool.slice().sort((x, y) => String(x.patient || "").localeCompare(String(y.patient || ""), undefined, { sensitivity: "base" }) || amt(y.amount) - amt(x.amount));
}
// The four tiles count the WHOLE board, whatever list is open. mineUsd: the dollars of the cards on William's turn (the board's
// tile carries them since 11/25/2026 - the count and total the evening e-mail "current face sheets needed" leads with).
export function counts(b: Board) {
  const open = b.items.filter((c) => c.turn !== "done");
  const mine = open.filter((c) => c.turn === "william");
  return { mine: mine.length, mineUsd: mine.reduce((s, c) => s + amt(c.amount), 0), fresh: mine.filter((c) => c.is_new).length, claude: open.filter((c) => c.turn === "claude").length,
    waiting: open.reduce((s, c) => s + amt(c.amount), 0), done: b.items.length - open.length, all: b.items.length };
}
// The number on each list: the cards on William's turn in that list and their dollars, so the three lists add up to the Your turn
// tile and All repeats it (the board's paintTabs).
export function listSums(b: Board): Record<string, { n: number; usd: number }> {
  const sum: Record<string, { n: number; usd: number }> = Object.create(null); for (const c of LIST_TABS) sum[c] = { n: 0, usd: 0 };
  for (const it of b.items) { if (it.turn !== "william") continue; const a = amt(it.amount); for (const c of [it.list, "all"]) { if (sum[c]) { sum[c].n++; sum[c].usd += a; } } }
  return sum;
}
export const listSumText = (s: { n: number; usd: number }): string => (s.usd > 0 ? s.n + " · " + money(s.usd) : String(s.n));

// ---- one card ----------------------------------------------------------------------------------------------------------------------
const TIC: Record<string, string> = { ok: "✓", no: "✗", na: "○", human: "→" };   // a lookup that answered, did not, was not applicable, went to a person
export function detailHtml(d: DetailState | undefined): string {
  if (!d) return "";
  if (d === "loading") return `<div class="rb-wide rb-detail"><p class="note">Loading the notes and the lookup trail…</p></div>`;
  if ("error" in d) return `<div class="rb-wide rb-detail"><p class="status err">${esc(d.error)}</p></div>`;
  const notes = d.notes.length ? `<div class="rb-thread"><div class="rb-th">Notes · ${d.notes.length}</div>${d.notes.map((n, i) => `<div class="rb-tnote"><span class="rb-by ${n.who === "William" ? "w" : "c"}">${esc(n.who)}</span><span>${esc(n.text)}</span><span class="rb-at">${esc(when(n.at))}${d.notes.length > 1 && i === d.notes.length - 1 ? " · <b>latest</b>" : ""}</span></div>`).join("")}</div>` : "";
  const trail = d.checks.length ? `<div class="rb-trail"><div class="rb-th">Lookup trail: checks already run (<span class="rb-key">this color</span> = Stedi lookups)</div>${d.checks.map((c) => {
    const k = Object.prototype.hasOwnProperty.call(TIC, c.k) ? c.k : "na";
    const st = /stedi|eligib|mbi lookup|discovery|277|271/i.test(c.src) ? " stedi" : "";
    const at = c.when || when(c.at);
    return `<div class="tr ${k}${st}"><span class="ic">${TIC[k]}</span><span class="src">${esc(c.src)}</span><span class="res">${esc(c.res)}${at ? ` <span class="rb-at">(${esc(at)})</span>` : ""}</span></div>`;
  }).join("")}</div>` : "";
  const api = d.api.length ? `<div class="rb-api">${d.api.map((x) => `<div class="ab"><div class="ah"><span>${esc(x.src)}</span><span class="rb-at">${esc(x.at)}</span></div><div class="ax">${esc(x.text)}</div></div>`).join("")}</div>` : "";
  return `<div class="rb-wide rb-detail">${notes}${trail}${api}${notes || trail || api ? "" : `<p class="note">Nothing more on this card.</p>`}</div>`;
}

export function cardHtml(c: Card, st: Pick<BoardState, "open" | "details">): string {
  const t = c.turn === "done" ? "done" : c.turn === "william" ? "william" : "claude";
  const isNew = t === "william" && !!c.is_new;
  const label = t === "william" ? "William" : t === "claude" ? "Claude" : "Done";
  const ins = insIdOf(c), chartNo = c.chart || "";
  const idParts: string[] = [];
  if (chartNo) idParts.push(`<span class="k">AMD</span><span class="v">${esc(chartNo)}</span>`);
  if (c.dob) idParts.push(`<span class="k">DOB</span><span class="v">${esc(c.dob)}</span>`);
  if (ins.id) idParts.push(`<span class="k">Ins</span><span class="v">${esc(ins.id)}</span>${ins.car ? ` <span class="car">${esc(ins.car)}</span>` : ""}`);
  else if (chartNo) idParts.push(`<span class="k">Ins</span><span class="car">no active plan on the chart</span>`);
  const idline = idParts.length ? `<div class="rb-idline" title="From the AMD chart: chart number, date of birth, the insurance id of the plan that bills first">${idParts.map((x) => `<span class="part">${x}</span>`).join(`<span class="sep">·</span>`)}</div>` : "";
  const hl = headline(c.need);
  const lead = t === "done" ? "Done" : t === "claude" ? "Claude is on it" : isNew ? "New: what I need from you" : "What I need from you";
  const morePlans = String(c.insplans || "").includes(" · ") ? String(c.insplans || "").split(" · ").slice(1).join(" · ") : "";
  const moreFacs = String(c.facilities || "").includes(" · ") ? String(c.facilities || "") : "";
  const extras: string[] = [];
  if (hl.rest) extras.push(`<div class="rest">${esc(hl.rest)}</div>`);
  if (c.why) extras.push(`<div class="why">${esc(c.why)}</div>`);
  if (morePlans) extras.push(`<div class="facs" title="Other plans on the chart, in billing order">Also on the chart: ${esc(morePlans)}</div>`);
  if (moreFacs) extras.push(`<div class="facs" title="Every facility where the patient was seen (from AMD visits), newest first">Seen at: ${esc(moreFacs)}</div>`);
  // the board's line of 11/02/2026: the other cards on the same AMD chart number, each with its state (worked out on the server)
  if (c.same_chart) extras.push(`<div class="facs" title="Other cards on this AMD chart number. The answer you are being asked for may already be on one of them.">Also on this chart: ${esc(c.same_chart)}</div>`);
  const last =c.last_note_text ? `<div class="rb-wide rb-last"><span class="rb-by ${c.last_note_who === "William" ? "w" : "c"}">${esc(c.last_note_who || "note")}</span><span>${esc(c.last_note_text)}${c.last_note_more ? "…" : ""}</span><span class="rb-at">${esc(when(c.last_note_at))}${c.notes_n > 1 ? " · latest of " + c.notes_n : ""}</span></div>` : "";
  const more = [c.notes_n ? `notes (${c.notes_n})` : "", c.checks_n ? `lookup trail (${c.checks_n})` : "", c.api_n ? `API results (${c.api_n})` : ""].filter(Boolean);
  const isOpen = st.open.has(c.id);
  const moreBtn = more.length ? `<div class="rb-wide rb-more"><button class="btn" type="button" data-card="${esc(c.id)}" aria-expanded="${isOpen}">${isOpen ? "Hide" : "Show"} ${esc(more.join(", "))}</button></div>` : "";
  return `<article class="rb-card t-${t}${isNew ? " is-new" : ""}" data-id="${esc(c.id)}">
<div>${facBadge(c)}<div class="rb-who">${esc(c.patient) || `<span class="dim">(no name on the card)</span>`}</div>${idline}</div>
<div class="rb-need"><span class="rb-lead">${lead}</span><div class="rb-ask">${esc(hl.h) || `<span class="dim">(nothing written yet)</span>`}</div>${extras.join("")}</div>
<div class="rb-amt">${amt(c.amount) > 0 ? money(amt(c.amount)) : ""}</div>
<div>${isNew ? `<span class="rb-pill new" title="Claude added something after your last note on this card">New</span>` : ""}<span class="rb-pill ${t}">${label}</span><div class="rb-upd">${c.updated ? "updated " + esc(when(c.updated)) : ""}</div></div>
${last}${moreBtn}${isOpen ? detailHtml(st.details.get(c.id)) : ""}
</article>`;
}

// ---- the view: counts, the as-of line, the filters, the search box, the row of lists, the count line, the list, the way back up ----
// A search looks through every card whatever the filter and whatever the list, so while one is typed no filter and no list shows as
// pressed, and choosing a filter or a list clears the search (../client/board.ts): every control always does what it says. The
// count line is its own element so that a screen reader hears it change (the list under it is replaced on every repaint).
export const searching = (st: Pick<BoardState, "query">) => queryTokens(st.query).length > 0;
export function boardCountText(b: Board, st: BoardState): string {
  const n = visibleCards(b, st).length;
  return searching(st) ? `${n} of ${b.items.length} cards match, looking through every card. Choose a list or a filter to clear the search.` : `${n} card${n === 1 ? "" : "s"}`;
}
// What an empty list says (the board's emptyHtml): the sentence names the list and the filter, and `others` are the other lists
// that do hold cards under the same filter - each shows as a button that opens that list ("2 in Denials").
const NOUN: Record<string, string> = Object.assign(Object.create(null), { insurance: "insurance cards", denials: "denial cards", questions: "billing questions" });
export function emptyInfo(b: Board, st: Pick<BoardState, "filter" | "list">): { msg: string; others: [string, number][] } {
  if (st.list === "all") return { msg: st.filter === "new" ? "Nothing new. Every card on your turn already has your latest word on it." : "Nothing here.", others: [] };
  const noun = NOUN[st.list] || listTitle(st.list).toLowerCase() + " cards";
  const by: Record<string, string> = { william: `No ${noun} on your turn.`, new: `No new ${noun}. Every one on your turn already has your latest word on it.`, open: `No open ${noun}.`,
    claude: `No ${noun} on Claude's turn.`, done: `No ${noun} marked done.` };
  const msg = Object.prototype.hasOwnProperty.call(by, st.filter) ? by[st.filter] : `No ${noun} on the board.`;
  const others = CAT.names.filter((c) => c !== st.list).map((c): [string, number] => [c, b.items.filter((it) => it.list === c && passes(it, st.filter)).length]).filter((x) => x[1] > 0);
  return { msg, others };
}
export function boardListHtml(b: Board, st: BoardState): string {
  const show = visibleCards(b, st);
  if (show.length) return show.map((c) => cardHtml(c, st)).join("");
  if (searching(st)) return `<div class="rb-empty">No card matches that.</div>`;
  const e = emptyInfo(b, st);
  const line = e.others.length ? `<div class="rb-else">${e.others.map(([c, n]) => `<button type="button" class="chipbtn" data-l="${esc(c)}">${n} in ${esc(listTitle(c))}</button>`).join("")}</div>` : "";
  return `<div class="rb-empty">${esc(e.msg)}${line}</div>`;
}

const tile = (label: string, value: string, sub = "", cls = "") => `<div class="tile ${cls}"><div class="tile-l">${esc(label)}</div><div class="tile-v">${esc(value)}</div>${sub ? `<div class="tile-s">${esc(sub)}</div>` : ""}</div>`;
// The row of lists, as on the board: it sits right above the cards and picks which list shows; the filters above it go on working
// inside the list. The number on a list is the cards on William's turn in it, with their dollars. Buttons of the page, not links:
// the site finds its views by the address after the #, so a list is never written into the address here.
export function listTabsHtml(b: Board, st: BoardState): string {
  const sum = listSums(b), on = (c: string) => !searching(st) && st.list === c;
  return `<div class="rb-tabs" id="board-l" role="group" aria-label="Lists of the board">${LIST_TABS.map((c) =>
    `<button type="button" class="rb-tab${sum[c].n ? "" : " zero"}" data-l="${esc(c)}" aria-pressed="${on(c)}" title="${esc(listTip(c))}"><span class="rb-tl">${esc(listTitle(c))}</span><span class="rb-vh">, on your turn: </span><span class="chip rb-tn">${esc(listSumText(sum[c]))}</span></button>`).join("")}</div>`;
}
// the line under the row that says what else the map's default list keeps: shown while that list is open
export const keepsShown = (st: Pick<BoardState, "list" | "query">): boolean => !!keepsNote && !searching(st) && st.list === CAT.fallback;
// "Back to the lists", under the cards: shown under a list of three cards or more, as on the board (a long list on a phone ends far
// below the row of lists). Pressing it brings the row back into view and puts the keyboard on the list in use (../client/board.ts).
export const backShown = (b: Board, st: Pick<BoardState, "filter" | "list" | "query">): boolean => visibleCards(b, st).length >= 3;
export function boardShellHtml(b: Board, st: BoardState, now: number = Date.now()): string {
  const n = counts(b);
  const synced = b.synced_at ? new Date(b.synced_at).getTime() : NaN;
  const stale = !isNaN(synced) && now - synced > 36 * 3600_000;
  const asof = b.synced_at && !isNaN(synced)
    ? `${stale ? "The nightly copy has not run since " : "Copied from the board "}${esc(whenLong(b.synced_at))}. Notes and changes made on the board after that show here after the next nightly copy.`
    : "No copy of the board has been recorded yet.";
  // the Your turn tile carries the dollars of William's cards and how many of them are new (the board's tile line, 11/25/2026)
  const mineSub = [n.mineUsd > 0 ? money(n.mineUsd) : "", n.fresh ? n.fresh + " new" : ""].filter(Boolean).join(" · ");
  return `<div class="tiles">${tile("Your turn", String(n.mine), mineSub, "accent")}${tile("Claude's turn", String(n.claude))}${tile("$ waiting", money(n.waiting), "on the open cards")}${tile("Done", String(n.done), "", "ok")}</div>
<p class="rb-asof${stale ? " stale" : ""}">${asof} This page is read-only: to post a note or hand a patient to Claude, <a href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">open the board</a>.</p>
<div class="rb-tools">
<div class="seg" id="board-f" role="group" aria-label="Filter">${FILTERS.map(([k, l, tip]) => `<button type="button" data-f="${k}" aria-pressed="${!searching(st) && st.filter === k}"${tip ? ` title="${esc(tip)}"` : ""}>${esc(l)}</button>`).join("")}</div>
<input id="board-q" type="search" value="${esc(st.query)}" placeholder="Find a patient, chart, facility or plan" aria-label="Find a card" autocomplete="off" spellcheck="false">
</div>
${listTabsHtml(b, st)}
<p id="board-keeps" class="rb-keeps"${keepsShown(st) ? "" : " hidden"}>${esc(keepsNote)}</p>
<p id="board-count" class="rb-count" role="status" aria-live="polite">${esc(boardCountText(b, st))}</p>
<div id="board-list">${boardListHtml(b, st)}</div>
<div id="board-up" class="rb-up"${backShown(b, st) ? "" : " hidden"}><button type="button" class="btn" id="board-up-go" title="Scrolls back up to the row of lists">↑ Back to the lists</button></div>`;
}
