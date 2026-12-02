# Data Schemas

The default dataset lives in [`data/`](../data/) as four CSVs and a combined Excel workbook ([`IT_Transition_Master_Data.xlsx`](../data/IT_Transition_Master_Data.xlsx)). Any custom files uploaded in the sidebar need to keep these column names.

## `project_schedule_evm.csv` (`Schedule_EVM` tab)

30 WBS tasks across six phases (`Initiation`, `Design`, `Build & Integration`, `UAT`, `Cutover`, `Hypercare`).

| Column | Type | Required | Notes |
| :--- | :--- | :---: | :--- |
| `Task_ID` | string | Yes | Unique WBS ID (e.g. `WBS-1.1`) |
| `Phase` | string | Yes | One of the 6 phase names above |
| `Task_Name` | string | Yes | Task label |
| `Owner_Team` | string | Yes | `IT`, `QA`, `Security`, `Business`, or `Vendor` |
| `Baseline_Start` | date (`YYYY-MM-DD`) | Yes | Planned start |
| `Baseline_End` | date (`YYYY-MM-DD`) | Yes | Planned finish |
| `Actual_Start` | date (`YYYY-MM-DD`) | Yes | Actual start (blank if not started) |
| `Forecast_End` | date (`YYYY-MM-DD`) | Yes | Current expected finish |
| `Budget_BAC` | float | No | Total task budget. Inferred from `EV` / `% Complete` or `PV` if omitted |
| `Planned_Value_PV` | float | Yes | Budgeted cost scheduled up to the reporting date |
| `Earned_Value_EV` | float | Yes | Budgeted value of completed work |
| `Actual_Cost_AC` | float | Yes | Spend recorded so far |
| `Percent_Complete` | float (`0–100`) | Yes | Completion percentage |
| `Is_Critical_Path` | bool | Yes | `True` if task delay pushes Go-Live |
| `Status` | string | Yes | `Completed`, `In Progress`, `Delayed`, `At Risk`, `Not Started` |

Default baseline totals (as of Month 4 / UAT): `BAC = $1,200,000`, `PV = $820,000`, `EV = $746,000`, `AC = $796,000` (`SPI = 0.910`, `CPI = 0.937`, `+14 days` on critical path).

## `cutover_checklist.csv` (`Cutover_Checklist` tab)

22 pre-Go-Live readiness items across `Infrastructure`, `Data Migration`, `Security & Compliance`, `QA/UAT`, and `Business Sign-off`.

| Column | Type | Required | Notes |
| :--- | :--- | :---: | :--- |
| `Item_ID` | string | Yes | e.g. `CHK-01` |
| `Workstream` | string | Yes | Readiness stream name |
| `Checklist_Item` | string | Yes | Deliverable or sign-off check |
| `Owner` | string | Yes | Assigned owner |
| `Priority` | string | Yes | `P1-Blocker` (weight 3), `P2-High` (2), `P3-Medium` (1) |
| `Target_Date` | date (`YYYY-MM-DD`) | Yes | Due date before cutover |
| `Status` | string | Yes | `Completed`, `In Progress`, `Blocked`, `Pending` |
| `Signoff_Required` | bool | Yes | Whether formal sign-off is needed |

## `raid_log.csv` (`RAID_Log` tab)

18 Risks, Assumptions, Issues, and Dependencies.

| Column | Type | Required | Notes |
| :--- | :--- | :---: | :--- |
| `RAID_ID` | string | Yes | e.g. `RAID-01` |
| `Type` | string | Yes | `Risk`, `Assumption`, `Issue`, `Dependency` |
| `Description` | string | Yes | Summary of the item |
| `Linked_Phase` | string | Yes | Related project phase |
| `Severity` | string | Yes | `Critical`, `High`, `Medium`, `Low` |
| `Probability` | int (`1–5`) | Yes | Likelihood rating |
| `Impact` | int (`1–5`) | Yes | Impact rating |
| `Owner` | string | Yes | Responsible lead |
| `Mitigation_Plan` | string | Yes | Next action / workaround |
| `Status` | string | Yes | `Open`, `Mitigated`, `Escalated` |

## `change_requests.csv` (`Change_Requests` tab)

7 scope/schedule Change Requests for the CCB simulator.

| Column | Type | Required | Notes |
| :--- | :--- | :---: | :--- |
| `CR_ID` | string | Yes | e.g. `CR-101` |
| `Title` | string | Yes | Short CR title |
| `Requested_By` | string | Yes | Requesting stakeholder |
| `Linked_Phase` | string | Yes | Impacted phase |
| `Cost_Impact_USD` | float | Yes | Net cost delta (`+` add, `-` savings) |
| `Schedule_Impact_Days` | int | Yes | Net Go-Live delta (`+` slip, `-` compression) |
| `Status` | string | Yes | `Pending CCB`, `Approved`, `Rejected` |
| `Risk_Level` | string | Yes | `Critical`, `High`, `Medium`, `Low` |
| `Description` | string | Yes | Justification and scope note |
