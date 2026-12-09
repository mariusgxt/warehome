import { el, append_children } from '../dom.js';
import { ShelfSketch } from '../components/shelf_sketch.js';
import { ItemList } from '../components/item_list.js';
import { View } from './view.js';

/** One storage unit: the sketch on the left, the selected compartment and its items on the right. */
export class UnitView extends View {
  async render(route_params, route_query) {
    const unit_id = Number(route_params.unit_id);
    const storage_unit = await this.api.get_unit(unit_id);
    const selected_id = route_query.get('c') ? Number(route_query.get('c')) : null;
    const edit_mode = route_query.get('edit') === '1';
    const selected_compartment = storage_unit.compartments.find((compartment) => compartment.compartment_id === selected_id) || null;

    const set_query = (query_changes) => {
      const next_query = new URLSearchParams(route_query);
      for (const [query_key, query_value] of Object.entries(query_changes)) {
        if (query_value === null) next_query.delete(query_key); else next_query.set(query_key, query_value);
      }
      this.app_context.router.go(`/unit/${unit_id}?${next_query}`, true);
    };

    const shelf_sketch = new ShelfSketch({
      selected_id,
      show_free_cells: edit_mode,
      highlight_ids: selected_id ? [selected_id] : [],
      primary_id: selected_id,
      on_select: async (compartment) => {
        if (edit_mode) {
          if (await this.editors.edit_compartment(storage_unit, compartment)) this.refresh();
        } else {
          set_query({ c: compartment.compartment_id });
        }
      },
      on_free_cell: async (cell_row, cell_column) => {
        const new_compartment = await this.editors.edit_compartment(storage_unit, null, { compartment_row: cell_row, compartment_column: cell_column });
        if (new_compartment) this.refresh();
      },
    });

    const unit_room_id = storage_unit.unit_placement?.placement_room_id;
    const header_actions = [
      el('button', {
        type: 'button', class: 'btn',
        onclick: async () => {
          if (unit_room_id) {
            this.app_context.router.go(`/room/${unit_room_id}?u=${unit_id}${selected_id ? `&hl=${selected_id}` : ''}`);
          } else if (await this.editors.edit_placement(storage_unit)) {
            this.refresh();
          }
        },
      }, this.t(unit_room_id ? 'unit.show_in_room' : 'unit.place_in_room')),
      el('button', { type: 'button', class: `btn${edit_mode ? ' btn--primary' : ''}`, onclick: () => set_query({ edit: edit_mode ? null : '1' }) },
        this.t(edit_mode ? 'unit.edit_done' : 'unit.edit_layout')),
      el('button', {
        type: 'button', class: 'btn',
        onclick: async () => {
          const unit_result = await this.editors.edit_unit(storage_unit);
          if (unit_result?.unit_deleted) this.app_context.router.go('/');
          else if (unit_result) this.refresh();
        },
      }, this.t('unit.settings')),
    ];

    const sketch_node = el('section', { class: 'unit-layout__sketch' },
      edit_mode ? el('p', { class: 'hint' }, this.t('unit.edit_hint')) : null,
      shelf_sketch.render(storage_unit),
      edit_mode ? el('button', {
        type: 'button', class: 'btn btn--small',
        onclick: async () => { await this.api.fill_unit(unit_id); this.refresh(); },
      }, this.t('unit.fill_free')) : null);

    const panel_node = el('section', { class: 'unit-layout__panel' });
    if (selected_compartment) {
      const compartment_items = await this.api.list_items({ compartment_id: selected_compartment.compartment_id });
      const item_list = new ItemList(this.app_context, { show_location: false, on_changed: () => this.refresh() });
      append_children(panel_node, [
        el('div', { class: 'panel-header' },
          el('h2', {}, selected_compartment.compartment_label),
          el('button', {
            type: 'button', class: 'btn btn--small',
            onclick: async () => { if (await this.editors.edit_compartment(storage_unit, selected_compartment)) this.refresh(); },
          }, this.t('compartment.edit'))),
        selected_compartment.compartment_keywords.length
          ? el('div', { class: 'tags' }, selected_compartment.compartment_keywords.map((keyword_text) => el('span', { class: 'tag' }, keyword_text)))
          : null,
        selected_compartment.compartment_notes ? el('p', { class: 'muted' }, selected_compartment.compartment_notes) : null,
        item_list.render(compartment_items, this.t('compartment.empty')),
        el('button', {
          type: 'button', class: 'btn btn--primary',
          onclick: async () => {
            if (await this.editors.edit_item(null, { compartment_id: selected_compartment.compartment_id })) this.refresh();
          },
        }, this.t('item.new'))]);
    } else {
      panel_node.append(el('p', { class: 'muted' }, this.t('unit.pick_compartment')));
    }

    this.mount([
      this.page_header(storage_unit.unit_name, header_actions),
      storage_unit.unit_description ? el('p', { class: 'muted' }, storage_unit.unit_description) : null,
      el('div', { class: 'unit-layout' }, sketch_node, panel_node),
    ]);
    if (selected_id) ShelfSketch.focus_primary(sketch_node);
  }
}
