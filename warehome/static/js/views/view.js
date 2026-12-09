import { el, clear } from '../dom.js';

/** Base class for pages: gives each view the shared context and a consistent header. */
export class View {
  constructor(app_context) {
    this.app_context = app_context;
  }

  get api() { return this.app_context.api; }
  get editors() { return this.app_context.editors; }
  t(text_key, text_params) { return this.app_context.i18n.t(text_key, text_params); }

  page_header(header_title, ...header_actions) {
    return el('div', { class: 'page-header' }, el('h1', {}, header_title), el('div', { class: 'page-header__actions' }, header_actions));
  }

  mount(view_nodes) {
    // Views holding resources (WebGL contexts, animation loops) register a cleanup; run it before replacing the page.
    this.app_context.view_cleanup?.();
    this.app_context.view_cleanup = null;
    const outlet_node = clear(this.app_context.outlet);
    outlet_node.append(...[view_nodes].flat().filter(Boolean));
  }

  /** Re-runs the current route; views stay stateless and simply redraw from the API. */
  refresh() {
    this.app_context.router.resolve();
  }
}
