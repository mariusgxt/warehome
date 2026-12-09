import { el } from '../dom.js';

/**
 * Builds a modal form from a field list. Every create/edit form in the app
 * goes through this, so a new field is one line in forms.js instead of new markup.
 *
 * Field spec: { field_name, field_label, field_type, field_options, field_required, field_step, field_hint, field_group }
 * field_type: text | number | textarea | select | checkbox | keywords | url
 */
export class FormDialog {
  constructor(dialog_title, dialog_fields, dialog_texts) {
    this.dialog_title = dialog_title;
    this.dialog_fields = dialog_fields;
    this.dialog_texts = dialog_texts; // { save, cancel, delete? }
    this.dialog_extra = null;
  }

  /** Optional node shown under the fields, e.g. the attachment list of an item. */
  with_extra(extra_node) {
    this.dialog_extra = extra_node;
    return this;
  }

  _input_for(field_spec, field_value) {
    const input_id = `field_${field_spec.field_name}`;
    const shared_attrs = { id: input_id, name: field_spec.field_name, required: field_spec.field_required };
    switch (field_spec.field_type) {
      case 'textarea':
        return el('textarea', { ...shared_attrs, rows: 3 }, field_value ?? '');
      case 'checkbox':
        return el('input', { ...shared_attrs, type: 'checkbox', checked: Boolean(field_value) });
      case 'select': {
        const select_node = el('select', shared_attrs);
        for (const option_entry of field_spec.field_options) {
          if (option_entry.option_group) {
            const group_node = el('optgroup', { label: option_entry.option_group });
            for (const group_option of option_entry.group_options) {
              group_node.append(el('option', { value: group_option.option_value }, group_option.option_label));
            }
            select_node.append(group_node);
          } else {
            select_node.append(el('option', { value: option_entry.option_value }, option_entry.option_label));
          }
        }
        select_node.value = field_value === null || field_value === undefined ? '' : String(field_value);
        return select_node;
      }
      case 'keywords':
        return el('input', { ...shared_attrs, type: 'text', value: (field_value || []).join(', ') });
      case 'number':
        return el('input', { ...shared_attrs, type: 'number', inputmode: 'decimal', step: field_spec.field_step ?? 'any', min: field_spec.field_min, value: field_value ?? '' });
      default:
        return el('input', { ...shared_attrs, type: field_spec.field_type || 'text', value: field_value ?? '' });
    }
  }

  _read_value(field_spec, form_node) {
    const input_node = form_node.elements[field_spec.field_name];
    switch (field_spec.field_type) {
      case 'checkbox': return input_node.checked;
      case 'keywords': return input_node.value.split(',').map((keyword_text) => keyword_text.trim()).filter(Boolean);
      case 'number': return input_node.value === '' ? null : Number(input_node.value);
      case 'select': {
        if (input_node.value === '') return null;
        return field_spec.field_numeric ? Number(input_node.value) : input_node.value;
      }
      default: return input_node.value;
    }
  }

  /**
   * Resolves with { dialog_action: 'save', dialog_values } or { dialog_action: 'delete' } or null on cancel.
   * on_change gets (form_node, changed_name) so callers can wire dependent fields like presets.
   */
  open(initial_values = {}, open_options = {}) {
    return new Promise((resolve_fn) => {
      const form_node = el('form', { class: 'form', method: 'dialog' });
      let current_group = null;
      let group_node = form_node;
      for (const field_spec of this.dialog_fields) {
        if (field_spec.field_group !== current_group) {
          current_group = field_spec.field_group;
          group_node = current_group ? el('div', { class: 'form__row' }) : form_node;
          if (current_group) form_node.append(group_node);
        }
        const input_node = this._input_for(field_spec, initial_values[field_spec.field_name]);
        const label_node = field_spec.field_type === 'checkbox'
          ? el('label', { class: 'form__check' }, input_node, ' ', field_spec.field_label)
          : el('label', { class: 'form__field', for: input_node.id },
            el('span', { class: 'form__label' }, field_spec.field_label),
            input_node,
            field_spec.field_hint ? el('small', { class: 'form__hint' }, field_spec.field_hint) : null);
        group_node.append(label_node);
      }
      if (this.dialog_extra) form_node.append(this.dialog_extra);

      const error_node = el('p', { class: 'form__error', hidden: true });
      const dialog_node = el('dialog', { class: 'dialog' },
        el('h2', {}, this.dialog_title),
        form_node,
        error_node,
        el('div', { class: 'dialog__actions' },
          open_options.allow_delete ? el('button', { type: 'button', class: 'btn btn--danger', onclick: () => finish({ dialog_action: 'delete' }) }, this.dialog_texts.delete) : null,
          el('span', { class: 'spacer' }),
          el('button', { type: 'button', class: 'btn', onclick: () => finish(null) }, this.dialog_texts.cancel),
          el('button', { type: 'button', class: 'btn btn--primary', onclick: () => submit() }, this.dialog_texts.save)));

      const finish = (dialog_result) => {
        dialog_node.close();
        dialog_node.remove();
        resolve_fn(dialog_result);
      };
      const submit = () => {
        if (!form_node.reportValidity()) return;
        const dialog_values = {};
        for (const field_spec of this.dialog_fields) dialog_values[field_spec.field_name] = this._read_value(field_spec, form_node);
        finish({ dialog_action: 'save', dialog_values });
      };
      form_node.addEventListener('submit', (submit_event) => { submit_event.preventDefault(); submit(); });
      form_node.addEventListener('change', (change_event) => open_options.on_change?.(form_node, change_event.target.name));
      dialog_node.addEventListener('cancel', (cancel_event) => { cancel_event.preventDefault(); finish(null); });

      document.body.append(dialog_node);
      dialog_node.showModal();
      form_node.querySelector('input, select, textarea')?.focus();
    });
  }
}
