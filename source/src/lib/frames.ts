import { streamPack } from './pack';

export interface SequenceOptions {
  count: number;
  /** folder with the first frame as a plain file and the rest as a streamed pack */
  base: string;
  /** decoded frames kept on each side of the playhead */
  radius: number;
  /** load only every n-th frame (Save-Data) */
  stride?: number;
}

/**
 * Scroll-driven frame sequence.
 * Compressed frames stay in memory as blobs (a few MB); decoded bitmaps are created
 * around the playhead only and closed as soon as it moves on, so a phone never holds
 * the whole animation as raw pixels.
 */
export class FrameSequence {
  readonly count: number;
  private blobs: (Blob | null)[];
  private bitmaps = new Map<number, ImageBitmap>();
  private decoding = new Set<number>();
  private abort = new AbortController();
  private head = 0;
  onFrame: (() => void) | null = null;
  onBroken: (() => void) | null = null;

  constructor(private opts: SequenceOptions) {
    this.count = opts.count;
    this.blobs = new Array<Blob | null>(opts.count).fill(null);
  }

  async first(): Promise<void> {
    const res = await fetch(`${this.opts.base}/000.webp`);
    if (!res.ok) throw new Error('First frame is unavailable');
    this.blobs[0] = await res.blob();
    await this.decode(0);
  }

  /** every 16th frame first, then 8th, 4th… scrubbing works long before the last byte lands */
  async rest(): Promise<void> {
    try {
      await streamPack(this.opts.base, (index, blob) => { this.blobs[index] = blob; this.prefetch(); }, { signal: this.abort.signal, stride: this.opts.stride });
    } catch {
      const loaded = this.blobs.filter(Boolean).length;
      if (!this.abort.signal.aborted && loaded < 12) this.onBroken?.();
    }
  }

  private async decode(index: number): Promise<void> {
    const blob = this.blobs[index];
    if (!blob || this.bitmaps.has(index) || this.decoding.has(index)) return;
    this.decoding.add(index);
    try {
      const bitmap = await createImageBitmap(blob);
      const far = Math.abs(index - this.head) > this.opts.radius + 2 && Boolean(this.blobs[this.head]);
      if (this.abort.signal.aborted || far) bitmap.close();
      else { this.bitmaps.set(index, bitmap); this.onFrame?.(); }
    } catch { this.blobs[index] = null; } finally { this.decoding.delete(index); }
  }

  seek(index: number): void {
    this.head = Math.round(Math.min(this.count - 1, Math.max(0, index)));
    for (const [i, bitmap] of this.bitmaps) {
      if (this.bitmaps.size > 1 && Math.abs(i - this.head) > this.opts.radius + 2) { bitmap.close(); this.bitmaps.delete(i); }
    }
    this.prefetch();
  }

  private prefetch(): void {
    if (this.blobs[this.head]) void this.decode(this.head);
    else void this.decode(this.nearestLoaded());
    for (let d = 1; d <= this.opts.radius && this.decoding.size < 4; d++) {
      void this.decode(Math.min(this.count - 1, this.head + d));
      void this.decode(Math.max(0, this.head - d));
    }
  }

  private nearestLoaded(): number {
    for (let d = 1; d < this.count; d++) {
      if (this.blobs[this.head - d]) return this.head - d;
      if (this.blobs[this.head + d]) return this.head + d;
    }
    return 0;
  }

  /** the exact frame, or the closest one that is already decoded */
  current(): { index: number; bitmap: ImageBitmap } | null {
    let best: { index: number; bitmap: ImageBitmap } | null = null;
    for (const [index, bitmap] of this.bitmaps) {
      if (!best || Math.abs(index - this.head) < Math.abs(best.index - this.head)) best = { index, bitmap };
    }
    return best;
  }

  destroy(): void {
    this.abort.abort();
    this.bitmaps.forEach((b) => b.close());
    this.bitmaps.clear();
    this.blobs.fill(null);
  }
}
