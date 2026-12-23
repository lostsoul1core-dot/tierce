import type { VariantId } from '../data/watch';

type Listener = (id: VariantId, previous: VariantId) => void;

/** The chosen variant is shared by the collection, the spec sheet and the order panel. */
class VariantStore {
  private current: VariantId = 'steel';
  private listeners = new Set<Listener>();

  get value(): VariantId { return this.current; }

  set(id: VariantId): void {
    if (id === this.current) return;
    const previous = this.current;
    this.current = id;
    this.listeners.forEach((fn) => fn(id, previous));
  }

  subscribe(fn: Listener): void { this.listeners.add(fn); }
}
export const variant = new VariantStore();
