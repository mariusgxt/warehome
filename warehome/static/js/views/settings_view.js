import { el } from '../dom.js';
import { View } from './view.js';

export class SettingsView extends View {
  async render() {
    const example_list = await this.api.list_examples();
    const language_select = el('select', {
      onchange: async (change_event) => {
        this.app_context.i18n.set_language(change_event.target.value);
        location.reload();
      },
    }, this.app_context.i18n.i18n_languages.map((language_code) => el('option', { value: language_code }, this.t(`language.${language_code}`))));
    language_select.value = this.app_context.i18n.i18n_language;

    const import_input = el('input', {
      type: 'file', accept: 'application/json,.json', hidden: true,
      onchange: async (change_event) => {
        const backup_file = change_event.target.files[0];
        if (!backup_file) return;
        const import_replace = window.confirm(this.t('settings.import_replace'));
        try {
          const import_counts = await this.api.import_backup(JSON.parse(await backup_file.text()), import_replace);
          this.app_context.toast.show(this.t('settings.imported', import_counts));
        } catch (import_error) {
          this.app_context.toast.error(import_error);
        }
        change_event.target.value = '';
      },
    });

    this.mount([
      this.page_header(this.t('nav.settings')),
      el('section', { class: 'card' }, el('h2', {}, this.t('settings.language')), language_select),
      el('section', { class: 'card' },
        el('h2', {}, this.t('settings.backup')),
        el('p', { class: 'muted' }, this.t('settings.backup_hint')),
        el('a', { class: 'btn', href: this.api.backup_url(), download: 'warehome-backup.json' }, this.t('settings.export')),
        ' ',
        el('label', { class: 'btn' }, this.t('settings.import'), import_input)),
      el('section', { class: 'card' },
        el('h2', {}, this.t('settings.examples')),
        example_list.map((example_entry) => el('button', {
          type: 'button', class: 'btn',
          onclick: async () => {
            try {
              await this.api.load_example(example_entry.example_key);
              this.app_context.toast.show(this.t('settings.example_loaded'));
            } catch (load_error) { this.app_context.toast.error(load_error); }
          },
        }, this.t('storage.load_example', { title: example_entry.example_title })))),
    ]);
  }
}
