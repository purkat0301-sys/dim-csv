"""Dimensional and chargeable weight checks on a shipment CSV."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

ALIASES = {
    "id": ("sku", "item", "package", "carton", "hawb", "awb", "id", "line"),
    "length": ("length", "l", "len", "long"),
    "width": ("width", "w", "wide"),
    "height": ("height", "h", "high", "ht"),
    "actual": ("actual", "actual_weight", "gross", "gross_weight", "weight", "wt"),
    "charged": ("charged", "charged_weight", "chargeable", "chargeable_weight", "billed_weight"),
    "pieces": ("pieces", "pcs", "qty", "packages", "pkgs"),
}

PRESETS = {
    "air-cm-kg": (Decimal("6000"), "cm", "kg"),
    "air-in-lb": (Decimal("166"), "in", "lb"),
    "air-in-kg": (Decimal("366"), "in", "kg"),
    "express-cm-kg": (Decimal("5000"), "cm", "kg"),
    "ocean-cm-kg": (Decimal("1000"), "cm", "kg"),
}


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    item: str
    message: str

    def line(self) -> str:
        who = self.item or "list"
        return f"{who}: {self.level}: {self.code}: {self.message}"


def _dec(s: str | None) -> Decimal | None:
    if s is None:
        return None
    t = str(s).strip().replace(" ", "").replace(",", "")
    if t == "":
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        raise ValueError(f"not a number: {s!r}") from None


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None = None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        key = explicit.lower().replace(" ", "_")
        return lower.get(key) if explicit not in headers else explicit
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def volumetric(length: Decimal, width: Decimal, height: Decimal, pieces: Decimal, divisor: Decimal) -> Decimal:
    if divisor <= 0:
        raise ValueError("divisor must be positive")
    return (length * width * height * pieces) / divisor


def chargeable(actual: Decimal, dim: Decimal) -> Decimal:
    return actual if actual >= dim else dim


def cbm(length: Decimal, width: Decimal, height: Decimal, pieces: Decimal, length_unit: str) -> Decimal:
    """Cubic metres. length_unit is cm, in or m."""
    factor = {"cm": Decimal("0.000001"), "m": Decimal("1"), "in": Decimal("0.000016387064")}[length_unit]
    return length * width * height * pieces * factor


def audit(
    path: Path,
    *,
    divisor: Decimal = Decimal("6000"),
    length_unit: str = "cm",
    tolerance: Decimal = Decimal("0"),
    round_to: int | None = None,
) -> tuple[list[Finding], dict]:
    if length_unit not in {"cm", "in", "m"}:
        raise ValueError("length_unit must be cm, in or m")
    if tolerance < 0:
        raise ValueError("tolerance must be zero or positive")
    with _open(path) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"{path}: no header row")
        headers = list(reader.fieldnames)
        c_id = _col(headers, ALIASES["id"])
        c_l = _col(headers, ALIASES["length"])
        c_w = _col(headers, ALIASES["width"])
        c_h = _col(headers, ALIASES["height"])
        c_act = _col(headers, ALIASES["actual"])
        c_chg = _col(headers, ALIASES["charged"])
        c_pcs = _col(headers, ALIASES["pieces"])
        if c_l is None or c_w is None or c_h is None:
            raise ValueError(f"{path}: need length, width and height columns")
        findings: list[Finding] = []
        rows = 0
        for i, rec in enumerate(reader, start=1):
            item = ((rec.get(c_id) or "").strip() if c_id else "") or f"row {i}"
            rows += 1
            try:
                length = _dec(rec.get(c_l))
                width = _dec(rec.get(c_w))
                height = _dec(rec.get(c_h))
                actual = _dec(rec.get(c_act) if c_act else None)
                charged = _dec(rec.get(c_chg) if c_chg else None)
                pieces = _dec(rec.get(c_pcs) if c_pcs else None)
            except ValueError as e:
                findings.append(Finding("error", "bad-number", item, f"row {i}: {e}"))
                continue
            if pieces is None:
                pieces = Decimal("1")
            missing = [n for n, v in (("length", length), ("width", width), ("height", height)) if v is None]
            if missing:
                findings.append(Finding("error", "missing-dimension", item, f"row {i}: {', '.join(missing)} empty"))
                continue
            for name, val in (("length", length), ("width", width), ("height", height), ("pieces", pieces)):
                if val is not None and val <= 0:
                    findings.append(Finding("error", "bad-dimension", item, f"row {i}: {name} must be positive"))
            if actual is not None and actual < 0:
                findings.append(Finding("error", "bad-weight", item, f"row {i}: actual weight is negative"))
            if charged is not None and charged < 0:
                findings.append(Finding("error", "bad-weight", item, f"row {i}: charged weight is negative"))
            if length is None or width is None or height is None or pieces <= 0:
                continue
            dim = volumetric(length, width, height, pieces, divisor)
            if round_to is not None:
                quant = Decimal("1").scaleb(-round_to)
                dim = dim.quantize(quant, rounding=ROUND_HALF_UP)
            vol = cbm(length, width, height, pieces, length_unit)
            if actual is None:
                findings.append(Finding("warning", "missing-actual", item, f"row {i}: actual weight empty; dimensional weight is {dim}"))
                computed = dim
            else:
                computed = chargeable(actual, dim)
            if charged is None:
                findings.append(
                    Finding(
                        "warning",
                        "missing-charged",
                        item,
                        f"row {i}: charged weight empty; computed chargeable is {computed} (dim {dim}, CBM {vol})",
                    )
                )
                continue
            delta = abs(charged - computed)
            if delta > tolerance:
                findings.append(
                    Finding(
                        "error",
                        "chargeable-mismatch",
                        item,
                        f"row {i}: charged {charged} != max(actual {actual if actual is not None else '(missing)'}, dim {dim}) "
                        f"(computed {computed}, delta {delta}, CBM {vol})",
                    )
                )
        summary = {
            "rows": rows,
            "divisor": str(divisor),
            "length_unit": length_unit,
            "errors": sum(1 for f in findings if f.level == "error"),
            "warnings": sum(1 for f in findings if f.level == "warning"),
        }
        return findings, summary
