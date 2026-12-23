import { VARIANTS } from '../data/watch';
import { $, $$ } from '../lib/dom';
import { lockScroll } from '../lib/scroll';
import { variant } from '../lib/store';

type Rule = (input: HTMLInputElement) => string;
const RULES: Record<string, Rule> = {
  name: ({ value }) => (value.trim().length < 2 ? 'Напишите имя, хотя бы две буквы' : ''),
  email: ({ value }) => {
    if (!value.trim()) return 'Укажите почту';
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim()) ? '' : 'Похоже на опечатку: нужен адрес вида name@site.com';
  },
  wrist: ({ value }) => {
    const n = Number(value.replace(',', '.'));
    if (!value.trim()) return 'Измерьте запястье и впишите обхват в миллиметрах';
    if (!Number.isFinite(n)) return 'Здесь нужно число, например 172';
    if (n < 140 || n > 220) return 'Делаем ремешки от 140 до 220 мм';
    return '';
  },
  ok: ({ checked }) => (checked ? '' : 'Отметьте, чтобы продолжить'),
};

/** Demo checkout: full validation and states, no network, no storage. */
export function initOrder(): void {
  const dialog = $<HTMLDialogElement>('#orderDialog'), form = $<HTMLFormElement>('#orderForm'), done = $('#orderDone');
  const submit = $<HTMLButtonElement>('[type=submit]', form), label = $('span', submit), idle = label.textContent;
  const inputs = Object.keys(RULES).map((n) => $<HTMLInputElement>(`[name=${n}]`, form));

  const check = (input: HTMLInputElement): boolean => {
    const message = (RULES[input.name] as Rule)(input);
    $(`#e-${input.id.slice(2)}`, form).textContent = message;
    input.setAttribute('aria-invalid', String(Boolean(message)));
    return !message;
  };
  inputs.forEach((input) => {
    input.addEventListener(input.type === 'checkbox' ? 'change' : 'blur', () => { if (input.type === 'checkbox' || input.value) check(input); });
    input.addEventListener('input', () => { if (input.getAttribute('aria-invalid') === 'true') check(input); });
  });

  const reset = (): void => {
    form.reset(); form.hidden = false; done.hidden = true;
    inputs.forEach((i) => { i.removeAttribute('aria-invalid'); $(`#e-${i.id.slice(2)}`, form).textContent = ''; });
  };
  $('#openOrder').addEventListener('click', () => { reset(); dialog.showModal(); lockScroll(true); });
  $$('[data-close]', dialog).forEach((b) => b.addEventListener('click', () => dialog.close()));
  dialog.addEventListener('click', (e) => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => { lockScroll(false); $('#openOrder').focus({ preventScroll: true }); });

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const bad = inputs.filter((i) => !check(i));
    if (bad.length) { bad[0]?.focus(); return; }
    submit.setAttribute('aria-busy', 'true');
    label.textContent = 'Собираем заявку';
    const v = VARIANTS[variant.value];
    const number = 1 + Math.floor(Math.random() * v.edition);
    setTimeout(() => {
      submit.removeAttribute('aria-busy');
      label.textContent = idle;
      $('#doneText').textContent = `${v.name}, референс ${v.ref}. Экземпляр ${number} из ${v.edition}, ремешок под запястье ${inputs[2]?.value.trim()} мм.`;
      form.hidden = true; done.hidden = false; done.focus();
    }, 900);
  });
}
