/** Hash router: works from any static file server and survives reloads on the phone. */
export class Router {
  constructor(router_outlet) {
    this.router_outlet = router_outlet;
    this.router_routes = [];
    this.router_fallback = null;
    window.addEventListener('hashchange', () => this.resolve());
  }

  add(route_pattern, route_handler) {
    const pattern_regex = new RegExp('^' + route_pattern.replace(/:(\w+)/g, '(?<$1>[^/]+)') + '$');
    this.router_routes.push({ pattern_regex, route_handler });
    return this;
  }

  otherwise(route_handler) {
    this.router_fallback = route_handler;
    return this;
  }

  current() {
    const hash_text = location.hash.replace(/^#/, '') || '/';
    const [route_path, route_query = ''] = hash_text.split('?');
    return { route_path, route_query: new URLSearchParams(route_query) };
  }

  go(route_target, route_replace = false) {
    if (route_replace) history.replaceState(null, '', '#' + route_target);
    else location.hash = route_target;
    if (route_replace) this.resolve();
  }

  async resolve() {
    const { route_path, route_query } = this.current();
    for (const { pattern_regex, route_handler } of this.router_routes) {
      const route_match = route_path.match(pattern_regex);
      if (route_match) return route_handler({ ...(route_match.groups || {}) }, route_query);
    }
    return this.router_fallback?.({}, route_query);
  }
}
