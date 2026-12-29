# Equations used in SolarCalc

Units: W (power), Wh / kWh (energy), V, A, Ah, m, mm², DA.

## 1. Consumption

- Energy of one appliance (Wh/day) = P × hours × quantity
- Daily consumption E_day = Σ energies of all appliances
- Simultaneous power P_tot = Σ (P × quantity)

## 2. Solar panels

- Energy of one panel per day: E_panel = P_peak × H_sun × η_system
- Number of panels: N_panels = ⌈ E_day / E_panel ⌉
- With shading s and clouds c (in %): E = N × E_panel × (1 − s/100) × (1 − c/100)
- Panel efficiency (%) = P_peak / (1000 W/m² × A_panel) × 100
- Production in year n (kWh): E_n = E_1 × (1 − d/100)^(n−1), d = annual degradation (%)

## 3. Battery bank

Battery efficiency convention: η_bat is the **round-trip** efficiency (energy out / energy in).
It is split evenly between charging and discharging: η_c = η_d = √η_bat.

- Energy to deliver: E_out = E_day × days
- Nominal capacity needed: E_nom = E_out / (DoD × η_d)
- Batteries in series: n_s = V_system / V_battery (V_system must be a multiple of V_battery)
- Parallel strings: n_p = ⌈ E_nom / (n_s × V_battery × C_battery) ⌉
- Total batteries = n_s × n_p; any battery count used later must be a multiple of n_s
- Usable energy (from 100 % down to the reserve) = N × V_battery × C_battery × DoD × η_d
- Reserve = 1 − DoD (the battery never goes below it)
- Charge time from a to b (%): t = N × V_battery × C × (b − a)/100 / η_c / (I_charge × V_system)
  (constant current; the real absorption phase at the end is slower)
- Autonomy (h) = usable energy / load power

## 4. Inverter

- Continuous power ≥ P_tot × margin
- Surge power ≥ P_tot + (k_start − 1) × P_largest motor (one motor starting at a time)

## 5. Charge controller

- Battery-side current: I = N_panels × P_peak / V_system × margin (nominal voltage: conservative)
- PV input: panels in series ≤ ⌊ V_max,controller / (V_oc × k_cold) ⌋,
  strings = ⌈ N / n_series ⌉, input current = strings × I_sc ≤ I_max,controller

## 6. Cable (copper, DC)

- Minimum section: S = ρ × 2L × I / ΔU_max, with ρ = 0.0175 Ω·mm²/m and ΔU_max = V × (max drop %)/100
- The next standard section is chosen (1.5 … 120 mm²); above 120 mm² the program warns instead of choosing
- Real voltage drop: ΔU = ρ × 2L × I / S

## 7. Economics (year by year, no discounting)

- Solar energy used in year n: U_n = min(E_n, consumption per year)
- Saving in year n = U_n × price × (1 + i/100)^(n−1), i = yearly price increase (%)
- Cash flow = −initial cost + Σ (saving − maintenance − battery replacement)
- Payback year = first year where the cumulative cash flow ≥ 0
- LCOE = total cost / total solar energy used
- CO₂ avoided = total solar energy used × grid factor (entered by the user)

## 8. Orientation (rule of thumb)

- Facing the equator (south in the northern hemisphere)
- Year-round tilt ≈ |latitude|; winter ≈ |latitude| + 15°; summer ≈ |latitude| − 15°

## 9. Hourly battery simulation (illustration)

- Sun weight of hour h (7 ≤ h < 19): w_h = sin(π (h − 7 + 0.5) / 12); production_h = E_prod × w_h / Σw
- Consumption_h = E_day × profile weight_h / Σ weights
- Surplus (production > consumption): stored = min(surplus × η_c, free capacity); the rest is **lost**
- Deficit: delivered = min(deficit, (stock − reserve) × η_d); the rest is **unmet demand**
- Energy balance checked by the tests: stock_end = stock_start + Σ stored − Σ delivered / η_d
- Coverage (%) = (consumption − unmet) / consumption × 100
