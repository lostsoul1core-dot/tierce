/** Choreography of the exploded view. All windows below are shares of the film, 0 = first frame, 1 = last. */
/** Scroll share -> film share: the first, almost still frames pass quickly, the finished drawing is held at the end. */
const LEAD = { scroll: 0.04, film: 1 / 12 }, HOLD = 0.9;
export const film = (scroll: number): number => {
  if (scroll < LEAD.scroll) return (scroll / LEAD.scroll) * LEAD.film;
  return Math.min(1, LEAD.film + ((scroll - LEAD.scroll) / (HOLD - LEAD.scroll)) * (1 - LEAD.film));
};

export interface Phase { id: string; from: number; to: number }
export const PHASES: Phase[] = [
  { id: 'glass', from: 0.1, to: 0.27 },
  { id: 'dial', from: 0.29, to: 0.47 },
  { id: 'bridges', from: 0.49, to: 0.67 },
  { id: 'train', from: 0.69, to: 0.86 },
  { id: 'whole', from: 0.88, to: 1.01 },
];

/** `anchor` is a key of the per-frame projection exported from Blender (see data/anchors). */
export interface Callout {
  anchor: string;
  text: string;
  from: number;
  to: number;
  /** desktop: label row as a share of viewport height, above or below the part */
  y: number;
  /** desktop: put the text to the left of the leader so it never lands on the strap */
  flip?: boolean;
  /** portrait shows one callout per phase, lifted into the empty field above the watch: side of the text */
  portrait?: 'l' | 'r';
  /** shorter wording for portrait */
  short?: string;
}
export const CALLOUTS: Callout[] = [
  { anchor: 'crystal', text: 'Сапфир, двойной изгиб', from: 0.13, to: 0.27, y: 0.88, flip: true, portrait: 'r' },
  { anchor: 'bezel', text: 'Безель, двенадцать граней', from: 0.17, to: 0.27, y: 0.88 },
  { anchor: 'dial', text: 'Шестьдесят складок', from: 0.31, to: 0.47, y: 0.15, flip: true, portrait: 'l' },
  { anchor: 'aperture', text: 'Окно баланса', from: 0.35, to: 0.47, y: 0.88 },
  { anchor: 'bridge', text: 'Мосты, женевские волны', from: 0.5, to: 0.67, y: 0.15, flip: true, portrait: 'l' },
  { anchor: 'holder', text: 'Держатель калибра', from: 0.54, to: 0.67, y: 0.88, flip: true },
  { anchor: 'train', text: 'Колёсная передача', from: 0.71, to: 0.86, y: 0.88, portrait: 'r', short: 'Колёса' },
  { anchor: 'plate', text: 'Платина, рубины', from: 0.74, to: 0.86, y: 0.15, flip: true },
];

/** Final frame: every group gets a name, like on a service drawing. `edge` is the portrait side, `roomy` labels need a wide screen. */
export interface IndexItem { anchor: string; text: string; y: number; edge?: 'l' | 'r'; roomy?: boolean }
export const INDEX: IndexItem[] = [
  { anchor: 'crystal', text: 'Сапфир', y: 0.84, edge: 'r' },
  { anchor: 'bezel', text: 'Безель', y: 0.89, edge: 'r' },
  { anchor: 'flange', text: 'Фланец', y: 0.84 },
  { anchor: 'hands', text: 'Стрелки', y: 0.89, edge: 'r' },
  { anchor: 'aperture', text: 'Циферблат', y: 0.84, edge: 'l' },
  { anchor: 'holder', text: 'Держатель', y: 0.89, roomy: true },
  { anchor: 'balance', text: 'Баланс', y: 0.84 },
  { anchor: 'barrel', text: 'Барабан', y: 0.15 },
  { anchor: 'bridge', text: 'Мосты', y: 0.2, edge: 'r' },
  { anchor: 'train', text: 'Колёса', y: 0.89 },
  { anchor: 'plate', text: 'Платина', y: 0.15, edge: 'l' },
  { anchor: 'rotor', text: 'Ротор', y: 0.84, edge: 'r' },
  { anchor: 'case', text: 'Корпус', y: 0.2 },
  { anchor: 'strap', text: 'Ремешок', y: 0.84 },
];
