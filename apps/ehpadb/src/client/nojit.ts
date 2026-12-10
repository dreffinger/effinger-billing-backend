// PLAIN ENGLISH: one setting for the schema library inside the Neon Auth client (zod), made BEFORE that library loads - which is why
// it is a file of its own, imported first by src/client/session.ts. Left alone, the library tests once whether the browser lets a
// script build code from text ("new Function") to speed itself up. This site's policy forbids exactly that (Content-Security-Policy:
// script-src 'self'), so the test can only fail - and the browser counts each failure as a violation of the policy. "jitless" tells
// the library not to try. Nothing else changes: with the test failing, it already worked the slower way on every page of this site.
// Reads: nothing. Writes: one flag on the page's global object (__zod_globalConfig.jitless), in memory only.
// Never touches: storage, the network, the page, the practice database.
const scope = globalThis as { __zod_globalConfig?: Record<string, unknown> };
scope.__zod_globalConfig = { ...(scope.__zod_globalConfig || {}), jitless: true };
export {};
