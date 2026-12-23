import { $, $$ } from '../lib/dom';
import { lockScroll, ScrollTrigger, scrollToTarget } from '../lib/scroll';

/** Header tone, mobile menu and in-page links. */
export function initNav(): void {
  const bar = $('#bar'), menu = $('#menu'), button = $<HTMLButtonElement>('.bar__menu'), label = $('span', button);

  $$('[data-tone=dark]').forEach((section) => {
    ScrollTrigger.create({
      trigger: section,
      start: () => `top ${bar.offsetHeight / 2}px`,
      end: () => `bottom ${bar.offsetHeight / 2}px`,
      onToggle: ({ isActive }) => bar.classList.toggle('is-dark', isActive || !menu.hidden),
    });
  });
  const stage = $('#stage');
  ScrollTrigger.create({
    start: 0, end: 'max',
    onUpdate: (self) => {
      const past = scrollY > stage.offsetTop + stage.offsetHeight - innerHeight;
      if (menu.hidden) bar.classList.toggle('is-away', past && self.direction === 1);
      bar.classList.toggle('is-solid', past);
    },
  });

  const main = [$('main'), $('.foot')];
  const toggle = (open: boolean): void => {
    menu.hidden = !open;
    button.setAttribute('aria-expanded', String(open));
    label.textContent = open ? 'Закрыть' : 'Меню';
    bar.classList.toggle('is-dark', open);
    bar.classList.remove('is-away');
    main.forEach((el) => { el.inert = open; });
    lockScroll(open);
    if (!open) ScrollTrigger.getAll().forEach((t) => { if (t.isActive && t.trigger?.matches('[data-tone=dark]')) bar.classList.add('is-dark'); });
  };
  button.addEventListener('click', () => toggle(Boolean(menu.hidden)));
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && !menu.hidden) { toggle(false); button.focus(); } });
  matchMedia('(min-width: 861px)').addEventListener('change', (e) => { if (e.matches && !menu.hidden) toggle(false); });

  document.addEventListener('click', (e) => {
    const link = (e.target as Element).closest<HTMLAnchorElement>('a[href^="#"]');
    if (!link) return;
    const target = document.getElementById(link.hash.slice(1));
    if (!target) return;
    e.preventDefault();
    if (!menu.hidden) toggle(false);
    scrollToTarget(target);
    history.replaceState(null, '', link.hash === '#top' ? location.pathname : link.hash);
    if (link.classList.contains('skip')) { target.tabIndex = -1; target.focus({ preventScroll: true }); }
  });
}
