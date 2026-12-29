# Changelog

## 3.2.1

**Fixed**
- The saved report (`bilan_solaire.txt`) wrote the characters `\n` instead of new lines, so the whole report was on one line.
- The package version (`solarcalc.__version__`) now matches the release (it still said 3.1.0).
- Added a regression test for the report file and one for the version number (104 tests in total).

## 3.2.0

**Hardened**
- Project saving now validates the complete parameter set and every appliance before writing.
- JSON output rejects non-standard NaN/Infinity values.
- Unknown project-file versions are refused rather than silently interpreted.
- Panel sizing now reports a clear error when positive consumption is paired with zero solar hours.
- Empty simulation summaries now raise a clear `ValueError` instead of an indirect indexing error.
- Added five regression tests for these cases.


## 3.1.0

**Fixed**
- Loading a project: the whole configuration is now validated at once, so the order of the lines in the JSON file no longer matters (a 24 V battery with a 24 V system was refused before). Incompatible voltages are reset to the defaults with a warning. Booleans, text and other wrong types are refused.
- Battery bank: the battery efficiency is now one round-trip value, used the same way in sizing, charge time, autonomy and simulation. A battery count that does not make whole series strings is refused.
- Charge time: the start and end charge can be chosen.
- Simulation: the battery no longer goes below its reserve; unmet demand and lost surplus are counted hour by hour, with a daily summary (coverage, minimum charge).
- Interface: no more division by zero when consumption is zero; operating hours are limited to 0–24 h at input; both voltages can be changed together; a calculation error shows a message instead of stopping the program; Ctrl+C closes the program cleanly.

**Added**
- Input validation for every public calculation function, including the economic inputs (`solarcalc/verifications.py`).
- 65 new automated tests (97 in total).
- `docs/model_review.md`: review of every physical model, its units and limitations.

## 3.0.0

- Modular package, parameter review before calculations, economics, advanced tools, tests and documentation.
