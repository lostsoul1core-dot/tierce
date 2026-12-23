import { formatPrice, VARIANTS, type VariantId } from '../data/watch';
import { $, $$, media } from '../lib/dom';
import { gsap } from '../lib/scroll';
import { variant } from '../lib/store';

const field = (id: VariantId, key: string): string => {
  const v = VARIANTS[id];
  if (key === 'price') return formatPrice(v.price);
  if (key === 'edition') return `${v.edition} из 216`;
  return String(v[key as keyof typeof v] ?? '');
};

/** Every radio group, picture and data field on the page follows one store. */
export function initVariants(): void {
  $$<HTMLInputElement>('input[type=radio][name^=variant]').forEach((input) => {
    input.addEventListener('change', () => variant.set(input.value as VariantId));
  });

  const word = $('[data-word]');
  variant.subscribe((id, previous) => {
    $$<HTMLInputElement>('input[type=radio][name^=variant]').forEach((i) => { i.checked = i.value === id; });
    $$('[data-variant]').forEach((el) => { el.dataset.variant = id; });
    $$('[data-field]').forEach((el) => { el.textContent = field(id, el.dataset.field as string); });

    $$<HTMLImageElement>(`[data-variant-img="${id}"]`).forEach((next) => {
      const old = $<HTMLImageElement>(`[data-variant-img="${previous}"]`, next.parentElement as HTMLElement);
      next.loading = 'eager';
      next.classList.add('is-out');
      next.hidden = false;
      void next.decode().catch(() => undefined).then(() => {
        if (variant.value !== id) { next.hidden = true; return; }
        next.classList.remove('is-out');
        old.classList.add('is-out');
        setTimeout(() => { if (variant.value !== previous) old.hidden = true; old.classList.remove('is-out'); }, 600);
      });
    });

    const swap = (): void => { word.textContent = VARIANTS[id].word; };
    if (media.reduce.matches) { swap(); return; }
    gsap.killTweensOf(word);
    gsap.timeline()
      .to(word, { yPercent: -104, duration: 0.42, ease: 'power3.in' })
      .add(swap)
      .fromTo(word, { yPercent: 104 }, { yPercent: 0, duration: 0.85, ease: 'expo.out' });
  });
}
