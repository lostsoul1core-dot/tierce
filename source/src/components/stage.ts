import { CALLOUTS, film, INDEX, PHASES } from '../data/stage';
import { $, asset, media, smooth, windowed } from '../lib/dom';
import { FrameSequence } from '../lib/frames';
import { streamPack } from '../lib/pack';
import { gsap, ScrollTrigger } from '../lib/scroll';

type Anchors = Record<string, Record<string, [number, number]>>;
interface Mode { dir: 'desk' | 'mob'; count: number; w: number; h: number; radius: number }
interface Box { x: number; y: number; w: number; h: number }
interface Beat { count: number; x: number; y: number; w: number; h: number; frames: ImageBitmap[] }
interface Note { el: HTMLElement; line: HTMLElement; text: HTMLElement; anchor: string; from: number; to: number; y: number; edge?: 'l' | 'r'; flip?: boolean; portrait?: 'l' | 'r'; roomy?: boolean; index: boolean; words: string; short?: string }

const DESK: Mode = { dir: 'desk', count: 241, w: 1920, h: 1080, radius: 10 };
const MOB: Mode = { dir: 'mob', count: 193, w: 900, h: 1500, radius: 6 };
const PAPER = '#F3F1EC';

/** Pinned stage: hero, scroll-driven exploded view, leader lines and the 60-tick scale. */
export class Stage {
  private canvas = $<HTMLCanvasElement>('#sequence');
  private ctx = this.canvas.getContext('2d', { alpha: false }) as CanvasRenderingContext2D;
  private pin = $('.stage__pin');
  private hero = $('#hero');
  private hand = $('#scaleHand');
  private value = $('#scaleValue');
  private hint = $('.scale__hint');
  private valueBox = $('.scale__value');
  private phases = PHASES.map((p) => ({ ...p, el: $(`[data-phase="${p.id}"]`) }));
  private notes: Note[] = [];
  private mode: Mode = media.portrait.matches ? MOB : DESK;
  private seq!: FrameSequence;
  private anchors: Anchors | null = null;
  private size = { w: 0, h: 0, bar: 0, margin: 0 };
  private state = { p: 0 };
  private dirty = true;
  /** 16 crops of the running balance, looped over the first frame while the page rests at the top */
  private beat: Beat | null = null;
  private beatAt = -1;
  /** index of the frame on the canvas */
  private shown = -1;

  async init(): Promise<void> {
    if (media.reduce.matches) { this.still(); return; }
    this.buildNotes();
    this.measure();
    gsap.to(this.state, {
      p: 1, ease: 'none',
      scrollTrigger: { trigger: '#stage', start: 'top top', end: 'bottom bottom', scrub: media.fine.matches ? 0.35 : 0.25 },
      onUpdate: () => { this.dirty = true; },
    });
    gsap.ticker.add(() => { if (this.dirty) this.render(); else if (this.beat && this.shown === 0 && scrollY < innerHeight) this.drawBeat(); });
    addEventListener('resize', () => { this.measure(); this.dirty = true; });
    media.portrait.addEventListener('change', () => { void this.load(); });
    media.reduce.addEventListener('change', () => { if (media.reduce.matches) location.reload(); });
    await this.load();
  }

  private still(): void {
    document.documentElement.classList.add('is-still');
    requestAnimationFrame(() => ScrollTrigger.refresh());
  }

  private async load(): Promise<void> {
    this.seq?.destroy();
    this.mode = media.portrait.matches ? MOB : DESK;
    this.anchors = null;
    this.beat = null;
    this.shown = -1;
    this.notes.forEach((n) => { n.text.textContent = this.wording(n); });
    this.measure();
    const { dir, count, radius } = this.mode;
    const net = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
    // Save-Data: every eighth frame; a slow line: without the in-betweens
    const stride = net?.saveData ? 8 : /2g|3g/.test(net?.effectiveType ?? '') ? 2 : 1;
    const seq = new FrameSequence({ count, radius, stride, base: asset(`seq/${dir}`) });
    this.seq = seq;
    // a decoded neighbour changes nothing on screen, so it costs no repaint
    seq.onFrame = () => { if (seq.current()?.index !== this.shown) this.dirty = true; };
    seq.onBroken = () => { seq.destroy(); this.canvas.classList.remove('is-ready'); this.still(); };
    try { await seq.first(); } catch { this.still(); return; }
    this.render();
    this.canvas.classList.add('is-ready');
    // everything else waits until the page itself has settled
    const start = (): void => {
      void seq.rest();
      void fetch(asset(`seq/${dir}/anchors.json`)).then((r) => r.json()).then((a: Anchors) => { if (this.seq === seq) { this.anchors = a; this.dirty = true; } }).catch(() => undefined);
      void this.loadBeat(dir, seq).catch(() => undefined);
    };
    if (document.readyState === 'complete') start(); else addEventListener('load', start, { once: true });
  }

  private async loadBeat(dir: string, seq: FrameSequence): Promise<void> {
    const meta = await fetch(asset(`seq/${dir}/beat/meta.json`)).then((r) => r.json()) as Omit<Beat, 'frames'>;
    const frames: ImageBitmap[] = new Array(meta.count);
    const jobs: Promise<void>[] = [];
    await streamPack(asset(`seq/${dir}/beat`), (i, blob) => jobs.push(createImageBitmap(blob).then((b) => { frames[i] = b; })));
    await Promise.all(jobs);
    if (this.seq === seq) this.beat = { ...meta, frames };
  }

  private measure(): void {
    const w = this.pin.clientWidth, h = this.pin.clientHeight;
    this.size = { w, h, bar: $('#bar').offsetHeight, margin: parseFloat(getComputedStyle(this.hero).paddingLeft) };
    const dpr = Math.min(devicePixelRatio || 1, 2, 2560 / w);
    this.canvas.width = Math.round(w * dpr);
    this.canvas.height = Math.round(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.ctx.imageSmoothingQuality = 'high';
  }

  /** where the rendered frame lands in the viewport; must match .stage__poster in CSS */
  private box(p: number): Box {
    const { w, h, bar } = this.size, m = this.mode;
    if (m.dir === 'desk') {
      const k = Math.min(w / m.w, h / m.h);
      return { w: m.w * k, h: m.h * k, x: (w - m.w * k) / 2, y: (h - m.h * k) / 2 };
    }
    const bw = Math.min(w, h * 0.86 * (m.w / m.h)), bh = bw * (m.h / m.w);
    return { w: bw, h: bh, x: (w - bw) / 2, y: bar * 0.95 + h * 0.04 * (1 - smooth(p / 0.1)) };
  }

  private buildNotes(): void {
    const root = $('#callouts');
    const add = (note: Omit<Note, 'el' | 'line' | 'text'>): void => {
      const el = document.createElement('div');
      el.className = note.index ? 'co co--index' : 'co';
      el.innerHTML = '<span class="co__line"></span><span class="co__dot"></span><span class="co__text"></span>';
      const text = $('.co__text', el);
      text.textContent = this.wording(note);
      root.append(el);
      this.notes.push({ ...note, el, text, line: $('.co__line', el) });
    };
    CALLOUTS.forEach(({ text, ...c }) => add({ ...c, index: false, words: text }));
    INDEX.forEach(({ text, ...c }, i) => add({ ...c, from: 0.9 + i * 0.004, to: 2, index: true, words: text }));
  }

  private wording(note: Pick<Note, 'words' | 'short'>): string {
    return (this.mode.dir === 'mob' && note.short) || note.words;
  }

  private render(): void {
    this.dirty = false;
    const p = this.state.p, q = film(p), { w, h } = this.size;
    const box = this.box(q);
    this.seq?.seek(q * (this.mode.count - 1));
    const frame = this.seq?.current();
    if (frame) {
      this.ctx.fillStyle = PAPER;
      this.ctx.fillRect(0, 0, w, h);
      this.ctx.drawImage(frame.bitmap, box.x, box.y, box.w, box.h);
      this.shown = frame.index;
      this.beatAt = -1;
      if (this.shown === 0) this.drawBeat(box);
    }
    const out = smooth(p / 0.045);
    this.hero.style.opacity = String(1 - out);
    this.hero.style.transform = `translate3d(0,${-out * 5}vh,0)`;
    this.hero.style.visibility = out >= 1 ? 'hidden' : 'visible';
    for (const { el, from, to } of this.phases) {
      const a = windowed(q, from, to), enter = smooth((q - from) / 0.03);
      el.style.opacity = String(a);
      el.style.visibility = a > 0.01 ? 'visible' : 'hidden';
      el.style.transform = `translate3d(0,${(1 - enter) * 22}px,0)`;
    }
    this.hand.style.transform = `translate3d(${p * 100}%,0,0)`;
    this.value.textContent = String(Math.round(p * 60));
    this.hint.style.opacity = String(1 - smooth(p / 0.03));
    this.valueBox.style.opacity = String(smooth((p - 0.02) / 0.03));
    if (frame) this.renderNotes(q, frame.index, box);
  }

  /** only the window with the balance is repainted: 4 Hz, like the calibre itself */
  private drawBeat(box = this.box(film(this.state.p))): void {
    const b = this.beat;
    if (!b) return;
    const at = Math.floor(((performance.now() / 1000) * 4 % 1) * b.count), tick = b.frames[at];
    if (!tick || at === this.beatAt) return;
    this.beatAt = at;
    this.ctx.drawImage(tick, box.x + b.x * box.w, box.y + b.y * box.h, b.w * box.w, b.h * box.h);
  }

  /** anchors belong to the frame that is on screen, so a dot never slides off its part */
  private renderNotes(p: number, index: number, box: Box): void {
    const anchors = this.anchors?.[index];
    if (!anchors) return;
    const { w, h, margin } = this.size, mob = this.mode.dir === 'mob';
    for (const n of this.notes) {
      const hidden = mob ? !(n.edge || n.portrait) : n.roomy && w < 1100, a = hidden ? 0 : windowed(p, n.from, n.to, 0.02);
      n.el.style.opacity = String(a);
      if (a <= 0) continue;
      const at = anchors[n.anchor];
      if (!at) continue;
      const x = box.x + at[0] * box.w, y = box.y + at[1] * box.h;
      const grow = smooth((p - n.from) / 0.03);
      n.text.style.opacity = String(smooth((p - n.from - 0.02) / 0.014)); // the word appears once the line is almost there
      n.el.style.transform = `translate3d(${x}px,${y}px,0)`;
      if (mob && n.edge) {
        const len = (n.edge === 'r' ? w - margin - x : margin - x) * grow;
        n.line.style.transform = `scale(${len},1)`;
        n.text.style.transform = n.edge === 'r' ? `translate3d(calc(${len}px - 100%),${y < this.size.bar * 1.6 ? '.45em' : '-1.5em'},0)` : `translate3d(${len}px,-1.5em,0)`;
      } else {
        const len = ((mob ? 0.145 : n.y) * h - y) * grow, below = len > 0, flip = mob ? n.portrait === 'l' : n.flip;
        n.line.style.transform = `scale(1,${len})`;
        n.text.style.transform = `translate3d(${flip ? 'calc(-100% - 9px)' : '9px'},${below ? len - 14 : len}px,0)`;
      }
    }
  }
}
