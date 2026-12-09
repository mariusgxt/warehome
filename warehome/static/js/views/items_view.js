import { el } from '../dom.js';
import { ItemList } from '../components/item_list.js';
import { View } from './view.js';

/** Flat list of parts or tools, with a local filter that does not hit the search endpoint. */
export class ItemsView extends View {
  constructor(app_context, item_kind) {
    super(app_context);
    this.item_kind = item_kind;
  }

  async render() {
    const all_items = await this.api.list_items({ item_kind: this.item_kind });
    const item_list = new ItemList(this.app_context, { on_changed: () => this.refresh() });
    const list_holder = el('div');
    const draw_list = (filter_text) => {
      const filter_lowered = filter_text.trim().toLowerCase();
      const visible_items = all_items.filter((item) => !filter_lowered
        || [item.item_name, ...item.item_keywords, ...item.item_location_path].join(' ').toLowerCase().includes(filter_lowered));
      list_holder.replaceChildren(item_list.render(visible_items, this.t(`${this.item_kind}s.empty`)));
    };
    draw_list('');

    this.mount([
      this.page_header(this.t(`nav.${this.item_kind}s`),
        el('button', {
          type: 'button', class: 'btn btn--primary',
          onclick: async () => { if (await this.editors.edit_item(null, { item_kind: this.item_kind })) this.refresh(); },
        }, this.t(this.item_kind === 'tool' ? 'tool.new' : 'item.new'))),
      el('input', { type: 'search', class: 'filter', placeholder: this.t('items.filter'), oninput: (input_event) => draw_list(input_event.target.value) }),
      list_holder,
    ]);
  }
}
