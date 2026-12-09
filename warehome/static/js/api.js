export class ApiError extends Error {
  constructor(error_status, error_detail) {
    super(typeof error_detail === 'string' ? error_detail : JSON.stringify(error_detail));
    this.error_status = error_status;
  }
}

/** Thin wrapper around fetch so views never build URLs or parse errors themselves. */
export class ApiClient {
  constructor(api_base = '/api') {
    this.api_base = api_base;
  }

  async request(request_method, request_path, request_body, request_options = {}) {
    const fetch_options = { method: request_method, headers: {} };
    if (request_body instanceof FormData) {
      fetch_options.body = request_body;
    } else if (request_body !== undefined) {
      fetch_options.headers['Content-Type'] = 'application/json';
      fetch_options.body = JSON.stringify(request_body);
    }
    const fetch_response = await fetch(this.api_base + request_path, fetch_options);
    if (!fetch_response.ok) {
      let error_detail = fetch_response.statusText;
      try { error_detail = (await fetch_response.json()).detail; } catch { /* body was not JSON */ }
      throw new ApiError(fetch_response.status, error_detail);
    }
    if (fetch_response.status === 204) return null;
    return request_options.as_text ? fetch_response.text() : fetch_response.json();
  }

  get(request_path) { return this.request('GET', request_path); }
  post(request_path, request_body) { return this.request('POST', request_path, request_body ?? {}); }
  put(request_path, request_body) { return this.request('PUT', request_path, request_body); }
  delete(request_path) { return this.request('DELETE', request_path); }

  list_units() { return this.get('/units'); }
  get_unit(unit_id) { return this.get(`/units/${unit_id}`); }
  create_unit(unit_data) { return this.post('/units', unit_data); }
  update_unit(unit_id, unit_data) { return this.put(`/units/${unit_id}`, unit_data); }
  delete_unit(unit_id) { return this.delete(`/units/${unit_id}`); }
  fill_unit(unit_id) { return this.post(`/units/${unit_id}/fill`); }
  list_presets() { return this.get('/presets'); }

  create_compartment(unit_id, compartment_data) { return this.post(`/units/${unit_id}/compartments`, compartment_data); }
  update_compartment(compartment_id, compartment_data) { return this.put(`/compartments/${compartment_id}`, compartment_data); }
  delete_compartment(compartment_id) { return this.delete(`/compartments/${compartment_id}`); }

  list_items(item_filter = {}) {
    const query_params = new URLSearchParams(Object.entries(item_filter).filter(([, filter_value]) => filter_value !== undefined && filter_value !== null));
    return this.get(`/items?${query_params}`);
  }
  get_item(item_id) { return this.get(`/items/${item_id}`); }
  create_item(item_data) { return this.post('/items', item_data); }
  update_item(item_id, item_data) { return this.put(`/items/${item_id}`, item_data); }
  adjust_item(item_id, adjust_delta) { return this.post(`/items/${item_id}/adjust`, { adjust_delta }); }
  delete_item(item_id) { return this.delete(`/items/${item_id}`); }
  upload_attachment(item_id, upload_file) {
    const upload_form = new FormData();
    upload_form.append('upload_file', upload_file);
    return this.request('POST', `/items/${item_id}/attachments`, upload_form);
  }
  list_models() { return this.get('/models'); }
  attach_model(item_id, model_key) { return this.post(`/items/${item_id}/attachments/model/${encodeURIComponent(model_key)}`); }
  delete_attachment(attachment_id) { return this.delete(`/attachments/${attachment_id}`); }
  attachment_url(attachment_id) { return `${this.api_base}/attachments/${attachment_id}`; }

  list_rooms() { return this.get('/rooms'); }
  create_room(room_data) { return this.post('/rooms', room_data); }
  update_room(room_id, room_data) { return this.put(`/rooms/${room_id}`, room_data); }
  delete_room(room_id) { return this.delete(`/rooms/${room_id}`); }

  search(query_text) { return this.get(`/search?q=${encodeURIComponent(query_text)}`); }

  shopping_overview() { return this.get('/shopping'); }
  shopping_text() { return this.request('GET', '/shopping.txt', undefined, { as_text: true }); }
  create_shopping_entry(entry_data) { return this.post('/shopping', entry_data); }
  update_shopping_entry(entry_id, entry_data) { return this.put(`/shopping/${entry_id}`, entry_data); }
  delete_shopping_entry(entry_id) { return this.delete(`/shopping/${entry_id}`); }
  delete_done_shopping_entries() { return this.delete('/shopping/done'); }

  backup_url() { return `${this.api_base}/backup`; }
  import_backup(backup_data, import_replace) { return this.request('POST', `/backup?replace=${import_replace ? 'true' : 'false'}`, backup_data); }
  list_examples() { return this.get('/examples'); }
  load_example(example_key) { return this.post(`/examples/${encodeURIComponent(example_key)}`); }
}
