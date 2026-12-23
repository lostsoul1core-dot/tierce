export const $ = <T extends Element = HTMLElement>(sel: string, root: ParentNode = document): T => {
  const el = root.querySelector<T>(sel);
  if (!el) throw new Error(`Missing element: ${sel}`);
  return el;
};
export const $$ = <T extends Element = HTMLElement>(sel: string, root: ParentNode = document): T[] =>
  Array.from(root.querySelectorAll<T>(sel));

export const clamp = (v: number, lo = 0, hi = 1): number => Math.min(hi, Math.max(lo, v));
export const smooth = (v: number): number => { const x = clamp(v); return x * x * (3 - 2 * x); };
/** 0 outside [from,to], 1 inside, eased over `edge` at both ends */
export const windowed = (p: number, from: number, to: number, edge = 0.022): number =>
  smooth((p - from) / edge) * (1 - smooth((p - to) / edge));

export const asset = (path: string): string => `${import.meta.env.BASE_URL}${path}`;
export const media = {
  reduce: matchMedia('(prefers-reduced-motion: reduce)'),
  portrait: matchMedia('(max-aspect-ratio: 899/1000)'),
  fine: matchMedia('(hover: hover) and (pointer: fine)'),
};
