import { el } from '../dom.js';
import { View } from './view.js';

export class ShoppingView extends View {
  async render() {
    const shopping_overview = await this.api.shopping_overview();
    const run_safely = async (action_fn) => {
      try { await action_fn(); this.refresh(); } catch (action_error) { this.app_context.toast.error(action_error); }
    };

    const suggestion_nodes = shopping_overview.shopping_suggestions.map((shopping_suggestion) => el('li', { class: 'row' },
      el('span', { class: 'row__main' }, shopping_suggestion.item_name,
        el('small', { class: 'muted' }, ` ${shopping_suggestion.item_quantity} / min ${shopping_suggestion.item_min_quantity}`)),
      shopping_suggestion.suggestion_on_list
        ? el('span', { class: 'badge' }, this.t('shopping.on_list'))
        : el('button', {
          type: 'button', class: 'btn btn--small',
          onclick: () => run_safely(() => this.api.create_shopping_entry({
            entry_name: shopping_suggestion.item_name,
            entry_quantity: shopping_suggestion.suggestion_quantity,
            item_id: shopping_suggestion.item_id,
          })),
        }, this.t('shopping.add_suggestion', { count: shopping_suggestion.suggestion_quantity }))));

    const entry_nodes = shopping_overview.shopping_entries.map((shopping_entry) => el('li', { class: `row${shopping_entry.entry_done ? ' is-done' : ''}` },
      el('input', {
        type: 'checkbox', checked: shopping_entry.entry_done, 'aria-label': this.t('shopping.done'),
        onchange: (change_event) => run_safely(() => this.api.update_shopping_entry(shopping_entry.entry_id, { ...shopping_entry, entry_done: change_event.target.checked })),
      }),
      el('button', {
        type: 'button', class: 'row__main link',
        onclick: async () => { if (await this.editors.edit_shopping_entry(shopping_entry)) this.refresh(); },
      }, `${shopping_entry.entry_quantity}× ${shopping_entry.entry_name}`, shopping_entry.entry_note ? el('small', { class: 'muted' }, ` ${shopping_entry.entry_note}`) : null)));

    this.mount([
      this.page_header(this.t('nav.shopping'),
        el('button', {
          type: 'button', class: 'btn',
          onclick: async () => {
            const shopping_text = await this.api.shopping_text();
            try {
              await navigator.clipboard.writeText(shopping_text);
              this.app_context.toast.show(this.t('shopping.copied'));
            } catch {
              // Clipboard API needs HTTPS or localhost; on the phone over plain LAN HTTP fall back to a text view.
              this.app_context.toast.show(shopping_text, 'info', 15000);
            }
          },
        }, this.t('shopping.copy')),
        el('button', {
          type: 'button', class: 'btn btn--primary',
          onclick: async () => { if (await this.editors.edit_shopping_entry()) this.refresh(); },
        }, this.t('shopping.new'))),
      suggestion_nodes.length ? el('section', { class: 'card' }, el('h2', {}, this.t('shopping.suggestions')), el('ul', { class: 'rows' }, suggestion_nodes)) : null,
      el('section', { class: 'card' },
        el('h2', {}, this.t('shopping.list')),
        entry_nodes.length ? el('ul', { class: 'rows' }, entry_nodes) : el('p', { class: 'muted' }, this.t('shopping.empty')),
        shopping_overview.shopping_entries.some((shopping_entry) => shopping_entry.entry_done)
          ? el('button', { type: 'button', class: 'btn btn--small', onclick: () => run_safely(() => this.api.delete_done_shopping_entries()) }, this.t('shopping.clear_done'))
          : null),
    ]);
  }
}
