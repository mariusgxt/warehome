import { el } from '../dom.js';
import { ModelViewer } from './model_viewer.js';

/** Renders items as cards with quick +/- buttons, shared by compartment panel, parts and tools pages. */
export class ItemList {
  constructor(app_context, list_options = {}) {
    this.app_context = app_context;
    this.list_show_location = list_options.show_location ?? true;
    this.on_changed = list_options.on_changed || (() => {});
  }

  t(text_key, text_params) { return this.app_context.i18n.t(text_key, text_params); }

  _dimensions(item) {
    const dimension_parts = [item.item_length_mm, item.item_width_mm, item.item_height_mm].filter((dimension_value) => dimension_value !== null);
    return dimension_parts.length ? `${dimension_parts.join(' × ')} mm` : null;
  }

  _quantity_controls(item) {
    if (item.item_quantity === null) return null;
    const adjust = async (adjust_delta) => {
      try {
        await this.app_context.api.adjust_item(item.item_id, adjust_delta);
        this.on_changed();
      } catch (adjust_error) {
        this.app_context.toast.error(adjust_error);
      }
    };
    return el('div', { class: 'qty' },
      el('button', { type: 'button', class: 'btn btn--small', 'aria-label': '-1', onclick: () => adjust(-1) }, '−'),
      el('span', { class: `qty__value${item.item_low_stock ? ' is-low' : ''}` },
        `${item.item_quantity}${item.item_unit ? ' ' + item.item_unit : ''}`,
        item.item_min_quantity !== null ? el('small', {}, ` / min ${item.item_min_quantity}`) : null),
      el('button', { type: 'button', class: 'btn btn--small', 'aria-label': '+1', onclick: () => adjust(1) }, '+'));
  }

  render_card(item) {
    const location_text = item.item_location_path.length ? item.item_location_path.join(' › ') : item.item_location_note;
    const location_href = item.unit_id ? `#/unit/${item.unit_id}?c=${item.compartment_id}` : null;
    return el('article', { class: `card item${item.item_low_stock ? ' item--low' : ''}` },
      el('div', { class: 'item__main' },
        el('button', {
          type: 'button', class: 'item__name link',
          onclick: async () => { if (await this.app_context.editors.edit_item(item)) this.on_changed(); },
        }, item.item_name),
        el('div', { class: 'item__meta' },
          this.list_show_location && location_text
            ? (location_href ? el('a', { href: location_href }, location_text) : el('span', {}, location_text))
            : null,
          this._dimensions(item) ? el('span', {}, this._dimensions(item)) : null,
          item.item_attachments.length ? el('span', {}, `📎 ${item.item_attachments.length}`) : null,
          item.item_low_stock ? el('span', { class: 'badge badge--warn' }, this.t('item.low')) : null),
        item.item_keywords.length ? el('div', { class: 'tags' }, item.item_keywords.map((keyword_text) => el('span', { class: 'tag' }, keyword_text))) : null),
      el('div', { class: 'item__actions' },
        this._model_button(item),
        this._quantity_controls(item)));
  }

  _model_button(item) {
    const model_attachment = item.item_attachments.find((attachment) => ModelViewer.is_model(attachment));
    if (!model_attachment) return null;
    return el('button', {
      type: 'button', class: 'btn btn--small', title: this.t('model.show'),
      onclick: () => new ModelViewer(this.app_context).open(this.app_context.api.attachment_url(model_attachment.attachment_id), item.item_name),
    }, '3D');
  }

  render(items, empty_text) {
    if (!items.length) return el('p', { class: 'muted' }, empty_text);
    return el('div', { class: 'item-list' }, items.map((item) => this.render_card(item)));
  }
}
