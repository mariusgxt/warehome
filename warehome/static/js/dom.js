// Tiny hyperscript helper. A framework would be overkill for a handful of views,
// and no build step keeps the app installable with Python alone.
export function el(tag_name, element_attrs = {}, ...element_children) {
  const element_node = document.createElement(tag_name);
  for (const [attr_name, attr_value] of Object.entries(element_attrs || {})) {
    if (attr_value === null || attr_value === undefined || attr_value === false) continue;
    if (attr_name.startsWith('on') && typeof attr_value === 'function') {
      element_node.addEventListener(attr_name.slice(2), attr_value);
    } else if (attr_name === 'class') {
      element_node.className = attr_value;
    } else if (attr_name === 'style' && typeof attr_value === 'object') {
      Object.assign(element_node.style, attr_value);
    } else if (attr_name in element_node && typeof attr_value !== 'string') {
      element_node[attr_name] = attr_value;
    } else {
      element_node.setAttribute(attr_name, attr_value === true ? '' : attr_value);
    }
  }
  append_children(element_node, element_children);
  return element_node;
}

export function append_children(parent_node, child_list) {
  for (const child_item of child_list.flat(Infinity)) {
    if (child_item === null || child_item === undefined || child_item === false) continue;
    parent_node.append(child_item instanceof Node ? child_item : document.createTextNode(String(child_item)));
  }
}

export function clear(parent_node) {
  parent_node.replaceChildren();
  return parent_node;
}

export function debounce(callback_fn, wait_ms) {
  let timer_id = null;
  return (...callback_args) => {
    clearTimeout(timer_id);
    timer_id = setTimeout(() => callback_fn(...callback_args), wait_ms);
  };
}
