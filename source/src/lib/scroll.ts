import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { media } from './dom';

gsap.registerPlugin(ScrollTrigger);
ScrollTrigger.config({ ignoreMobileResize: true });

let lenis: Lenis | null = null;

/** Wheel input gets a light inertia; touch devices keep their native scrolling. */
export function initScroll(): void {
  if (media.reduce.matches || !media.fine.matches) return;
  lenis = new Lenis({ lerp: 0.13, wheelMultiplier: 1, anchors: false });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.add((time) => lenis?.raf(time * 1000));
  gsap.ticker.lagSmoothing(0);
}

export function scrollToTarget(target: HTMLElement): void {
  if (lenis) lenis.scrollTo(target, { duration: 1.5 });
  else target.scrollIntoView({ behavior: media.reduce.matches ? 'auto' : 'smooth' });
}
export const lockScroll = (locked: boolean): void => {
  if (locked) lenis?.stop(); else lenis?.start();
  document.documentElement.style.overflow = locked ? 'clip' : '';
};
export { gsap, ScrollTrigger };
