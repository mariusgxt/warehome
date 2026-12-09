import { el } from '../dom.js';
import { View } from './view.js';
import { FIXTURE_KINDS } from '../editors.js';

function is_placed_in(storage_unit, room_id) {
  const unit_placement = storage_unit.unit_placement;
  return Boolean(unit_placement && unit_placement.placement_room_id === room_id
    && unit_placement.placement_width_cm && unit_placement.placement_depth_cm && unit_placement.placement_height_cm);
}

/** Wireframe 3D view of one room. three.js is loaded only here, so the rest of the app stays light on phones. */
export class RoomView extends View {
  async render(route_params, route_query) {
    const [all_rooms, all_units] = await Promise.all([this.api.list_rooms(), this.api.list_units()]);
    const new_room_button = el('button', {
      type: 'button', class: 'btn',
      onclick: async () => {
        const new_room = await this.editors.edit_room();
        if (new_room?.room_id) this.app_context.router.go(`/room/${new_room.room_id}`);
      },
    }, this.t('room.new'));

    if (!all_rooms.length) {
      this.mount([this.page_header(this.t('nav.room'), new_room_button), el('div', { class: 'card empty' }, el('p', {}, this.t('room.empty')))]);
      return;
    }

    const room = all_rooms.find((candidate_room) => candidate_room.room_id === Number(route_params.room_id)) || all_rooms[0];
    const highlight_ids = (route_query.get('hl') || '').split(',').filter(Boolean).map(Number);
    const focus_unit_id = route_query.get('u') ? Number(route_query.get('u')) : null;
    const placed_units = all_units.filter((storage_unit) => is_placed_in(storage_unit, room.room_id));
    const unplaced_units = all_units.filter((storage_unit) => !placed_units.includes(storage_unit)
      && !all_rooms.some((other_room) => is_placed_in(storage_unit, other_room.room_id)));

    const room_select = el('select', {
      class: 'room-select',
      onchange: (change_event) => this.app_context.router.go(`/room/${change_event.target.value}`),
    }, all_rooms.map((candidate_room) => el('option', { value: candidate_room.room_id }, candidate_room.room_name)));
    room_select.value = String(room.room_id);

    const hover_node = el('div', { class: 'room3d__hover', hidden: true });
    const scene_host = el('div', { class: 'room3d' }, hover_node);

    const placement_row = (storage_unit, placement_defaults) => el('li', { class: 'row' },
      el('a', { class: 'row__main', href: `#/unit/${storage_unit.unit_id}` }, storage_unit.unit_name),
      el('button', {
        type: 'button', class: 'btn btn--small',
        onclick: async () => { if (await this.editors.edit_placement(storage_unit, placement_defaults)) this.refresh(); },
      }, this.t(placement_defaults ? 'room.place_here' : 'room.move')));

    this.mount([
      this.page_header(this.t('nav.room'),
        room_select,
        el('button', {
          type: 'button', class: 'btn',
          onclick: async () => {
            const room_result = await this.editors.edit_room(room);
            if (room_result?.room_deleted) this.app_context.router.go('/room');
            else if (room_result) this.refresh();
          },
        }, this.t('room.edit')),
        new_room_button),
      scene_host,
      el('p', { class: 'hint' }, this.t('room.controls_hint')),
      el('div', { class: 'room-lists' },
        el('section', { class: 'card' },
          el('h2', {}, this.t('room.placed')),
          placed_units.length ? el('ul', { class: 'rows' }, placed_units.map((storage_unit) => placement_row(storage_unit, null))) : el('p', { class: 'muted' }, this.t('room.nothing_placed'))),
        el('section', { class: 'card' },
          el('h2', {}, this.t('fixture.title')),
          room.room_fixtures.length
            ? el('ul', { class: 'rows' }, room.room_fixtures.map((room_fixture, fixture_index) => el('li', { class: 'row' },
              el('span', { class: 'row__main' }, room_fixture.fixture_label || this.t(`fixture_kind.${room_fixture.fixture_kind}`),
                ' ', el('small', { class: 'muted' }, this.t(`fixture_kind.${room_fixture.fixture_kind}`))),
              el('button', {
                type: 'button', class: 'btn btn--small',
                onclick: async () => { if (await this.editors.edit_fixture(room, fixture_index)) this.refresh(); },
              }, this.t('action.edit')))))
            : el('p', { class: 'muted' }, this.t('fixture.empty')),
          el('button', {
            type: 'button', class: 'btn',
            onclick: async () => { if (await this.editors.edit_fixture(room)) this.refresh(); },
          }, this.t('fixture.new'))),
        unplaced_units.length ? el('section', { class: 'card' },
          el('h2', {}, this.t('room.unplaced')),
          el('ul', { class: 'rows' }, unplaced_units.map((storage_unit) => placement_row(storage_unit, { placement_room_id: room.room_id })))) : null),
    ]);

    let room_scene;
    try {
      const { RoomScene } = await import('../components/room_scene.js');
      room_scene = new RoomScene(scene_host, {
        on_pick: (picked_data) => {
          const pick_query = picked_data.pick_compartment_id ? `?c=${picked_data.pick_compartment_id}` : '';
          this.app_context.router.go(`/unit/${picked_data.pick_unit_id}${pick_query}`);
        },
        fixture_kind_label: (fixture_kind) => (FIXTURE_KINDS.includes(fixture_kind) ? this.t(`fixture_kind.${fixture_kind}`) : fixture_kind),
        on_hover: (hovered_data) => {
          hover_node.hidden = !hovered_data;
          if (hovered_data) hover_node.textContent = hovered_data.pick_label;
        },
      });
    } catch (scene_error) {
      // Old browsers or disabled WebGL: keep the lists usable instead of failing the page.
      scene_host.replaceChildren(el('p', { class: 'muted' }, this.t('room.no_webgl')));
      console.error(scene_error);
      return;
    }
    room_scene.render(room, placed_units, { highlight_ids, focus_unit_id });
    this.app_context.view_cleanup = () => room_scene.dispose();
  }
}
