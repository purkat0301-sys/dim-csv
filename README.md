> **Need to check that the chargeable weight on a shipment file is the greater of actual and dimensional weight, before you accept the rate? Start here.**
> dim-csv reads length, width, height and actual weight from a CSV, applies a published divisor (IATA 6,000 cm3/kg by default), and compares `max(actual, dimensional)` with the charged weight. It is an arithmetic check, not a carrier quote.

<div align="center">

# dim-csv

**Is the charged weight the greater of actual and dimensional weight?**

[![CI](https://github.com/purkat0301-sys/dim-csv/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/dim-csv/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/messy.svg" alt="dim-csv reporting a charged weight below the dimensional weight of a two-carton pallet" width="900">

<sub>Real output on the fictional file in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

Air cargo is priced on the greater of gross weight and volumetric weight (length x width x height, divided by a divisor). A charged-weight cell copied from the actual kilos, or a divisor of 5,000 used when the contract says 6,000, will not jump out of a spreadsheet. dim-csv is a local check on that CSV.

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/dim-csv

dim-csv shipments.csv
dim-csv shipments.csv --preset express-cm-kg
dim-csv shipments.csv --divisor 6000 --tolerance 0.5
```

Default columns (with aliases): `length`, `width`, `height`, `actual` / `gross_weight`, optional `charged` / `chargeable_weight`, optional `pieces` (default 1), optional `sku`.

Presets: `air-cm-kg` (IATA 6000, default), `air-in-lb` (166), `air-in-kg` (366), `express-cm-kg` (5000), `ocean-cm-kg` (1000, a 1:1 tonne per cubic metre).

## What it checks

| Code | Meaning |
|---|---|
| `chargeable-mismatch` | The charged weight is further from `max(actual, dimensional)` than `--tolerance` |
| `missing-dimension`, `bad-dimension`, `bad-number`, `bad-weight` | A required size is empty, not positive, or not a number |
| `missing-actual`, `missing-charged` | Warning: a weight cell is empty; the computed figure is still printed |

Dimensional weight is rounded to three decimal places by default (`--round`). CBM is included in the message.

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` usage or read error.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/dim-csv
- run: dim-csv shipments.csv
```

## Limitations

- The divisor is yours to set. Carriers and contracts differ; this tool does not look up a tariff.
- Units are taken from the preset. A file that mixes cm and in is not converted in 0.1.0.
- Dimensions are used as written; some integrator tariffs require rounding each side first.
- Tested on the public worked example and made-up files, not on a live booking extract.

## Compared with other options

A GitHub search on 2026-12-01 found several volumetric-weight *calculators* (web and desktop). dim-csv is a zero-dependency Python CLI that audits a shipment CSV against the charged-weight column.

Related: [pack-csv](https://github.com/purkat0301-sys/pack-csv), [vgm-check](https://github.com/purkat0301-sys/vgm-check), [landed-cost](https://github.com/purkat0301-sys/landed-cost).

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
