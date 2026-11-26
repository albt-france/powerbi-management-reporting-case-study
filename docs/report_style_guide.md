# Report style guide (management reporting pack)

Goal: every page reads the same way, so a manager finds the answer in the same place on every page.
Implemented in `powerbi/theme.json` and in `powerbi/ManagementReporting.Report`.

## 1. Page grid (1280 x 720, fit to page)
| Zone | Position (x, y, w, h) | Content |
|---|---|---|
| Title | 20, 8, 1000, 40 | The **conclusion** in one sentence, with the number (not "Sales overview") |
| Subtitle | 20, 46, 1000, 30 | Period, unit, scope and definition choices (e.g. "same days", "budget = B0") |
| Data tag | 1030, 12, 230, 34 | PUBLIC DATA / PUBLIC SAMPLE DATA (synthetic) / SIMULATED |
| KPI row | y = 84, h = 96 | 2 to 4 cards, same width, 12 px gaps |
| Visual area | y = 192 to 680 | 2 visuals (half / half) or 1 table + 1 chart (60 / 40) |
| Footer | 20, 688, 1240, 26 | Sources · independence sentence |

## 2. Page order
1 Executive summary · 2 Sales & margin · 3 Stores · 4 Budget vs actual · 5 FX impact · 6 Data quality & definitions.
Detail pages come after the summary; the definitions page is always last.

## 3. KPI cards
- One measure per card, label = what it is and when ("Net sales 2025"), no category label under the value.
- Value font 24 pt, black; no conditional colour on the value itself (colour is used in charts, with a legend).
- Growth and variance always signed: `+0.0%;-0.0%;0.0%`.

## 4. Colours (`theme.json`)
| Use | Colour |
|---|---|
| Main series (current year, actual) | Blue `#2A78D6` |
| Comparison (prior year, budget) | Grey `#A3A19A` |
| Negative / alert | Red `#D03B3B` (only with a text label) |
| Page background | `#F4F4F2`, white cards |
One meaning per colour across all pages. Never more than 3 colours in one visual.

## 5. Number formats
| Quantity | Format | Example |
|---|---|---|
| Amounts USD | `$#,0` (cards use display units) | $297,950,390 / $298.0M |
| Amounts EUR | `€#,0` | €264,706,182 |
| Ratios | `0.0%` (margins `0.00%` when the change is under 1 pt) | 45.11% |
| Growth, variance | `+0.0%;-0.0%;0.0%` | +4.7% |
| Counts | `#,0` | 56 |

## 6. Titles and tooltips
- Visual titles say what is measured and the unit; the page title carries the conclusion.
- Scope exceptions appear where the number is read: e.g. `Store[Scope Note]` explains why a closed store has no alert.

## 7. Accessibility
- Contrast: text `#0B0B0B` / `#52514E` on white or `#F4F4F2` (ratio above 4.5:1).
- Alt text on every chart (`visualContainerObjects.general.altText`).
- Tab order follows reading order (top to bottom, left to right): set from the visual position.
- Never colour alone: labels or legends name each series.

## 8. Measures
- Explicit measures only, in `_Measures`, display folders `1 Sales` … `8 Quality`, with a description and a format string.
- Implicit measures are discouraged at model level (`discourageImplicitMeasures`).
