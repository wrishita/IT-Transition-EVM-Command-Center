# Calculation Notes & Design

The calculation logic lives in `src/` so it can be unit-tested independently of Streamlit.

```text
CSV / Excel upload ─► src/data_loader.py
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
  src/evm_engine.py  src/readiness_engine.py  src/simulator.py
         │                 │                 │
         └─────────────────┴─────────────────┘
                           ▼
                   app.py (Plotly UI)
                           ▼
                src/report_exporter.py
```

## EVM Formulas (`src/evm_engine.py`)

All ratios run through `safe_divide()` to avoid zero-division errors on future phases where `PV` or `AC` is `0`:

- `SV = EV - PV`, `CV = EV - AC`
- `SPI = EV / PV`, `CPI = EV / AC`
- `EAC = BAC / CPI` (typical run-rate forecast; also computes atypical `AC + (BAC - EV)` and composite `AC + (BAC - EV) / (CPI * SPI)`)
- `ETC = EAC - AC`, `VAC = BAC - EAC`
- `TCPI (to BAC) = (BAC - EV) / (BAC - AC)`

RAG thresholds for `SPI` and `CPI`:
- **Green:** `>= 0.95`
- **Amber:** `0.90` to `< 0.95`
- **Red:** `< 0.90`

## Go / No-Go Gate Logic (`src/readiness_engine.py`)

Checklist items are weighted by priority (`P1-Blocker = 3`, `P2-High = 2`, `P3-Medium = 1`):

$$\text{Readiness \%} = \frac{\sum \text{Completed Item Weights}}{\sum \text{All Item Weights}} \times 100$$

Gate rules:
- **NO-GO:** Any open `P1-Blocker`, any item marked `Blocked`, or readiness `< 75%`
- **CONDITIONAL GO:** Zero open `P1-Blockers` and `Blocked` items, readiness `75% – 89.9%`
- **GO:** Zero open `P1-Blockers` and `Blocked` items, readiness `>= 90%`

## Change-Request Simulator (`src/simulator.py`)

When pending or custom CRs are toggled in Tab 3:
- `Revised BAC = Baseline BAC + sum(Cost_Impact_USD)`
- `Simulated CPI = EV / (AC + sum(Cost_Impact_USD))`
- `Simulated SPI = EV / (PV + sum(Schedule_Impact_Days) * (BAC / Baseline_Duration_Days))` — negative days (like `CR-104` at `-3` days) model schedule crashing and improve `SPI`
- `Revised EAC = AC + (Revised BAC - EV) / Baseline CPI`
- `Revised Go-Live = Forecast Go-Live + sum(Schedule_Impact_Days)`
