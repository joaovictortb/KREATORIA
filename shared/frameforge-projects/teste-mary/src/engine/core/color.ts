export const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export const toHex = (c: number[]) => '#' + c.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
/** blend two #rrggbb colours (t=0 → a, t=1 → b) */
export const mixHex = (a: string, b: string, t: number) => { const A = hex(a), B = hex(b); return toHex(A.map((v, i) => v + (B[i] - v) * t)); };
export const darken = (c: string, t: number) => mixHex(c, '#000000', t);
export const lighten = (c: string, t: number) => mixHex(c, '#ffffff', t);
