# Changelog

## 0.1.0 - 2026-12-01

- Dimensional and chargeable weight checks on a shipment CSV, with CBM in the report.
- Presets: `air-cm-kg` (IATA 6000, default), `air-in-lb` (166), `air-in-kg` (366), `express-cm-kg` (5000), `ocean-cm-kg` (1000).
- `--divisor`, `--tolerance`, `--round`, `--strict`, `--format json`.
- Zero runtime dependencies. Tests and example outputs are checked on Python 3.10-3.13.
