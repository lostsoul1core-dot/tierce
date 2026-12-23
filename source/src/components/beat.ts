import { $, $$, asset, media } from '../lib/dom';
import { streamPack } from '../lib/pack';
import { gsap } from '../lib/scroll';

interface Meta { count: number; x: number; y: number; w: number; h: number; px: [number, number] }
const HZ = 4;

/**
 * Balance, hairspring and escape wheel, rendered as one full oscillation.
 * The escape wheel moves exactly one tooth per cycle, so the loop has no seam.
 */
export function initBeat(): void {
  const view = $('#beat'), canvas = $<HTMLCanvasElement>('canvas', view), ctx = canvas.getContext('2d');
  const buttons = $$<HTMLButtonElement>('[data-tempo]');
  let slow = media.reduce.matches ? 0 : 8, frames: ImageBitmap[] = [], meta: Meta | null = null, visible = false, phase = 0, drawn = -1;

  const press = (): void => buttons.forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.tempo) === slow)));
  press();
  buttons.forEach((b) => b.addEventListener('click', () => { slow = Number(b.dataset.tempo); press(); }));

  const load = async (): Promise<void> => {
    try {
      meta = await fetch(asset('beat/meta.json')).then((r) => r.json()) as Meta;
      const m = meta;
      Object.assign(canvas.style, { left: `${m.x * 100}%`, top: `${m.y * 100}%`, width: `${m.w * 100}%`, height: `${m.h * 100}%` });
      [canvas.width, canvas.height] = m.px;
      const list: ImageBitmap[] = new Array(m.count), jobs: Promise<void>[] = [];
      await streamPack(asset('beat'), (i, blob) => jobs.push(createImageBitmap(blob).then((b) => { list[i] = b; })));
      await Promise.all(jobs);
      frames = list;
    } catch { frames = []; canvas.remove(); $('.tempo').hidden = true; }
  };

  new IntersectionObserver((entries, io) => { if (entries.some((e) => e.isIntersecting)) { io.disconnect(); void load(); } }, { rootMargin: '120% 0px' }).observe(view);
  new IntersectionObserver((entries) => { visible = entries.some((e) => e.isIntersecting); }).observe(view);
  gsap.ticker.add((_t, delta) => {
    if (!visible || !frames.length || !meta || !ctx) return;
    if (slow) phase = (phase + (delta / 1000) * (HZ / slow)) % 1;
    const i = Math.floor(phase * meta.count);
    if (i === drawn) return;
    drawn = i;
    const frame = frames[i];
    if (frame) ctx.drawImage(frame, 0, 0);
  });
}
