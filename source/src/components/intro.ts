import { $ } from '../lib/dom';

/** The mark shows only while the first frame is on its way; a warm cache skips it. */
export function endIntro(): void {
  const intro = $('#intro');
  const now = performance.now(), cached = now < 450;
  if (cached) intro.style.transition = 'none';
  // once the strokes have started, let the third one land
  setTimeout(() => intro.classList.add('is-done'), cached ? 0 : Math.max(0, 1050 - now));
}
