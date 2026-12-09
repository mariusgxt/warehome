import { el } from '../dom.js';

/** Non-blocking status messages; native alert() would freeze the page on mobile browsers. */
export class Toast {
  constructor() {
    this.toast_root = el('div', { class: 'toasts', 'aria-live': 'polite' });
    document.body.append(this.toast_root);
  }

  show(toast_text, toast_kind = 'info', toast_ms = 3500) {
    const toast_node = el('div', { class: `toast toast--${toast_kind}` }, toast_text);
    this.toast_root.append(toast_node);
    setTimeout(() => toast_node.remove(), toast_ms);
  }

  error(toast_error) {
    this.show(toast_error?.message || String(toast_error), 'error', 6000);
  }
}
