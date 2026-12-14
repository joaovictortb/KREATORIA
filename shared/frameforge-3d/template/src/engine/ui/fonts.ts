import { continueRender, delayRender, staticFile } from 'remotion';
let started = false;
/** Loads the bundled fonts once and holds the render until they're ready (so text never flashes in a fallback font). */
export function loadFonts() {
  if (started || typeof document === 'undefined') return; started = true;
  const h = delayRender('fonts');
  const faces = [['Inter', 800, 'fonts/Inter-ExtraBold.otf'], ['Inter', 900, 'fonts/Inter-Black.otf']] as const;
  Promise.all(faces.map(([fam, w, f]) => new FontFace(fam, `url(${staticFile(f)})`, { weight: String(w) }).load().then((ff) => { (document.fonts as any).add(ff); })))
    .catch((e) => console.warn('font load failed', e)).finally(() => continueRender(h));
}
export const FONT = "Inter, 'Helvetica Neue', Arial, sans-serif";
