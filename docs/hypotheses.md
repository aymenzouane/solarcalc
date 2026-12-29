# Assumptions and default values

Every default value below is an **assumption chosen for this program**. The user sees all of them when the program starts and before each calculation, and can change them. They are not standards. Check them against your own data (equipment datasheets, local solar data, electricity bill).

| Parameter | Default | Status |
| --- | --- | --- |
| Peak sun hours (year / summer / winter) | 5 / 7 / 4 h/day | Assumption for northern Algeria; use local irradiation data |
| Panel peak power | 400 W | Example value; read the panel datasheet |
| Panel surface | 2.0 m² | Example value; read the panel datasheet |
| System efficiency | 0.8 | Assumption (cables, inverter, dust, temperature) |
| Battery | 12 V / 200 Ah | Example value |
| Maximum depth of discharge | 0.5 | Common choice for lead-acid; lithium allows more (datasheet) |
| Battery efficiency | 0.9 (round-trip) | Assumption; split as √0.9 ≈ 0.949 on charge and on discharge. Lead-acid is often lower, lithium higher (datasheet) |
| Inverter margin | 1.25 | Design choice |
| Motor start-up factor | 3 × rated power | Assumption; real values depend on the motor |
| Controller margin | 1.25 | Design choice |
| Cold factor on V_oc | 1.15 | Assumption; compute it from the panel's temperature coefficient and the coldest local temperature |
| Maximum cable voltage drop | 3 % | Design choice |
| Copper resistivity | 0.0175 Ω·mm²/m | Usual value near room temperature |
| Latitude | 36.7° (Algiers) | Change for another site |
| Panel degradation | 0.5 %/year | Assumption; see the manufacturer's warranty |
| Consumption levels | < 3000 Wh low, < 8000 Wh medium | Thresholds chosen for this program |
| Common appliance powers | see `appareils.py` | Order of magnitude; read the rating plate |

## Model simplifications

- **Solar resource:** one average number of peak sun hours per day; no hourly irradiation, temperature or tilt model.
- **Hourly simulation:** sine-shaped sun between 7 h and 19 h; consumption either uniform or "morning + evening" (illustrative weights); battery state of charge at midnight chosen by the user. The battery stops at its reserve (unmet demand is counted) and at 100 % (lost surplus is counted). It is an illustration, not a forecast.
- **Battery charging:** constant current; no absorption/float phases, no temperature or ageing effect on capacity.
- **Panel sizing:** panels are sized on the daily energy balance with the system efficiency only; the extra loss of energy that passes through the battery at night is not added (see `docs/model_review.md`).
- **Inverter surge:** only the largest motor starts at a time.
- **Charge controller:** battery-side current computed at the nominal system voltage (conservative).
- **Cable:** voltage drop only. Current-carrying capacity, installation method, temperature and short-circuit withstand are **not** checked.
- **Economics:** no discounting; surplus energy has no value (no grid export); the user enters all prices.
- **Limits in `config.py`:** they block typing mistakes. They are not engineering limits.
