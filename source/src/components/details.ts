import { $$, media } from '../lib/dom';
import { gsap } from '../lib/scroll';

/** Two scroll-linked touches outside the stage: the macro settles, the primes are struck. */
export function initDetails(): void {
  if (media.reduce.matches) return;
  gsap.fromTo('.mat__dial img', { scale: 1.16, transformOrigin: '30% 60%' }, { scale: 1.07, ease: 'none', scrollTrigger: { trigger: '.mat__dial', start: 'top bottom', end: 'bottom 60%', scrub: 0.4 } });
  $$('.sign__math p').forEach((row) => {
    gsap.from(row.querySelectorAll('.prime'), { clipPath: 'inset(0 0 100% 0)', duration: 0.7, ease: 'expo.out', scrollTrigger: { trigger: row, start: 'top 72%', once: true } });
  });
}
