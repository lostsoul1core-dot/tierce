interface PackIndex {
  parts: string[];
  /** [frame, part, offset, length], in the order the bytes arrive */
  frames: [number, number, number, number][];
}

/**
 * Many small WebP files in one or two streamed requests.
 * Frames are cut out of the stream as soon as their last byte lands.
 */
export async function streamPack(
  base: string,
  onFrame: (index: number, blob: Blob) => void,
  opts: { signal?: AbortSignal; stride?: number } = {},
): Promise<number> {
  const index = await fetch(`${base}/pack.json`, { signal: opts.signal }).then((r) => r.json()) as PackIndex;
  const stride = opts.stride ?? 1;
  const last = Math.max(...index.frames.map(([i]) => i));
  const wanted = index.frames.filter(([i]) => i % stride === 0 || i === last);
  for (let part = 0; part < index.parts.length; part++) {
    const queue = wanted.filter(([, p]) => p === part);
    if (queue.length) await withRetry(() => readPart(`${base}/${index.parts[part]}`, queue, onFrame, stride > 1, opts.signal), opts.signal);
  }
  return wanted.length;
}

async function readPart(url: string, queue: PackIndex['frames'], onFrame: (index: number, blob: Blob) => void, partial: boolean, outer?: AbortSignal): Promise<void> {
  const stop = new AbortController();
  outer?.addEventListener('abort', () => stop.abort(), { once: true });
  const res = await fetch(url, { signal: stop.signal });
  if (!res.ok || !res.body) throw new Error(`${res.status} ${url}`);
  const reader = res.body.getReader();
  let held = new Uint8Array(0), start = 0;
  while (queue.length) {
    const { done, value } = await reader.read();
    if (value) {
      const next = new Uint8Array(held.length + value.length);
      next.set(held); next.set(value, held.length); held = next;
    }
    let used = 0;
    for (let head = queue[0]; head && start + held.length >= head[2] + head[3]; head = queue[0]) {
      const from = head[2] - start;
      used = from + head[3];
      onFrame(head[0], new Blob([held.subarray(from, used)], { type: 'image/webp' }));
      queue.shift();
    }
    // the tail is copied once per network chunk, not once per frame
    if (used) { held = held.slice(used); start += used; }
    if (done && queue.length) throw new Error(`Truncated ${url}`);
  }
  if (partial) stop.abort(); // nothing else in this file is needed
  else while (!(await reader.read()).done); // let the request finish, so the browser can cache it
}

async function withRetry(job: () => Promise<void>, signal?: AbortSignal, attempts = 3): Promise<void> {
  for (let n = 1; ; n++) {
    try { await job(); return; } catch (error) {
      if (signal?.aborted || n === attempts) throw error;
      await new Promise((r) => setTimeout(r, 500 * n));
    }
  }
}
