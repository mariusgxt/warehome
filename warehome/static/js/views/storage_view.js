import { el } from '../dom.js';
import { ShelfSketch } from '../components/shelf_sketch.js';
import { View } from './view.js';

export class StorageView extends View {
  async render() {
    const storage_units = await this.api.list_units();
    const add_button = el('button', {
      type: 'button', class: 'btn btn--primary',
      onclick: async () => {
        const new_unit = await this.editors.edit_unit();
        if (new_unit?.unit_id) this.app_context.router.go(`/unit/${new_unit.unit_id}`);
      },
    }, this.t('unit.new'));

    if (!storage_units.length) {
      const example_list = await this.api.list_examples();
      this.mount([
        this.page_header(this.t('nav.storage'), add_button),
        el('div', { class: 'card empty' },
          el('p', {}, this.t('storage.empty')),
          example_list.map((example_entry) => el('button', {
            type: 'button', class: 'btn',
            onclick: async () => {
              try {
                await this.api.load_example(example_entry.example_key);
                this.refresh();
              } catch (load_error) { this.app_context.toast.error(load_error); }
            },
          }, this.t('storage.load_example', { title: example_entry.example_title })))),
      ]);
      return;
    }

    const unit_cards = storage_units.map((storage_unit) => el('a', { class: 'card unit-card', href: `#/unit/${storage_unit.unit_id}` },
      el('h2', {}, storage_unit.unit_name),
      el('p', { class: 'muted' },
        `${this.t(`unit_kind.${storage_unit.unit_kind}`)} · ${this.t('storage.compartment_count', { count: storage_unit.compartments.length })}`),
      new ShelfSketch({ compact: true }).render(storage_unit)));

    this.mount([this.page_header(this.t('nav.storage'), add_button), el('div', { class: 'unit-grid' }, unit_cards)]);
  }
}
