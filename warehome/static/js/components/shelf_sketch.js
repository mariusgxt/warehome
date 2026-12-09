import { el } from '../dom.js';

/**
 * Draws a storage unit as a CSS grid that mirrors the real furniture.
 * CSS grid instead of SVG because labels need to wrap and stay tappable on a phone.
 */
export class ShelfSketch {
  constructor(sketch_options = {}) {
    this.sketch_highlight_ids = new Set(sketch_options.highlight_ids || []);
    this.sketch_primary_id = sketch_options.primary_id ?? null;
    this.sketch_selected_id = sketch_options.selected_id ?? null;
    this.sketch_compact = Boolean(sketch_options.compact);
    this.sketch_show_free_cells = Boolean(sketch_options.show_free_cells);
    this.on_select = sketch_options.on_select || null;
    this.on_free_cell = sketch_options.on_free_cell || null;
  }

  static occupied_cells(storage_unit) {
    const occupied_set = new Set();
    for (const compartment of storage_unit.compartments) {
      for (let cell_row = compartment.compartment_row; cell_row < compartment.compartment_row + compartment.compartment_row_span; cell_row++) {
        for (let cell_column = compartment.compartment_column; cell_column < compartment.compartment_column + compartment.compartment_column_span; cell_column++) {
          occupied_set.add(`${cell_row}:${cell_column}`);
        }
      }
    }
    return occupied_set;
  }

  render(storage_unit) {
    const sketch_dimmed = this.sketch_highlight_ids.size > 0;
    const sketch_grid = el('div', {
      class: `sketch${this.sketch_compact ? ' sketch--compact' : ''}`,
      style: {
        gridTemplateColumns: `repeat(${storage_unit.unit_columns}, minmax(0, 1fr))`,
        gridTemplateRows: `repeat(${storage_unit.unit_rows}, auto)`,
      },
      role: 'grid',
      'aria-label': storage_unit.unit_name,
    });

    for (const compartment of storage_unit.compartments) {
      const compartment_highlighted = this.sketch_highlight_ids.has(compartment.compartment_id);
      const compartment_classes = ['sketch__cell'];
      if (compartment_highlighted) compartment_classes.push('is-highlight');
      if (compartment.compartment_id === this.sketch_primary_id) compartment_classes.push('is-primary');
      if (compartment.compartment_id === this.sketch_selected_id) compartment_classes.push('is-selected');
      if (sketch_dimmed && !compartment_highlighted) compartment_classes.push('is-dim');

      sketch_grid.append(
        el('button', {
          type: 'button',
          class: compartment_classes.join(' '),
          'data-compartment-id': compartment.compartment_id,
          style: {
            gridRow: `${compartment.compartment_row} / span ${compartment.compartment_row_span}`,
            gridColumn: `${compartment.compartment_column} / span ${compartment.compartment_column_span}`,
          },
          title: compartment.compartment_label,
          onclick: () => this.on_select?.(compartment),
        },
        el('span', { class: 'sketch__label' }, compartment.compartment_label),
        compartment.compartment_item_count > 0 && !this.sketch_compact
          ? el('span', { class: 'sketch__count' }, compartment.compartment_item_count)
          : null),
      );
    }

    if (this.sketch_show_free_cells) {
      const occupied_set = ShelfSketch.occupied_cells(storage_unit);
      for (let cell_row = 1; cell_row <= storage_unit.unit_rows; cell_row++) {
        for (let cell_column = 1; cell_column <= storage_unit.unit_columns; cell_column++) {
          if (occupied_set.has(`${cell_row}:${cell_column}`)) continue;
          sketch_grid.append(el('button', {
            type: 'button',
            class: 'sketch__free',
            style: { gridRow: `${cell_row}`, gridColumn: `${cell_column}` },
            'aria-label': `+ ${cell_row}/${cell_column}`,
            onclick: () => this.on_free_cell?.(cell_row, cell_column),
          }, '+'));
        }
      }
    }
    return sketch_grid;
  }

  /** Scrolls the primary hit into view; on a phone the shelf is taller than the screen. */
  static focus_primary(sketch_root) {
    sketch_root.querySelector('.is-primary, .is-selected')?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }
}
