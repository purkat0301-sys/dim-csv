from decimal import Decimal
from pathlib import Path
from dim_csv.check import audit, volumetric

EX = Path(__file__).resolve().parents[1] / "examples"


def test_dhl_worked_example():
    # DHL Global Forwarding public example: two 120x80x50 cm packages, divisor 6000 -> 160 kg.
    v = volumetric(Decimal("120"), Decimal("80"), Decimal("50"), Decimal("2"), Decimal("6000"))
    assert v == Decimal("160")


def test_clean():
    findings, summary = audit(EX / "ship-clean.csv")
    assert findings == []
    assert summary["rows"] == 2


def test_messy():
    findings, _ = audit(EX / "ship.csv")
    codes = {f.code for f in findings}
    assert "chargeable-mismatch" in codes
    assert "missing-charged" in codes
    pallet = [f for f in findings if f.item == "PALLET-A" and f.code == "chargeable-mismatch"][0]
    assert "160" in pallet.message
