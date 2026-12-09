# Warehome

A self-hosted inventory for electronics parts, tools and the furniture they live in.
Runs on your PC, opens in any browser and works on your phone over the home network.

- **Your own furniture.** Create shelves, cabinets, drawer units and boxes as a grid. Compartments can span several rows or columns (wide drawers), and boxes can stand inside a compartment of another unit. Presets for common furniture (Kallax, Alex, small parts drawer units) fill in the grid for you.
- **Search that knows the shop floor.** `9V`, `Batterie` or `Akku` all lead to the compartment "Strom". Synonyms live in `warehome/data/synonyms.json`. Values work too: `220 Ohm`, `4k7` or `470k` find the resistor drawer whose range contains them.
- **Sketch with highlight.** Results are drawn on a sketch of the shelf and the matching compartment pulses.
- **Parts and tools** with quantity, minimum stock, keywords, dimensions in mm, links and file attachments (datasheets, photos, STEP/STL models for CAD).
- **3D room view.** A wireframe model of your room with every placed unit and its compartments. Search hits light up in 3D, and tapping a drawer opens it.
- **Shopping list** with manual entries and suggestions for everything below minimum stock.
- **Backup** as a single JSON file. German and English UI.

## Getting started

Requires Python 3.11 or newer.

Windows: double-click `start.bat`. Linux/macOS: `./start.sh`.

Or by hand:

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\pip ...
.venv/bin/python -m warehome
```

The console prints two addresses: one for this PC and one for your phone (same Wi-Fi).
On Windows the firewall may ask whether Python may accept connections; allow it for private networks.

On first start the storage page offers to load an example shelf (a 4x10 small parts drawer unit).

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `WAREHOME_DATA_DIR` | `./data` | Database and attachments |
| `WAREHOME_HOST` | `0.0.0.0` | Use `127.0.0.1` to keep it off the network |
| `WAREHOME_PORT` | `8420` | Picked to stay clear of other dev servers on 8000 |
| `WAREHOME_SYNONYMS` | - | Extra synonym file, same format as `warehome/data/synonyms.json` |

There is no login. Run it only on a network you trust.

## Development

```sh
pip install -r requirements-dev.txt
pytest
```

Layout:

```
warehome/
  db/            SQLite connection and migrations
  domain/        pydantic models, grid layout rules
  repositories/  one class per table group
  search/        tokenizer, synonyms, value parser, ranking
  services/      use cases (inventory, shopping, backup, attachments, presets)
  api/           FastAPI routers
  static/        browser app (plain ES modules, no build step)
```

The API is documented at `/docs` while the server runs.

The room view uses three.js (MIT), vendored under `warehome/static/vendor/three` so it works offline.
