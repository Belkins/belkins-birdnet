// The wall's composition knobs: ?seed= / ?air= / ?herocap= parsing, the
// seeded pose dice, and the safe-box air law (safeInsets, run, not read).
// Every test loads its own PROFILE, so the tests pass in any order.
//
// The seed exists for exactly one promise: APPLY paints the composition the
// panel previewed. That promise dies silently — swap the hash back to
// Math.random(), drop the digits-only guard, half-apply an inset — and every
// suite stays green while the wall paints strangers again. Each clause is
// pinned here as a fact.

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import type { LoadHookSync, ResolveHookSync } from 'node:module';
import { test } from 'node:test';

// ── the two-line bundler shim (verbatim from jardine.test.ts / lab.test.ts) ──
const resolve: ResolveHookSync = (spec, ctx, next) => {
  if (spec.startsWith('.') && !/\.[a-z]+$/i.test(spec)) {
    try {
      return next(`${spec}.ts`, ctx);
    } catch {
      /* not a .ts sibling — fall through to Node's own resolution */
    }
  }
  return next(spec, ctx);
};
const load: LoadHookSync = (url, ctx, next) => {
  const r = next(url, ctx);
  // profile.ts reads import.meta.env for its VITE_* fallbacks; there is no
  // bundler here, so it becomes an empty object (query params still win).
  if (url.includes('/src/profile.ts') || url.endsWith('/src/config.ts')) {
    return {
      ...r,
      source: String(r.source).replaceAll('import.meta.env', '({})'),
      format: 'module-typescript',
    };
  }
  // A cache-busted flight.ts gets a profile busted with the same token, so
  // its PROFILE is frozen by the location.search live at THIS import, never
  // by whichever test happened to load the bare './profile' first.
  const busted = /\/src\/flight\.ts\?t=([^&#]+)$/.exec(url);
  if (busted) {
    const src = String(r.source);
    const bare = "from './profile';";
    if (!src.includes(bare)) throw new Error(`flight.ts no longer imports ${bare}`);
    return {
      ...r,
      source: src.replace(bare, `from './profile.ts?t=${busted[1]}';`),
      format: 'module-typescript',
    };
  }
  return r;
};
registerHooks({ resolve, load });

type ProfileMod = typeof import('../src/profile');
type FlightMod = typeof import('../src/flight');
type SafeboxMod = typeof import('../src/safebox');

/** A freshly-frozen PROFILE for one query string (cache-busted import). */
async function profileFor(search: string): Promise<ProfileMod> {
  (globalThis as Record<string, unknown>).location = { search };
  return (await import(`../src/profile.ts?t=${Math.random()}`)) as ProfileMod;
}

/** A fresh flight.ts whose PROFILE is frozen by this query string. */
async function flightFor(search: string): Promise<FlightMod> {
  (globalThis as Record<string, unknown>).location = { search };
  return (await import(`../src/flight.ts?t=${Math.random()}`)) as FlightMod;
}

/** Source with comments stripped (the self-matching-grep guard from
 *  catalog.test.ts — prose quoting a pattern must never satisfy it). */
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');

// ── rollPose honours a pinned seed ──────────────────────────────────────────

test('a pinned seed makes rollPose deterministic and hash-driven', async () => {
  const flight = await flightFor('?seed=777');
  const { rollPose, seededRoll, FLY_PROB, FLIGHT_ASPECT, canFly } = flight;

  const flyers = Object.keys(FLIGHT_ASPECT);
  assert.ok(flyers.length >= 5, 'the flight roster exists');

  for (const slug of flyers) {
    const first = rollPose(slug);
    for (let i = 0; i < 20; i++) {
      assert.equal(rollPose(slug), first, `${slug}: twenty rolls, one answer`);
    }
    const expected = seededRoll(777, slug) < FLY_PROB ? 2 : 1;
    assert.equal(first, expected, `${slug}: the roll IS the hash`);
  }
  assert.ok(!canFly('no-such-bird'));
  assert.equal(rollPose('no-such-bird'), 1, 'a non-flyer never rolls flight');
});

test('seededRoll is pure, order-free, seed-sensitive and in [0,1)', async () => {
  const { seededRoll } = await flightFor('?');
  const slugs = ['erithacus-rubecula', 'psittacula-krameri', 'apus-apus', 'pica-pica'];
  // Stable: the same (seed, slug) always lands on the same value — and the
  // value is a pure function of the pair, so call order cannot matter.
  const forward = slugs.map((s) => seededRoll(9001, s));
  const backward = [...slugs].reverse().map((s) => seededRoll(9001, s));
  assert.deepEqual(forward, backward.reverse());
  assert.deepEqual(slugs.map((s) => seededRoll(9001, s)), forward);
  // Seed-sensitive: neighbouring seeds must not reproduce the whole vector
  // (a finisher-less hash would make seed and seed+1 near-identical).
  const shifted = slugs.map((s) => seededRoll(9002, s));
  assert.notDeepEqual(forward, shifted);
  // Range: every draw is a probability.
  for (const seed of [1, 777, 2147483647]) {
    for (const s of slugs) {
      const v = seededRoll(seed, s);
      assert.ok(v >= 0 && v < 1, `${seed}/${s} -> ${v}`);
    }
  }
});

// ── ?seed= parsing: the daemon's "0 = not baked" contract, mirrored ─────────

test('?seed= accepts only a bare positive int31 — 0 and disguises stay null', async () => {
  assert.equal((await profileFor('?seed=1')).PROFILE.seed, 1);
  assert.equal((await profileFor('?seed=2147483647')).PROFILE.seed, 2147483647);
  for (const bad of ['0', '-1', '2147483648', '1e3', '0x10', '1.5', 'abc', '']) {
    assert.equal((await profileFor(`?seed=${bad}`)).PROFILE.seed, null, `seed=${bad}`);
  }
  assert.equal((await profileFor('?')).PROFILE.seed, null, 'absent = free roll');
});

// ── the raised superset ceilings the panel/PHP/daemon rely on ───────────────

test('?herocap= superset admits the raised 0.6 ceiling, no further', async () => {
  assert.equal((await profileFor('?herocap=0.6')).PROFILE.heroCap, 0.6);
  assert.equal((await profileFor('?herocap=0.601')).PROFILE.heroCap, null);
});

test('?air= is (0, 1]: 1 in, 0 and overshoot out, absent null', async () => {
  assert.equal((await profileFor('?air=1')).PROFILE.air, 1);
  assert.equal((await profileFor('?air=0.55')).PROFILE.air, 0.55);
  assert.equal((await profileFor('?air=0')).PROFILE.air, null);
  assert.equal((await profileFor('?air=1.001')).PROFILE.air, null);
  assert.equal((await profileFor('?')).PROFILE.air, null);
});

// ── safeInsets: the air law, run ────────────────────────────────────────────
// CollageEngine needs a real canvas, so the inset arithmetic lives in a pure
// function and is RUN here. It pins the two clauses that die silently: absent
// = exactly 1 (the public museum unchanged), and ALL THREE insets scale by air
// — dropping or doubling it on one of them half-applies the knob with nothing
// red anywhere. Expected values are written out: 353×471 is the wall's canvas
// at zoom 1.7 (side and top sit on their floors there, bottom on its 12%), and
// 1920×1080 a desktop canvas where every percentage beats its floor.

const near = (actual: number, expected: number, what: string) =>
  assert.ok(Math.abs(actual - expected) < 1e-9, `${what}: ${actual}, expected ${expected}`);

function assertInsets(
  got: { side: number; top: number; bottom: number },
  want: [side: number, top: number, bottom: number],
  what: string,
) {
  assert.deepEqual(Object.keys(got).sort(), ['bottom', 'side', 'top'], what);
  near(got.side, want[0], `${what} side`);
  near(got.top, want[1], `${what} top`);
  near(got.bottom, want[2], `${what} bottom`);
}

test('safeInsets scales every inset by air, and absent means exactly 1', async () => {
  const { safeInsets } = (await import('../src/safebox.ts')) as SafeboxMod;
  // absent (undefined) and PROFILE.air's own "absent" (null) are both 1
  assertInsets(safeInsets(353, 471), [24, 96, 56.52], 'wall, air absent');
  assertInsets(safeInsets(353, 471, null), [24, 96, 56.52], 'wall, air null');
  assertInsets(safeInsets(353, 471, 1), [24, 96, 56.52], 'wall, air 1');
  // air 0.5 halves every inset, the top band included
  assertInsets(safeInsets(353, 471, 0.5), [12, 48, 28.26], 'wall, air 0.5');
  assertInsets(safeInsets(1920, 1080), [96, 216, 129.6], 'desktop, air absent');
  assertInsets(safeInsets(1920, 1080, 0.5), [48, 108, 64.8], 'desktop, air 0.5');
});

// safeBox itself cannot run here (no canvas), so its one line of wiring is
// pinned in source: it must hand PROFILE.air through untouched.
test('safeBox takes its insets from safeInsets with PROFILE.air', () => {
  const src = stripComments(
    readFileSync(new URL('../src/collage.ts', import.meta.url), 'utf8'),
  );
  assert.match(src, /const \{ side, top, bottom \} = safeInsets\(W, H, PROFILE\.air\);/);
  assert.match(src, /return \{ L: side, T: top, R: W - side, B: H - bottom \};/);
});
