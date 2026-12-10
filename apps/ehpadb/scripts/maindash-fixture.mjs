// PLAIN ENGLISH: the invented figures the Main Dashboard tests draw (scripts/test-maindash.mjs). Five documents in the shapes the
// page's own DATA CONTRACT describes (tools/db/main_dashboard_page.html: status, series, lists, amd, cred), a small table of rows
// as raw.documents would hold them - with older and misleading rows beside the newest, so a test can prove which one is served -
// and, per block of the page, the words and numbers that must be on screen when those documents are drawn.
// EVERY number here is made up for the test: no patient, no payer, no real count and no real dollar figure. The addresses end in
// .invalid, which no network can reach.
// Reads: nothing. Writes: nothing. Never touches: Neon, the practice's data, the network, any file.

// the moment the test browser believes it is: Monday 7 December 2026, 7:40 in the morning in New York
export const NOW = "2026-12-07T12:40:00Z";
export const SOURCE = "main_dashboard";
export const COLLECTIONS = ["status", "series", "lists", "amd", "cred"];
const STAMP = "20261207T1226Z";

// ---- 35 days, oldest first: 3 November to 7 December. The last seven are written out, the days before follow a small rule. -----------
const DAY = 864e5, first = Date.UTC(2026, 10, 3, 12);
const days = Array.from({ length: 35 }, (_v, i) => new Date(first + i * DAY).toISOString().slice(0, 10));
const early = (rule) => Array.from({ length: 28 }, (_v, i) => rule(i));
const work = (i) => i % 7 < 5;   // a made-up working week
const series = {
  schema: "ehpa-dashboard-series/1", stamp: STAMP, at: "2026-12-07T12:26:00Z",
  days: {
    d: days,
    //                                                            Dec 1  2   3   4   5   6   7
    pulled: [...early((i) => (work(i) ? 12 + ((i * 5) % 11) : 0)), 18, 22, 29, 17, 0, 23, 0],
    pulled_not: [...early(() => 0), 0, 1, 0, 0, 0, 2, 0],
    dos: [...early((i) => (work(i) ? 14 + ((i * 3) % 9) : 6)), 21, 19, 24, 26, 14, 11, 0],
    dos_hosp: [...early((i) => (work(i) ? 10 + ((i * 3) % 7) : 5)), 15, 14, 17, 19, 12, 9, 0],
    dos_not: [...early(() => 0), 0, 0, 1, 0, 0, 0, 0],
    casc_checked: [...early((i) => (i < 20 ? null : 100 + (i % 9))), 112, 108, 121, 117, 104, 99, 118],
    casc_changed: [...early((i) => (i < 20 ? null : 3 + (i % 4))), 7, 5, 11, 6, 4, 3, 9],
    casc_dollars: [...early((i) => (i < 20 ? null : 400 + 60 * (i % 5))), 1850, 920, 3140, 1275, 610, 480, 2360],
    sub_n: [...early((i) => (work(i) ? 2 + (i % 3) : 0)), 3, 4, 4, 0, 0, 5, 9],
    sub_usd: [...early((i) => (work(i) ? 1500 + 300 * (i % 4) : 0)), 3800, 4700, 5100, 0, 0, 6900, 12250],
  },
};

const status = {
  schema: "ehpa-dashboard-status/1", stamp: STAMP, at: "2026-12-07T12:26:00Z", by: "billing run", today: "2026-12-07",
  feed: { newest_file: "the feed file of Dec 6", last_ingest_at: "2026-12-07T01:35:00Z", last_ingest_entered: 23, last_check_at: "2026-12-07T11:34:00Z", last_check_result: "nothing_new", newest_dos: "2026-12-06" },
  columns: {
    at: "2026-12-07T12:20:00Z", charge_review: 17, claim_inspector: 4, unbilled: 31, exclusions: 6,
    trend: { at: ["2026-12-06T06:20:00Z", "2026-12-06T12:20:00Z", "2026-12-06T18:20:00Z", "2026-12-07T00:20:00Z", "2026-12-07T06:20:00Z", "2026-12-07T12:20:00Z"],
      charge_review: [11, 13, 12, 15, 16, 17], claim_inspector: [6, 5, 5, 4, 4, 4], unbilled: [24, 26, 27, 29, 30, 31], exclusions: [6, 6, 6, 6, 6, 6] },
    lines: [{ column: "unbilled", text: "waiting on a coverage answer", visits: 12 }, { column: "charge_review", text: "new since yesterday", visits: 5 }],
  },
  processes: [
    { key: "feed", label: "Feed pull", cadence: "daily", expect_every_h: 24, last_at: "2026-12-07T01:35:00Z", last_ok: true, headline: "23 entered" },
    { key: "engine", label: "Billing engine", cadence: "every 2 hours", expect_every_h: 2, last_at: "2026-12-07T11:30:00Z", last_ok: true, headline: "no change" },
    { key: "columns", label: "Columns and ERA pass", cadence: "every 6 hours", expect_every_h: 6, last_at: "2026-12-07T08:10:00Z", last_ok: true, headline: "four columns read" },
    { key: "cascade", label: "Nightly cascade", cadence: "nightly", expect_every_h: 24, last_at: "2026-12-07T05:35:00Z", last_ok: true, headline: "118 checked" },
    { key: "sync", label: "Database sync", cadence: "daily", expect_every_h: 24, last_at: "2026-12-05T02:00:00Z", last_ok: true, headline: "copied" },   // older than 36 hours: late
  ],
  pages: [
    { title: "Example Billing Button", url: "https://pages.invalid/billing-button", group: "billing" },
    { title: "Example Outstanding Claims", url: "https://pages.invalid/outstanding-claims", group: "billing" },
    { title: "Example Denials Board", url: "https://pages.invalid/denials-board", group: "billing" },
    { title: "Example Practice Database", url: "https://pages.invalid/practice-database", group: "practice" },
    { title: "Example Credentialing Board", url: "https://pages.invalid/credentialing-board", group: "practice" },
    { title: "Example Home", url: "https://pages.invalid/home", group: "practice" },
    // two addresses the page must not turn into links: it sets https:// addresses only
    { title: "Plain http is not linked", url: "http://pages.invalid/plain", group: "practice" },
    { title: "A path is not linked", url: "/dashboard/elsewhere", group: "billing" },
  ],
  targets: { column_max: 20, hospital_min: 15, hospital_max: 20, expected_share: 0.5 },
  notes: ["Invented figures for the offline test."],
};

const lists = {
  schema: "ehpa-dashboard-lists/1", stamp: "20261207T1150Z", at: "2026-12-07T11:50:00Z", as_of: "2026-12-07T11:50:00Z",
  insurance: { n: 14, usd: 5320, new: 2, url: "https://pages.invalid/insurance", top: [{ label: "Coverage ended", n: 6, usd: 2100 }, { label: "No coverage on file", n: 5, usd: 1980 }, { label: "Another payer is first", n: 3, usd: 1240 }] },
  denials: { n: 9, usd: 4410, new: 1, url: "https://pages.invalid/denials", top: [{ label: "Timely filing", n: 4, usd: 2050 }, { label: "Missing information", n: 3, usd: 1360 }, { label: "Duplicate", n: 2, usd: 1000 }] },
  questions: { n: 6, usd: 2890, new: 0, url: "https://pages.invalid/questions", top: [{ label: "Place of service", n: 4, usd: 1900 }, { label: "Modifier", n: 2, usd: 990 }] },
  claude: { n: 3, usd: 700 },
};

const amd = {
  schema: "ehpa-dashboard-amd/1", stamp: "20261207T1205Z", at: "2026-12-07T12:05:00Z",
  submissions: { from: "2026-11-24", to: "2026-12-07", claims: 37, dollars: 48250, expected: 24125, posted: 9870, as_of: "2026-12-07T12:05:00Z",
    days: { d: days.slice(21), n: [2, 3, 0, 0, 0, 4, 3, 3, 4, 4, 0, 0, 5, 9], usd: [2100, 3900, 0, 0, 0, 5200, 4300, 3800, 4700, 5100, 0, 0, 6900, 12250] } },
  efficiency: { as_of: "2026-12-07T12:05:00Z", months: [
    { label: "Nov", service_received: 2.4, service_posted: 23.6, service_billed: 6.3, received_posted: 21.2, posted_billed: 1.8 },
    { label: "Dec", service_received: 3.1, service_posted: 19.4, service_billed: 5.7, received_posted: 16.3, posted_billed: 2.2 }] },
  financial: { thru: "2026-12-06", prev_label: "Nov", cur_label: "Dec", rows: [
    { key: "days_in_ar", label: "Days in A/R", cur: 41.5, pct: -3.2, unit: "days" },
    { key: "total_ar", label: "Total A/R", cur: 183400, pct: 2.1, unit: "usd" },
    { key: "unbilled", label: "Unbilled", cur: 12650, pct: -8.4, unit: "usd" },
    { key: "excluded", label: "Excluded", cur: 3900, pct: 0, unit: "usd" },
    { key: "encounters", label: "Encounters", cur: 412, pct: 5.5, unit: "n" },
    { key: "charges", label: "Charges", cur: 96200, pct: 4.3, unit: "usd" },
    { key: "payments", label: "Payments", cur: 58700, pct: -1.9, unit: "usd" },
    { key: "adjustments", label: "Adjustments", cur: 21300, pct: 6.6, unit: "usd" }] },
};

const cred = {
  schema: "ehpa-dashboard-cred/1", stamp: "20261207T1100Z", at: "2026-12-07T11:00:00Z",
  next: { title: "Renew the enrollment with an invented payer", why: "The current enrollment ends this month", usd_blocked: 7600, due: "2026-12-16", next_step: "Send the signed form", url: "https://pages.invalid/credentialing" },
  counts: { overdue: 1, due_14: 3, open: 8 },
};

const copy = (v) => JSON.parse(JSON.stringify(v));
// the five documents the page must end up drawing, each with the id of its row
export const docs = () => copy({ status: { id: STAMP, data: status }, series: { id: STAMP, data: series }, lists: { id: lists.stamp, data: lists }, amd: { id: amd.stamp, data: amd }, cred: { id: cred.stamp, data: cred } });

// ---- the table as raw.documents would hold it: the five rows above among rows that must NOT be served ----------------------------------
// Each misleading row carries a loud number (7777, 8888, 9999, 5555, 6666) that appears nowhere in the documents above.
export const LOUD = ["7777", "8888", "9999", "5555", "6666"];
export const rows = () => copy([
  // an older status report
  { source: SOURCE, collection: "status", doc_id: "20261206T1226Z", body: { ...status, stamp: "20261206T1226Z", at: "2026-12-06T12:26:00Z", columns: { ...status.columns, charge_review: 7777 } } },
  { source: SOURCE, collection: "status", doc_id: STAMP, body: status },
  // a status report with no time of its own and the highest id of all: a document without a time comes last, whatever its id
  { source: SOURCE, collection: "status", doc_id: "20261299T0000Z", body: { ...status, stamp: "20261299T0000Z", at: undefined, columns: { ...status.columns, charge_review: 8888 } } },
  // another source's document in a collection of the same name, newer than everything: never the dashboard's
  { source: "practice_db", collection: "status", doc_id: "20261208T0000Z", body: { ...status, at: "2026-12-08T00:00:00Z", columns: { ...status.columns, charge_review: 9999 } } },
  { source: SOURCE, collection: "series", doc_id: STAMP, body: series },
  // two lists reports written in the same second: the higher id is the one served
  { source: SOURCE, collection: "lists", doc_id: "20261207T1149Z", body: { ...lists, stamp: "20261207T1149Z", insurance: { ...lists.insurance, n: 5555 } } },
  { source: SOURCE, collection: "lists", doc_id: lists.stamp, body: lists },
  { source: SOURCE, collection: "amd", doc_id: amd.stamp, body: amd },
  { source: SOURCE, collection: "cred", doc_id: cred.stamp, body: cred },
  // a collection of this source the page does not read
  { source: SOURCE, collection: "snapshots", doc_id: "20261207T1230Z", body: { at: "2026-12-07T12:30:00Z", columns: { charge_review: 6666 } } },
]);

// a newer status report, as the next scheduled run would write it at 7:38: one more visit in Charge Review (18, not 17). A test adds
// it to the table and presses the page's Refresh; AFTER_REFRESH is what must be on screen then.
export const newerStatusRow = () => copy({ source: SOURCE, collection: "status", doc_id: "20261207T1238Z",
  body: { ...status, stamp: "20261207T1238Z", at: "2026-12-07T12:38:00Z", columns: { ...status.columns, at: "2026-12-07T12:36:00Z", charge_review: 18, trend: { ...status.columns.trend, charge_review: [11, 13, 12, 15, 16, 18] } } } });
export const AFTER_REFRESH = { "#fresh": ["Updated 7:38 AM ET", "2 min ago"], "#sq-columns": ["Charge Review", "18"] };

// what the one question of src/maindash.ts answers over those rows - the same rule, written a second time in plain JavaScript:
// the rows of one source and of the collections asked for; within a collection the newest time first (compared as text, a row
// without a time last), then the higher id; the first row of each collection.
export function newestPerCollection(table, source, names) {
  const text = (v) => (typeof v === "string" ? v : null);
  const picked = table.filter((r) => r.source === source && names.includes(r.collection)).sort((a, b) => {
    if (a.collection !== b.collection) return a.collection < b.collection ? -1 : 1;
    const x = text(a.body?.at), y = text(b.body?.at);
    if (x !== y) { if (x === null) return 1; if (y === null) return -1; return x < y ? 1 : -1; }
    return a.doc_id === b.doc_id ? 0 : a.doc_id < b.doc_id ? 1 : -1;
  });
  const seen = new Set();
  return picked.filter((r) => (seen.has(r.collection) ? false : (seen.add(r.collection), true))).map((r) => ({ collection: r.collection, doc_id: r.doc_id, body: r.body }));
}

// ---- what must be on screen at NOW, block by block: the numbers above ------------------------------------------------------------------
// Each text is a number, a date or a label OF THE DOCUMENTS, with no more of the page's own wording than it takes to tell one
// number from another. The page's owner may reword a caption or reorder a line any day ("thru Dec 6, Nov vs Dec" became
// "Dec vs Nov, thru Dec 6" on 12/07/2026) and that must not stop the site's test - a number that is gone must.
export const SQUARES = ["sq-pulled", "sq-dos", "sq-cascade", "sq-columns", "sq-sub", "sq-eff", "sq-insurance", "sq-denials", "sq-questions"];
export const EXPECT = {
  "#fresh": ["Updated 7:26 AM ET", "14 min ago", "by billing run"],
  "#sq-pulled": ["23 entered", "Dec 6", "6:34 AM", "nothing new", "peak 29 on Dec 3", "5 of 7 days had visits pulled into AdvancedMD"],
  "#sq-dos": ["latest date of service", "Dec 6", "hospital 9", "peak 26 on Dec 4", "6 of 7 days carry feed encounters"],
  "#sq-cascade": ["118 checked, 9 changed last night", "7 nights", "779 checked", "45 changed", "$10,635 re-sent"],
  "#sq-columns": ["Charge Review", "17", "Claim Inspector", "Unbilled", "31", "Exclusions", "waiting on a coverage answer", "(12)", "new since yesterday", "(5)"],
  "#sq-sub": ["$48,250", "37 claims", "Nov 24", "Dec 7", "about half expected: $24,125", "$9,870"],
  "#sq-eff": ["Dec", "Nov", "3.1", "19.4", "5.7", "16.3", "2.2", "23.6"],
  "#sq-insurance": ["14", "$5,320", "pending", "2 new", "Coverage ended", "$2,100"],
  "#sq-denials": ["9", "$4,410", "pending", "1 new", "Timely filing", "$2,050"],
  "#sq-questions": ["6", "$2,890", "pending", "Place of service", "$1,900"],
  "#fin": ["thru Dec 6", "Nov", "Days in A/R", "41.5", "$183,400", "$12,650", "$3,900", "412", "$96,200", "$58,700", "$21,300", "8.4%"],
  "#cred": ["1 overdue", "3 due in 14 days", "8 open", "Renew the enrollment with an invented payer", "$7,600", "blocked", "Dec 16", "(in 9 days)", "Send the signed form"],
  "#runs": ["1 late", "Feed pull", "Billing engine", "Columns and ERA pass", "Nightly cascade", "Database sync", "2 days ago"],
  "#links": ["Example Billing Button", "Example Outstanding Claims", "Example Denials Board", "Example Practice Database", "Example Credentialing Board", "Example Home"],
};
// ---- the page's one notice line, in the page's own words -----------------------------------------------------------------------------------
// The page words this line itself (renderBar in the page file): a few plain words in the line and, when a read failed, what
// failed and its code in the line's title (what shows when the pointer rests on the line). Only the words it takes to tell the
// cases apart are written here, so the page's owner may reword the rest of the sentence any day.
// 12/07/2026: the line used to carry the site's own sentence and its code ("The practice database answered with an error",
// internal). The page as it is now says "The page could not read its database just now. ..." in the line and keeps the site's
// sentence and code in the title - scripts/test-maindash.mjs looks for them there.
export const NOTICE = { nothingYet: "Nothing has been reported", readFailed: "could not read its database" };
// figures that must be gone from the screen once the page has ended
export const FIGURES = ["$48,250", "$183,400", "779 checked", "$10,635", "$7,600", "23 entered", "Renew the enrollment", "Example Billing Button", "14 min ago"];
// every address the page may link to with these documents: the https ones of the fixture, and nothing else
export const LINKS = [...status.pages.map((p) => p.url).filter((u) => u.startsWith("https://")), lists.insurance.url, lists.denials.url, lists.questions.url, cred.next.url];

// ---- what the page itself leaves out, written down (so that anything MORE is a failure) --------------------------------------------------
// Where a block is too small for all its lines the page leaves a whole line out rather than squeeze the block. The site serves
// the page WITHOUT its two web fonts (it ships none), so the page shows in the fallback fonts it names, which are a little wider -
// and a footer line can go missing that way without anyone noticing. So the lines the page may leave out are written down here:
// scripts/test-maindash.mjs measures every layout and every window the page offers at both screen sizes, and a whole line left
// out that is not on this list is a failure. Each entry: the block, and words the line holds.
// THE LIST FOLLOWS THE PAGE. It was read off two versions of the page on 12/07/2026 (the one in this branch, and the one being
// worked on that day), in the page's own fonts and in the fallback fonts. When a new design of the page leaves another line out,
// the test stops and names it: the page's owner then either gives the line room or - when leaving it out is meant - adds it here.
export const LEAVES_OUT = [
  { block: "#sq-pulled", has: "days had visits pulled into AdvancedMD" },   // the footer under the graph
  { block: "#sq-dos", has: "days carry feed encounters" },                  // the footer under the graph
  { block: "#sq-dos", has: "peak 26 on Dec 4" },   // the line above that footer: left out in the layouts B, C and E by the newer page (in its own fonts too)
  { block: "#sq-cascade", has: "nights" },         // the footer under the graph
  { block: "#sq-sub", has: "Nov 24" },             // the dates under the total, in the side-rails layout on a 1280x720 screen
  // the second and third count of the credentialing block: the newer page shows only "1 overdue" in its layout D (in its own
  // fonts too) - told to the page's owner on 12/07/2026 as something to look at, not as the site's doing
  { block: "#cred", has: "3 due in 14 days" },
  { block: "#cred", has: "8 open" },
];
// Of those, the lines that only the fallback fonts lose - they fit in the page's own fonts. Known, and handed to the page's
// owner (give the footer room, or let the site serve the fonts). Checked only when the test is given the page's font files
// (--fonts <folder>): it then draws the page both ways, and a line lost with fallback fonts only that is not listed here fails.
export const FONT_LOSSES = [
  { block: "#sq-pulled", has: "days had visits pulled into AdvancedMD" },
  { block: "#sq-cascade", has: "nights" },
];
