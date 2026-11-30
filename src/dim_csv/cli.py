"""Command line for dim-csv."""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .check import PRESETS, audit


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="dim-csv",
        description="Check a shipment CSV for dimensional weight, chargeable weight and optional CBM.",
    )
    p.add_argument("--version", action="version", version=f"dim-csv {__version__}")
    p.add_argument("file")
    p.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default="air-cm-kg",
        help="divisor and units (default: air-cm-kg, IATA 6000)",
    )
    p.add_argument("--divisor", help="override the preset divisor")
    p.add_argument("--tolerance", default="0", help="allowed absolute difference, default 0")
    p.add_argument("--round", dest="round_to", type=int, default=3, help="round dimensional weight to this many decimals (default 3)")
    p.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    p.add_argument("--format", choices=("text", "json"), default="text")
    a = p.parse_args(argv)
    try:
        div, length_unit, _w = PRESETS[a.preset]
        if a.divisor:
            div = Decimal(a.divisor)
        findings, summary = audit(
            Path(a.file),
            divisor=div,
            length_unit=length_unit,
            tolerance=Decimal(a.tolerance),
            round_to=a.round_to,
        )
    except (OSError, ValueError, UnicodeDecodeError, InvalidOperation, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.format == "json":
        json.dump({"summary": summary, "findings": [f.__dict__ for f in findings]}, sys.stdout, indent=2, default=str)
        sys.stdout.write("\n")
    else:
        print(
            f"{summary['rows']} row(s), divisor {summary['divisor']} ({summary['length_unit']}): "
            f"{summary['errors']} error(s), {summary['warnings']} warning(s)"
        )
        for f in findings:
            print(f"  {f.line()}")
    errors = any(f.level == "error" for f in findings)
    warnings = any(f.level == "warning" for f in findings)
    if errors or (a.strict and warnings):
        return 1
    return 0
