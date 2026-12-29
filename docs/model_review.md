# Review of the physical models (v3.1)

Each model was checked for its equation, its units and its limits. "Checked" means the
equation is the standard pre-sizing formula and the code computes it in consistent units;
the automated tests cover each line of the table.

| Model | Equation | Units | Result of the review | Limitation kept |
| --- | --- | --- | --- | --- |
| Consumption | E = P × h × n | W × h = Wh | Checked | Real appliances cycle (fridge): enter the real running hours |
| Panel energy | E = P_peak × H_sun × η | W × h = Wh | Checked. H_sun = peak sun hours at 1000 W/m² | One daily average; no temperature, tilt or hourly model |
| Number of panels | N = ⌈E / E_panel⌉ | Wh / Wh | Checked | Battery losses on energy used at night are not added: slightly optimistic for night-heavy loads |
| Panel efficiency | P / (1000 × A) | W / (W/m² × m²) | Checked (STC irradiance) | — |
| Battery capacity | E_out / (DoD × η_d) | Wh | **Corrected**: η_bat is now defined as round-trip and used as √η on each side, the same way in sizing, charge time, autonomy and simulation (v3 used it differently in each) | No temperature or ageing derating |
| Series / parallel | n_s = V_sys / V_bat, n_p rounded up | V / V | **Corrected**: incompatible voltages and battery counts that are not whole strings are refused | — |
| Charge time | E × ΔSoC / η_c / (I × V_sys) | Wh / (A × V) = h | **Corrected**: start and end charge can be chosen; charge efficiency applied once | Constant current only |
| Simulation | hourly energy balance | Wh | **Corrected**: the battery stops at the reserve, unmet demand and lost surplus are counted; energy balance verified by tests | Illustrative sun and load profiles |
| Inverter | P_tot × margin; surge = P_tot + (k − 1) × P_motor | W | Checked | One motor starting at a time |
| Controller (battery side) | N × P / V_sys × margin | W / V = A | Checked; nominal voltage is conservative | — |
| PV string | n ≤ ⌊V_max / (V_oc × k_cold)⌋, I = strings × I_sc | V, A | Checked | MPPT minimum voltage not checked |
| Cable | S = ρ 2L I / ΔU | Ω·mm²/m × m × A / V = mm² | Checked (ρ copper ≈ 0.0175 at 20–25 °C) | Voltage drop only; ampacity and temperature not checked |
| Economics | cash flow year by year, U = min(E, consumption) | DA, kWh | Checked; inputs now validated | No discounting, no grid export |
| CO₂ | E × factor | kWh × kg/kWh = kg | Checked | Grid factor entered by the user |
| Orientation | tilt ≈ \|latitude\| (± 15° by season) | ° | Rule of thumb | Not an optimisation |
