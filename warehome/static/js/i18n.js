/**
 * Loads one JSON dictionary per language. Missing keys fall back to German
 * and then to the key itself, so a half translated language still works.
 */
export class I18n {
  constructor(i18n_languages = ['de', 'en'], i18n_fallback = 'de') {
    this.i18n_languages = i18n_languages;
    this.i18n_fallback = i18n_fallback;
    this.i18n_language = i18n_fallback;
    this.i18n_dictionaries = {};
  }

  detect_language() {
    const stored_language = localStorage.getItem('warehome_language');
    if (this.i18n_languages.includes(stored_language)) return stored_language;
    const browser_language = (navigator.language || '').slice(0, 2);
    return this.i18n_languages.includes(browser_language) ? browser_language : this.i18n_fallback;
  }

  async load(i18n_language = this.detect_language()) {
    for (const language_code of new Set([this.i18n_fallback, i18n_language])) {
      if (!this.i18n_dictionaries[language_code]) {
        this.i18n_dictionaries[language_code] = await (await fetch(`/static/i18n/${language_code}.json`)).json();
      }
    }
    this.i18n_language = i18n_language;
    document.documentElement.lang = i18n_language;
  }

  set_language(i18n_language) {
    localStorage.setItem('warehome_language', i18n_language);
  }

  t(text_key, text_params = {}) {
    const text_template =
      this.i18n_dictionaries[this.i18n_language]?.[text_key] ?? this.i18n_dictionaries[this.i18n_fallback]?.[text_key] ?? text_key;
    return text_template.replace(/\{(\w+)\}/g, (placeholder_text, param_name) => text_params[param_name] ?? placeholder_text);
  }
}
