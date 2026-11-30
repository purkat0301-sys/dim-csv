# How dim-csv was checked

The dimensional-weight formula is ordinary arithmetic, recomputed with `Decimal`.

- The public DHL Global Forwarding worked example (two packages of 120 x 80 x 50 cm, divisor 6,000) produces 160 kg. A unit test requires that exact result.
- `examples/ship-clean.csv` has that pallet (actual 100, charged 160) and a denser box whose actual weight is above its dimensional weight. CI requires a clean report.
- `examples/ship.csv` charges the pallet at the actual 100 kg instead of 160, and leaves one charged-weight cell empty (a warning). CI diffs the full output.
- Chargeable weight is `max(actual, dimensional)`. CBM is reported in the mismatch message as a fact, not as a second billed figure.

This is not a test against a live carrier tariff. Divisors vary by carrier and contract; the default is the IATA air figure of 6,000 cm3/kg.
