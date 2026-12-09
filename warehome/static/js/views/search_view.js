import { el } from '../dom.js';
import { ShelfSketch } from '../components/shelf_sketch.js';
import { View } from './view.js';

/** Shows hits as a list plus a sketch of every unit involved, with the hit compartments lit up. */
export class SearchView extends View {
  async render(route_params, route_query) {
    const query_text = route_query.get('q') || '';
    if (this.app_context.search_input.value !== query_text) this.app_context.search_input.value = query_text;
    if (!query_text.trim()) {
      this.mount([this.page_header(this.t('search.title')), el('p', { class: 'muted' }, this.t('search.hint'))]);
      return;
    }
    const [search_result, storage_units] = await Promise.all([this.api.search(query_text), this.api.list_units()]);
    const search_hits = search_result.search_hits;
    if (!search_hits.length) {
      this.mount([this.page_header(this.t('search.title')), el('p', { class: 'muted' }, this.t('search.none', { query: query_text }))]);
      return;
    }

    const primary_compartment_id = search_hits.find((search_hit) => search_hit.compartment_id)?.compartment_id ?? null;
    const unit_order = [...new Set(search_hits.map((search_hit) => search_hit.unit_id).filter(Boolean))];
    const sketch_nodes = unit_order.map((unit_id) => {
      const storage_unit = storage_units.find((candidate_unit) => candidate_unit.unit_id === unit_id);
      if (!storage_unit) return null;
      const unit_highlight_ids = search_hits.filter((search_hit) => search_hit.unit_id === unit_id).map((search_hit) => search_hit.compartment_id);
      return el('section', { class: 'card' },
        el('h2', {}, el('a', { href: `#/unit/${unit_id}` }, storage_unit.unit_name)),
        new ShelfSketch({
          highlight_ids: unit_highlight_ids,
          primary_id: primary_compartment_id,
          on_select: (compartment) => this.app_context.router.go(`/unit/${unit_id}?c=${compartment.compartment_id}`),
        }).render(storage_unit));
    });

    const hit_nodes = search_hits.map((search_hit, hit_index) => {
      const hit_href = search_hit.unit_id
        ? `#/unit/${search_hit.unit_id}?c=${search_hit.compartment_id}`
        : null;
      return el('li', { class: `hit${hit_index === 0 ? ' hit--top' : ''}` },
        el('span', { class: `badge badge--${search_hit.hit_type}` }, this.t(`hit_type.${search_hit.hit_type}`)),
        ' ',
        hit_href ? el('a', { href: hit_href }, search_hit.hit_title) : el('strong', {}, search_hit.hit_title),
        search_hit.hit_location_path.length ? el('div', { class: 'muted' }, search_hit.hit_location_path.join(' › ')) : null,
        el('small', { class: 'muted' }, this.t('search.matched', { terms: search_hit.hit_matched_terms.join(', ') })));
    });

    const top_hit = search_hits[0];
    const top_unit = storage_units.find((candidate_unit) => candidate_unit.unit_id === top_hit.unit_id);
    const top_room_id = top_unit?.unit_placement?.placement_room_id;
    const room_link = top_room_id
      ? el('a', {
        class: 'btn btn--small',
        href: `#/room/${top_room_id}?u=${top_unit.unit_id}&hl=${[...new Set(search_hits.map((search_hit) => search_hit.compartment_id).filter(Boolean))].join(',')}`,
      }, this.t('search.show_in_room'))
      : null;
    this.mount([
      this.page_header(this.t('search.title')),
      el('div', { class: 'answer card' },
        el('p', {}, this.t('search.answer', { title: top_hit.hit_title, path: top_hit.hit_location_path.join(' › ') || '-' })),
        room_link),
      el('div', { class: 'search-layout' },
        el('ol', { class: 'hits card' }, hit_nodes),
        el('div', { class: 'search-layout__sketches' }, sketch_nodes)),
    ]);
    ShelfSketch.focus_primary(this.app_context.outlet);
  }
}
