# SolarCalc

![version](https://img.shields.io/badge/version-3.2.1-blue) ![python](https://img.shields.io/badge/python-3.9%2B-blue) ![tests](https://img.shields.io/badge/tests-104%20passed-brightgreen) ![licence](https://img.shields.io/badge/licence-MIT-green)

**Preliminary design tool for residential solar photovoltaic installations**, written in Python.

SolarCalc estimates a household's electricity demand, then sizes the solar panels, battery bank, inverter, charge controller and cables, and analyses the economics of the installation. It is a personal engineering project by Aymen Zouane (Master 1 Énergétique, USTHB, Algiers).

> ⚠️ SolarCalc gives a **preliminary sizing estimate**, not a verified electrical installation design. Every result depends on the assumptions listed in [`docs/hypotheses.md`](docs/hypotheses.md). A real installation must be checked against manufacturer datasheets and the applicable electrical standards.

The user interface is in French.

## Features

**Main menu**

- Add appliances by hand or from a list of common appliances (power, hours per day, quantity, motor or not)
- Show, modify and delete appliances
- **See and modify every calculation parameter** at start-up and before each calculation
- Solar balance: daily and monthly consumption, number of panels and roof surface, inverter (continuous and start-up surge power), charge controller current, battery bank (series/parallel arrangement), equipment cost
- Summer / average / winter comparison
- Economics over 1–40 years: panel degradation, electricity price increase, maintenance, battery replacement, payback year, net gain, LCOE, CO₂ avoided
- Save and load a whole project (appliances + parameters) as JSON

**Advanced tools (13)**

Peak demand · cost per appliance · panel efficiency · battery charge time and autonomy · PV string configuration checked against the charge controller input limits · cable cross-section and voltage drop · panel orientation and tilt · roof capacity · surplus/deficit with shading and clouds · backup generator · configuration check · consumption chart · hour-by-hour battery simulation

## Installation

Python 3.9 or newer. No external package is needed to run the program.

```bash
git clone https://github.com/aymenzouane/solarcalc.git
cd solarcalc
python main.py
```

To run the automated tests:

```bash
pip install -r requirements.txt
python -m pytest
```

## Usage

1. Run `python main.py`. The program first shows every calculation parameter: keep them or change them.
2. Add your appliances (option 1, or option 2 for a list of common appliances).
3. Run the solar balance (option 7): choose the days of autonomy and, if you know them, the prices.
4. Use the other options: summer/winter comparison (8), profitability (9), advanced tools (12).
5. Save your project (10) and load it later (11). A ready-made project: copy `examples/exemple_maison.json` to `projet_solaire.json`, then choose option 11.

Wrong input never stops the program: it shows the error and asks again. Ctrl+C quits.

## Example

For a fridge (150 W, 10 h/day) and an air conditioner (1200 W, 6 h/day), with the default parameters and one day of autonomy:

```
Consommation : 8700 Wh/jour = 8.7 kWh/jour, 261.0 kWh/mois
Panneaux de 400 W : 6 (surface ≈ 12.0 m²)
Onduleur : au moins 1688 W en continu et 3750 W en pointe (démarrage moteur)
Régulateur : au moins 250 A côté batterie sous 12 V
Batteries 12 V / 200 Ah : 8 = 8 branche(s) de 1 en série (12 V)
Énergie utilisable : 9107 Wh pour 8700 Wh demandés
```

At 12 V the controller current is very high: the configuration check advises moving to 24 or 48 V. A ready-made project is in [`examples/exemple_maison.json`](examples/exemple_maison.json).

## Method

The equations are in [`docs/equations.md`](docs/equations.md) and each model is reviewed in [`docs/model_review.md`](docs/model_review.md). In short:

- Panel energy per day = P_peak × peak sun hours × system efficiency
- Batteries: E = consumption × days / (depth of discharge × √round-trip efficiency), series = V_system / V_battery, parallel strings rounded up
- Hourly simulation: the battery stops at its reserve; unmet demand and lost surplus are counted
- Cable: S = ρ × 2L × I / ΔU (voltage drop only)
- Economics: year-by-year cash flow; only the solar energy actually consumed is counted as savings

## Project structure

```
solarcalc/
├── main.py                 # start the program
├── solarcalc/
│   ├── config.py           # parameters, limits, constants
│   ├── appareils.py        # appliances and consumption
│   ├── production.py       # solar production, seasons, roof, orientation
│   ├── batteries.py        # battery bank, charge time, autonomy
│   ├── electrique.py       # inverter, controller, PV strings, cables
│   ├── economie.py         # cost, payback, LCOE, CO2
│   ├── simulation.py       # hourly battery simulation
│   ├── fichiers.py         # JSON project files (whole configuration validated)
│   ├── verifications.py    # shared input checks
│   └── cli.py              # menus, input and display
├── tests/test_calculs.py   # 104 automated tests (pytest)
├── docs/
│   ├── equations.md
│   ├── hypotheses.md
│   └── model_review.md
└── examples/exemple_maison.json
CHANGELOG.md                # what changed in each version
```

All calculations are pure functions (no `input()` or `print()`), so they can be tested and reused. All user interaction is in `cli.py`.

## Limitations

- Peak sun hours are a single daily average per season, not hourly irradiation data.
- The cable calculation checks voltage drop only, not current-carrying capacity or temperature.
- The inverter surge estimate assumes only one motor starts at a time.
- The economics do not discount future cash flows and do not count surplus energy sold to the grid.
- The hourly simulation is an illustration (sine-shaped sun, fixed consumption profile), not a forecast.
- Battery charging is modelled at constant current, without temperature or ageing effects.
- Panels are sized on the daily energy balance; battery losses on energy used at night are not added.

## Changes

See [`CHANGELOG.md`](CHANGELOG.md). Current version: **3.2.1**.

## Author

**Aymen ZOUANE** — Master 1 Énergétique, USTHB (Algiers) · GitHub: [@aymenzouane](https://github.com/aymenzouane)

I designed and developed this project myself, starting from my own earlier version.
## Licence

MIT — see [`LICENSE`](LICENSE).
