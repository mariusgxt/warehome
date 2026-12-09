import { el, clear } from './dom.js';
import { FormDialog } from './components/form_dialog.js';

const UNIT_KINDS = ['shelf', 'cabinet', 'drawer_unit', 'box', 'other'];

/**
 * All create/edit flows in one place. Views only call e.g. edit_item(item)
 * and re-render when the returned promise says something changed.
 */
export class Editors {
  constructor(app_context) {
    this.app_context = app_context;
  }

  get api() { return this.app_context.api; }
  t(text_key, text_params) { return this.app_context.i18n.t(text_key, text_params); }

  _dialog_texts() {
    return { save: this.t('action.save'), cancel: this.t('action.cancel'), delete: this.t('action.delete') };
  }

  _confirm_delete(entity_name) {
    return window.confirm(this.t('confirm.delete', { name: entity_name }));
  }

  async _run(action_fn) {
    try {
      return await action_fn();
    } catch (action_error) {
      this.app_context.toast.error(action_error);
      return null;
    }
  }

  // ---- storage units -------------------------------------------------------

  async edit_unit(storage_unit = null) {
    const unit_presets = storage_unit ? [] : await this.api.list_presets();
    const all_units = await this.api.list_units();
    const unit_fields = [
      { field_name: 'unit_name', field_label: this.t('unit.name'), field_required: true },
      !storage_unit && {
        field_name: 'unit_preset', field_label: this.t('unit.preset'), field_type: 'select',
        field_options: [{ option_value: '', option_label: this.t('unit.preset_none') },
          ...unit_presets.map((unit_preset) => ({ option_value: unit_preset.preset_key, option_label: unit_preset.preset_name }))],
      },
      {
        field_name: 'unit_kind', field_label: this.t('unit.kind'), field_type: 'select',
        field_options: UNIT_KINDS.map((unit_kind) => ({ option_value: unit_kind, option_label: this.t(`unit_kind.${unit_kind}`) })),
      },
      { field_name: 'unit_columns', field_label: this.t('unit.columns'), field_type: 'number', field_step: 1, field_min: 1, field_required: true, field_group: 'grid' },
      { field_name: 'unit_rows', field_label: this.t('unit.rows'), field_type: 'number', field_step: 1, field_min: 1, field_required: true, field_group: 'grid' },
      !storage_unit && { field_name: 'unit_fill_compartments', field_label: this.t('unit.fill'), field_type: 'checkbox' },
      {
        field_name: 'parent_compartment_id', field_label: this.t('unit.parent'), field_type: 'select', field_numeric: true,
        field_hint: this.t('unit.parent_hint'),
        field_options: [{ option_value: '', option_label: '-' }, ...this._compartment_options(all_units.filter((other_unit) => other_unit.unit_id !== storage_unit?.unit_id))],
      },
      { field_name: 'unit_description', field_label: this.t('unit.description'), field_type: 'textarea' },
    ].filter(Boolean);

    const unit_initial = storage_unit || { unit_kind: 'shelf', unit_columns: 4, unit_rows: 4, unit_fill_compartments: true };
    const dialog_result = await new FormDialog(this.t(storage_unit ? 'unit.edit' : 'unit.new'), unit_fields, this._dialog_texts())
      .open(unit_initial, {
        allow_delete: Boolean(storage_unit),
        on_change: (form_node, changed_name) => {
          if (changed_name !== 'unit_preset') return;
          const chosen_preset = unit_presets.find((unit_preset) => unit_preset.preset_key === form_node.elements.unit_preset.value);
          if (!chosen_preset) return;
          form_node.elements.unit_kind.value = chosen_preset.unit_kind;
          form_node.elements.unit_columns.value = chosen_preset.unit_columns;
          form_node.elements.unit_rows.value = chosen_preset.unit_rows;
          if (!form_node.elements.unit_name.value) form_node.elements.unit_name.value = chosen_preset.preset_name;
        },
      });
    if (!dialog_result) return null;

    if (dialog_result.dialog_action === 'delete') {
      if (!this._confirm_delete(storage_unit.unit_name)) return null;
      return this._run(async () => { await this.api.delete_unit(storage_unit.unit_id); return { unit_deleted: true }; });
    }
    const unit_values = dialog_result.dialog_values;
    if (storage_unit) {
      return this._run(() => this.api.update_unit(storage_unit.unit_id, {
        ...storage_unit, ...unit_values, compartments: undefined,
      }));
    }
    const chosen_preset = unit_presets.find((unit_preset) => unit_preset.preset_key === unit_values.unit_preset);
    if (chosen_preset?.preset_width_cm) {
      unit_values.unit_placement = {
        placement_width_cm: chosen_preset.preset_width_cm,
        placement_height_cm: chosen_preset.preset_height_cm,
        placement_depth_cm: chosen_preset.preset_depth_cm,
      };
    }
    return this._run(() => this.api.create_unit(unit_values));
  }

  // ---- compartments --------------------------------------------------------

  _compartment_options(storage_units) {
    return storage_units.filter((storage_unit) => storage_unit.compartments.length).map((storage_unit) => ({
      option_group: storage_unit.unit_name,
      group_options: storage_unit.compartments.map((compartment) => ({
        option_value: compartment.compartment_id,
        option_label: compartment.compartment_label,
      })),
    }));
  }

  async edit_compartment(storage_unit, compartment = null, compartment_defaults = {}) {
    const compartment_fields = [
      { field_name: 'compartment_label', field_label: this.t('compartment.label'), field_required: true },
      { field_name: 'compartment_row', field_label: this.t('compartment.row'), field_type: 'number', field_step: 1, field_min: 1, field_required: true, field_group: 'pos' },
      { field_name: 'compartment_column', field_label: this.t('compartment.column'), field_type: 'number', field_step: 1, field_min: 1, field_required: true, field_group: 'pos' },
      { field_name: 'compartment_row_span', field_label: this.t('compartment.row_span'), field_type: 'number', field_step: 1, field_min: 1, field_required: true, field_group: 'span' },
      { field_name: 'compartment_column_span', field_label: this.t('compartment.column_span'), field_type: 'number', field_step: 1, field_min: 1, field_required: true, field_group: 'span' },
      { field_name: 'compartment_keywords', field_label: this.t('field.keywords'), field_type: 'keywords', field_hint: this.t('field.keywords_hint') },
      { field_name: 'compartment_value_min', field_label: this.t('compartment.value_min'), field_type: 'number', field_group: 'range' },
      { field_name: 'compartment_value_max', field_label: this.t('compartment.value_max'), field_type: 'number', field_group: 'range' },
      {
        field_name: 'compartment_value_unit', field_label: this.t('compartment.value_unit'), field_type: 'select', field_group: 'range',
        field_options: [{ option_value: '', option_label: '-' }, { option_value: 'ohm', option_label: 'Ω' }, { option_value: 'f', option_label: 'F' }, { option_value: 'v', option_label: 'V' }],
      },
      { field_name: 'compartment_notes', field_label: this.t('field.notes'), field_type: 'textarea' },
    ];
    const compartment_initial = compartment || { compartment_row_span: 1, compartment_column_span: 1, ...compartment_defaults };
    const dialog_result = await new FormDialog(this.t(compartment ? 'compartment.edit' : 'compartment.new'), compartment_fields, this._dialog_texts())
      .open(compartment_initial, { allow_delete: Boolean(compartment) });
    if (!dialog_result) return null;
    if (dialog_result.dialog_action === 'delete') {
      if (!this._confirm_delete(compartment.compartment_label)) return null;
      return this._run(async () => { await this.api.delete_compartment(compartment.compartment_id); return { compartment_deleted: true }; });
    }
    return this._run(() => (compartment
      ? this.api.update_compartment(compartment.compartment_id, dialog_result.dialog_values)
      : this.api.create_compartment(storage_unit.unit_id, dialog_result.dialog_values)));
  }

  // ---- items and tools -----------------------------------------------------

  _attachment_block(item) {
    const block_root = el('div', { class: 'attachments' });
    const render_block = () => {
      clear(block_root);
      block_root.append(el('div', { class: 'form__label' }, this.t('item.attachments')));
      const attachment_list = el('ul', { class: 'attachments__list' });
      for (const attachment of item.item_attachments) {
        attachment_list.append(el('li', {},
          el('a', { href: this.api.attachment_url(attachment.attachment_id), download: attachment.attachment_filename }, attachment.attachment_filename),
          el('small', {}, ` ${(attachment.attachment_size_bytes / 1024).toFixed(0)} KB `),
          el('button', {
            type: 'button', class: 'btn btn--small btn--ghost', 'aria-label': this.t('action.delete'),
            onclick: async () => {
              if (!this._confirm_delete(attachment.attachment_filename)) return;
              await this._run(() => this.api.delete_attachment(attachment.attachment_id));
              item.item_attachments = item.item_attachments.filter((other) => other.attachment_id !== attachment.attachment_id);
              render_block();
            },
          }, '✕')));
      }
      block_root.append(attachment_list);
      block_root.append(el('label', { class: 'btn btn--small' }, this.t('item.attach'),
        el('input', {
          type: 'file', multiple: true, hidden: true,
          onchange: async (change_event) => {
            for (const upload_file of change_event.target.files) {
              const new_attachment = await this._run(() => this.api.upload_attachment(item.item_id, upload_file));
              if (new_attachment) item.item_attachments.push(new_attachment);
            }
            render_block();
          },
        })));
      block_root.append(el('small', { class: 'form__hint' }, this.t('item.attach_hint')));
    };
    render_block();
    return block_root;
  }

  async edit_item(item = null, item_defaults = {}) {
    const all_units = await this.api.list_units();
    const item_fields = [
      { field_name: 'item_name', field_label: this.t('item.name'), field_required: true },
      {
        field_name: 'item_kind', field_label: this.t('item.kind'), field_type: 'select',
        field_options: [{ option_value: 'part', option_label: this.t('item_kind.part') }, { option_value: 'tool', option_label: this.t('item_kind.tool') }],
      },
      { field_name: 'item_quantity', field_label: this.t('item.quantity'), field_type: 'number', field_step: 1, field_min: 0, field_group: 'qty' },
      { field_name: 'item_min_quantity', field_label: this.t('item.min_quantity'), field_type: 'number', field_step: 1, field_min: 0, field_group: 'qty' },
      { field_name: 'item_unit', field_label: this.t('item.unit'), field_group: 'qty' },
      {
        field_name: 'compartment_id', field_label: this.t('item.compartment'), field_type: 'select', field_numeric: true,
        field_options: [{ option_value: '', option_label: this.t('item.no_compartment') }, ...this._compartment_options(all_units)],
      },
      { field_name: 'item_location_note', field_label: this.t('item.location_note'), field_hint: this.t('item.location_note_hint') },
      { field_name: 'item_keywords', field_label: this.t('field.keywords'), field_type: 'keywords', field_hint: this.t('field.keywords_hint') },
      { field_name: 'item_length_mm', field_label: this.t('item.length_mm'), field_type: 'number', field_min: 0, field_group: 'dim' },
      { field_name: 'item_width_mm', field_label: this.t('item.width_mm'), field_type: 'number', field_min: 0, field_group: 'dim' },
      { field_name: 'item_height_mm', field_label: this.t('item.height_mm'), field_type: 'number', field_min: 0, field_group: 'dim' },
      { field_name: 'item_url', field_label: this.t('item.url'), field_type: 'url' },
      { field_name: 'item_notes', field_label: this.t('field.notes'), field_type: 'textarea' },
    ];
    const item_dialog = new FormDialog(this.t(item ? 'item.edit' : 'item.new'), item_fields, this._dialog_texts());
    if (item) item_dialog.with_extra(this._attachment_block(item));
    else item_dialog.with_extra(el('small', { class: 'form__hint' }, this.t('item.attach_after_save')));

    const dialog_result = await item_dialog.open(item || { item_kind: 'part', ...item_defaults }, { allow_delete: Boolean(item) });
    if (!dialog_result) return item ? { item_maybe_changed: true } : null;
    if (dialog_result.dialog_action === 'delete') {
      if (!this._confirm_delete(item.item_name)) return null;
      return this._run(async () => { await this.api.delete_item(item.item_id); return { item_deleted: true }; });
    }
    return this._run(() => (item
      ? this.api.update_item(item.item_id, dialog_result.dialog_values)
      : this.api.create_item(dialog_result.dialog_values)));
  }

  // ---- shopping ------------------------------------------------------------

  async edit_shopping_entry(shopping_entry = null, entry_defaults = {}) {
    const entry_fields = [
      { field_name: 'entry_name', field_label: this.t('shopping.name'), field_required: true },
      { field_name: 'entry_quantity', field_label: this.t('item.quantity'), field_type: 'number', field_step: 1, field_min: 1, field_required: true },
      { field_name: 'entry_note', field_label: this.t('field.notes') },
    ];
    const dialog_result = await new FormDialog(this.t(shopping_entry ? 'shopping.edit' : 'shopping.new'), entry_fields, this._dialog_texts())
      .open(shopping_entry || { entry_quantity: 1, ...entry_defaults }, { allow_delete: Boolean(shopping_entry) });
    if (!dialog_result) return null;
    if (dialog_result.dialog_action === 'delete') {
      return this._run(async () => { await this.api.delete_shopping_entry(shopping_entry.entry_id); return { entry_deleted: true }; });
    }
    const entry_values = { ...(shopping_entry || entry_defaults), ...dialog_result.dialog_values };
    return this._run(() => (shopping_entry
      ? this.api.update_shopping_entry(shopping_entry.entry_id, entry_values)
      : this.api.create_shopping_entry(entry_values)));
  }
}
