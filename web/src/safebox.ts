// The safe-box insets: how far the flock stays from each canvas edge, as a
// pure function so the ?air= law can be tested by running it. collage.ts owns
// the box itself (CollageEngine.safeBox); this module has no imports on
// purpose, because collage.ts cannot be loaded without a browser.

/** Insets in canvas px for a W×H canvas. `air` is PROFILE.air: (0, 1] scales
 *  every inset; null or absent is exactly 1, today's law unchanged. The pixel
 *  FLOORS were tuned for browser canvases; on the wall's zoomed viewport
 *  (353×471 at 1.7×, 273×364 at 2.2×) they dominate the percentages and eat
 *  the glass — the packer's shrink-to-fit loop then caps the whole flock at
 *  the shrunken safe box. air < 1 hands that glass back. */
export function safeInsets(
  W: number,
  H: number,
  air?: number | null,
): { side: number; top: number; bottom: number } {
  const a = air ?? 1;
  const side = Math.max(24, W * 0.05) * a; // side gutters (clears parakeet-tail tangents)
  // TITLE CLEAR ZONE: reserve the whole display-headline band at the top so no
  // bird (parakeet head et al.) can tangent RECENTLY — in BOTH collage-landing
  // and chrome-free frame modes. Deliberately generous: a large display title
  // plus its top offset, so the clamp keeps the cluster wholly beneath it.
  const top = Math.max(96, H * 0.2) * a; // top: display title band + filter/menu row
  // Bottom: nav + counter + colophon, but pulled in from the old 0.15 so the
  // cluster's baseline extends into the lower third (kills the dead bottom zone).
  const bottom = Math.max(56, H * 0.12) * a;
  return { side, top, bottom };
}
