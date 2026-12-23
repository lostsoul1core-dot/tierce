import svg from '../data/drawing.svg?raw';
import { $, media } from '../lib/dom';
import { gsap } from '../lib/scroll';

/** Orthographic drawing exported from the same 3D model; the lines are drawn once on entry. */
export function initDrawing(): void {
  const root = $('#drawing');
  root.innerHTML = svg;
  if (media.reduce.matches) return;
  gsap.fromTo(root.querySelectorAll('[pathLength]'), { strokeDashoffset: 1, strokeDasharray: 1 }, {
    strokeDashoffset: 0, duration: 1.4, ease: 'power2.inOut', stagger: { amount: 0.8 }, clearProps: 'strokeDasharray,strokeDashoffset',
    scrollTrigger: { trigger: root, start: 'top 78%', once: true },
  });
}
