# 4 · Measurements

| What | Stored as | Shown as |
|---|---|---|
| Space length / width / height | decimal **feet** on the model space (`L`, `W`, `H`) | `12′6″ × 10′` (feet-inches), and in metres in the design book (`3.81 × 3.05 m`) |
| Product size | millimetres (`w`, `d`, `h`) when known | `W × D × H mm`, with feet-inches as a hint where useful |
| Area | computed `L × W` in sq ft | rounded to a whole number; in the book also in m² to one decimal |

## Rules

- **Feet-inches formatting.** Round to the nearest inch: `i = round(feet × 12)` gives `i // 12` feet and `i % 12` inches. Drop the inch part when it is zero (`10′`). Use the prime characters `′` and `″`, not quotes. A missing or non-numeric value shows nothing; never show `0′`.
- **Metres.** `feet × 0.3048`, two decimals.
- **The fit check:** a product "fits" a space when its footprint is smaller than the space less a circulation margin. The consumer site should keep the same rule so families don't heart something that cannot fit.
- **Frozen sizes.** A version stores the sizes used at Confirm time. A book built later always shows the frozen sizes.

## Example

```
L = 12.5, W = 10.0
→ 12′6″ × 10′   ·   3.81 × 3.05 m   ·   125 sq ft (11.6 m²)
```
