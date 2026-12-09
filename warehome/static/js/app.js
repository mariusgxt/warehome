import { ApiClient } from './api.js';
import { I18n } from './i18n.js';
import { Router } from './router.js';
import { Editors } from './editors.js';
import { Toast } from './components/toast.js';
import { debounce } from './dom.js';
import { StorageView } from './views/storage_view.js';
import { UnitView } from './views/unit_view.js';
import { SearchView } from './views/search_view.js';
import { ItemsView } from './views/items_view.js';
import { ShoppingView } from './views/shopping_view.js';
import { SettingsView } from './views/settings_view.js';
import { RoomView } from './views/room_view.js';

/** Composition root: builds the shared context once and maps routes to views. */
class WarehomeApp {
  constructor() {
    this.app_context = {
      api: new ApiClient(),
      i18n: new I18n(),
      toast: new Toast(),
      outlet: document.getElementById('outlet'),
      search_input: document.getElementById('search-input'),
    };
    this.app_context.router = new Router(this.app_context.outlet);
    this.app_context.editors = new Editors(this.app_context);
  }

  translate_static() {
    for (const text_node of document.querySelectorAll('[data-i18n]')) {
      text_node.textContent = this.app_context.i18n.t(text_node.dataset.i18n);
    }
    for (const placeholder_node of document.querySelectorAll('[data-i18n-placeholder]')) {
      placeholder_node.placeholder = this.app_context.i18n.t(placeholder_node.dataset.i18nPlaceholder);
    }
  }

  bind_search() {
    const { search_input, router } = this.app_context;
    // Typing updates the result page live, without piling up history entries on every key.
    const run_search = debounce((query_text) => {
      const on_search_page = router.current().route_path === '/search';
      router.go(`/search?q=${encodeURIComponent(query_text)}`, on_search_page);
    }, 250);
    search_input.addEventListener('input', () => run_search(search_input.value));
    document.getElementById('search-form').addEventListener('submit', (submit_event) => {
      submit_event.preventDefault();
      run_search(search_input.value);
    });
  }

  mark_active_nav() {
    const route_path = this.app_context.router.current().route_path;
    for (const nav_link of document.querySelectorAll('.nav a')) {
      const nav_target = nav_link.getAttribute('href').slice(1);
      nav_link.classList.toggle('is-active', nav_target === '/' ? route_path === '/' || route_path.startsWith('/unit') : route_path.startsWith(nav_target));
    }
  }

  wrap(view_factory) {
    return async (route_params, route_query) => {
      this.mark_active_nav();
      try {
        await view_factory().render(route_params, route_query);
      } catch (render_error) {
        this.app_context.toast.error(render_error);
      }
    };
  }

  async start() {
    await this.app_context.i18n.load();
    this.translate_static();
    this.bind_search();
    const app_context = this.app_context;
    app_context.router
      .add('/', this.wrap(() => new StorageView(app_context)))
      .add('/unit/:unit_id', this.wrap(() => new UnitView(app_context)))
      .add('/search', this.wrap(() => new SearchView(app_context)))
      .add('/room', this.wrap(() => new RoomView(app_context)))
      .add('/room/:room_id', this.wrap(() => new RoomView(app_context)))
      .add('/parts', this.wrap(() => new ItemsView(app_context, 'part')))
      .add('/tools', this.wrap(() => new ItemsView(app_context, 'tool')))
      .add('/shopping', this.wrap(() => new ShoppingView(app_context)))
      .add('/settings', this.wrap(() => new SettingsView(app_context)))
      .otherwise(this.wrap(() => new StorageView(app_context)));
    await app_context.router.resolve();
  }
}

new WarehomeApp().start();
