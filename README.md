# IT Transition & EVM Command Center

A Streamlit dashboard for tracking **Earned Value Management (EVM)**, **Go-Live cutover readiness**, **RAID logs**, and **Change Request (CR) impacts** in one place instead of across separate spreadsheets.

Built with Python, Pandas, Plotly, and Streamlit using a sample 6-month CRM/ERP migration dataset (`$1.2M` budget, currently at Month 4 / UAT with an API integration bottleneck pushing `SPI` to `0.910` and `CPI` to `0.937`).

---

## What's Inside

1. **Executive Overview & EVM** — `BAC`/`EAC`, `SPI`, `CPI`, Go-Live variance, and Readiness KPI cards; cumulative S-Curve with projected `EAC` trendline; phase-by-phase `PV`/`EV`/`AC` chart; filterable WBS Gantt chart.
2. **Cutover Readiness & Go/No-Go** — Automated `GO` / `CONDITIONAL GO` / `NO-GO` gate banner, workstream progress bars, and an editable checklist table where changing any item's status recalculates the gate live.
3. **RAID Log & CR Simulator** — 5×5 Probability × Impact heatmap, filterable RAID table, and a what-if Change Request simulator (plus custom hypothetical CR inputs) showing Before vs. After `BAC`, `EAC`, `SPI`, `CPI`, and Go-Live dates.
4. **Governance & Reports** — Embedded Mermaid workflow ([`assets/governance_workflow.mmd`](assets/governance_workflow.mmd)) for CCB approvals and cutover rollback, plus 1-click `.xlsx` / `.csv` status report exports and sidebar upload support for your own spreadsheets.

---

## Project Layout

```text
it-transition-evm-command-center/
├── app.py                      # Streamlit app (4 tabs + sidebar upload/reset)
├── requirements.txt
├── .streamlit/config.toml
├── data/
│   ├── project_schedule_evm.csv
│   ├── cutover_checklist.csv
│   ├── raid_log.csv
│   ├── change_requests.csv
│   └── IT_Transition_Master_Data.xlsx
├── src/
│   ├── data_loader.py          # CSV/Excel validation and normalization
│   ├── evm_engine.py           # PMI EVM calculations & S-curve builder
│   ├── readiness_engine.py     # Weighted Go/No-Go gate scoring
│   ├── simulator.py            # CR what-if recalculation
│   └── report_exporter.py      # Excel/CSV executive report generator
├── docs/
│   ├── schemas.md              # Column specs for all 4 datasets
│   └── methodology.md          # EVM formulas, gate rules & simulator math
├── scripts/
│   └── generate_data.py        # Rebuilds the sample CSVs and .xlsx workbook
├── tests/
│   └── test_evm.py             # Pytest suite for formulas, gates & exports
└── assets/
    └── governance_workflow.mmd # CCB & cutover rollback diagram
```

For column definitions and formula details, see [`docs/schemas.md`](docs/schemas.md) and [`docs/methodology.md`](docs/methodology.md).

---

## Governance Flow

```mermaid
flowchart TD
    Start(["CR Raised or Cutover Gate Reached"]) --> Track{"Governance Track?"}
    Track -->|"Scope / Cost / Schedule CR"| CRIntake["Log CR & Run EVM Delta"]
    CRIntake --> Threshold{"Cost >= $25k or >= 5d?"}
    Threshold -->|"No"| PMReview["PMO & Tech Lead Review"]
    Threshold -->|"Yes"| CCBReview["Change Control Board (CCB)"]
    PMReview --> Decision{"Approved?"}
    CCBReview --> Decision
    Decision -->|"No"| RejectCR["Reject & Log Rationale"]
    Decision -->|"Yes"| BaselineUpdate["Update BAC/PV & Go-Live Forecast"]

    Track -->|"Cutover Readiness Gate"| GateCheck["Run Readiness Check"]
    GateCheck -->|"NO-GO (Open P1)"| HoldCutover["Hold Cutover & Escalate"]
    GateCheck -->|"CONDITIONAL GO (75-89%)"| ExecWaiver["Sponsor Waiver Required"]
    GateCheck -->|"GO (>= 90%, 0 P1s)"| ExecuteCutover["Run Cutover Runbook"]
    ExecWaiver -->|"Granted"| ExecuteCutover
    ExecWaiver -->|"Denied"| HoldCutover
    ExecuteCutover --> SmokeTest{"Smoke Test & GL Tie-Out?"}
    SmokeTest -->|"Pass"| Hypercare["Enter Hypercare"]
    SmokeTest -->|"Fail"| Rollback["Trigger Rollback & Restore Snapshot"]
```

---

## Run Locally

```bash
pip install -r requirements.txt
python -m pytest -v
python -m streamlit run app.py
```

To regenerate the sample CSVs and `IT_Transition_Master_Data.xlsx`:
```bash
python scripts/generate_data.py
```

## Deploy to Streamlit Community Cloud

1. Push this folder to GitHub.
2. Open [share.streamlit.io](https://share.streamlit.io), pick the repo/branch, and set the main file path to `app.py`.
3. Click **Deploy**.
