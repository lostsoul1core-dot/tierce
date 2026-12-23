export type VariantId = 'steel' | 'graphite' | 'bordeaux';

export interface Variant {
  id: VariantId;
  name: string;
  word: string;
  ref: string;
  case: string;
  dial: string;
  strap: string;
  weight: string;
  edition: number;
  price: number;
}

/** 108 + 60 + 48 = 216 pieces: the edition mirrors the 216 000 tierces in an hour. */
export const VARIANTS: Record<VariantId, Variant> = {
  steel: {
    id: 'steel', name: 'Сталь', word: 'сталь', ref: 'F40.1',
    case: 'Сталь 904L', dial: 'Серебрёный, 60 складок', strap: 'Чёрная телячья кожа',
    weight: '86 г', edition: 108, price: 1_290_000,
  },
  graphite: {
    id: 'graphite', name: 'Графит', word: 'графит', ref: 'F40.2',
    case: 'Титан Grade 5, DLC', dial: 'Рутениевый, 60 складок', strap: 'Серая телячья кожа',
    weight: '61 г', edition: 60, price: 1_480_000,
  },
  bordeaux: {
    id: 'bordeaux', name: 'Бордо', word: 'бордо', ref: 'F40.3',
    case: 'Сталь 904L', dial: 'Бордовый лак, 60 складок', strap: 'Бордовая телячья кожа',
    weight: '86 г', edition: 48, price: 1_360_000,
  },
};

export const formatPrice = (value: number): string =>
  `${value.toLocaleString('ru-RU').replace(/\s/g, '\u202f')}\u00a0₽`;
