import { $, asset } from '../lib/dom';
import { variant } from '../lib/store';
import type { Viewer } from '../viewer/viewer';

/** The photograph turns into a live model on request; three.js is not loaded before that. */
export function initSpin(): void {
  const root = $('#viewer'), button = $<HTMLButtonElement>('#spin'), label = $('span', button), canvas = $<HTMLCanvasElement>('canvas', root), hint = $('#spinHint');
  let viewer: Viewer | null = null, live = false;

  const set = (on: boolean): void => {
    live = on;
    root.classList.toggle('is-live', on);
    hint.classList.toggle('is-shown', on);
    canvas.tabIndex = on ? 0 : -1;
    label.textContent = on ? 'Вернуть снимок' : 'Повернуть часы';
    if (on) viewer?.start(); else viewer?.stop();
  };

  for (const type of ['pointerdown', 'keydown']) canvas.addEventListener(type, () => hint.classList.remove('is-shown'));

  button.addEventListener('click', async () => {
    if (live) { set(false); return; }
    if (!viewer) {
      button.setAttribute('aria-busy', 'true');
      label.textContent = 'Загружаем модель';
      try {
        const { Viewer: Ctor } = await import('../viewer/viewer');
        viewer = await Ctor.create(canvas, { model: asset('3d/watch.glb'), light: asset('3d/studio.hdr') }, variant.value);
        variant.subscribe((id) => viewer?.setVariant(id));
      } catch {
        label.textContent = 'Браузер не смог показать 3D';
        button.disabled = true;
        button.removeAttribute('aria-busy');
        return;
      }
      button.removeAttribute('aria-busy');
    }
    set(true);
    canvas.focus({ preventScroll: true });
  });
}
