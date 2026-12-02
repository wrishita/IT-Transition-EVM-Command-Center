"""Data ingestion, schema validation, and Excel/CSV upload support."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO, Dict, List, Optional, Tuple
import pandas as pd

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

PHASE_ORDER = [
    "Initiation",
    "Design",
    "Build & Integration",
    "UAT",
    "Cutover",
    "Hypercare",
]

REQUIRED_COLUMNS: Dict[str, List[str]] = {
    "schedule": [
        "Task_ID",
        "Phase",
        "Task_Name",
        "Owner_Team",
        "Baseline_Start",
        "Baseline_End",
        "Actual_Start",
        "Forecast_End",
        "Planned_Value_PV",
        "Earned_Value_EV",
        "Actual_Cost_AC",
        "Percent_Complete",
        "Is_Critical_Path",
        "Status",
    ],
    "cutover": [
        "Item_ID",
        "Workstream",
        "Checklist_Item",
        "Owner",
        "Priority",
        "Target_Date",
        "Status",
        "Signoff_Required",
    ],
    "raid": [
        "RAID_ID",
        "Type",
        "Description",
        "Linked_Phase",
        "Severity",
        "Probability",
        "Impact",
        "Owner",
        "Mitigation_Plan",
        "Status",
    ],
    "change_requests": [
        "CR_ID",
        "Title",
        "Requested_By",
        "Linked_Phase",
        "Cost_Impact_USD",
        "Schedule_Impact_Days",
        "Status",
        "Risk_Level",
        "Description",
    ],
}


def _coerce_bool(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes", "y"])
    )


def validate_columns(df: pd.DataFrame, dataset_key: str) -> Tuple[bool, List[str]]:
    """Verify that a DataFrame contains all required columns for a given dataset."""
    expected = REQUIRED_COLUMNS[dataset_key]
    missing = [col for col in expected if col not in df.columns]
    return (len(missing) == 0, missing)


def normalize_schedule_df(df: pd.DataFrame) -> pd.DataFrame:
    """Clean types, dates, booleans, and numeric columns for schedule/EVM data."""
    out = df.copy()
    for date_col in ["Baseline_Start", "Baseline_End", "Actual_Start", "Forecast_End"]:
        out[date_col] = pd.to_datetime(out[date_col], errors="coerce")

    for num_col in ["Planned_Value_PV", "Earned_Value_EV", "Actual_Cost_AC", "Percent_Complete"]:
        out[num_col] = pd.to_numeric(out[num_col], errors="coerce").fillna(0.0)

    if "Budget_BAC" in out.columns:
        out["Budget_BAC"] = pd.to_numeric(out["Budget_BAC"], errors="coerce").fillna(0.0)
    else:
        # Infer task BAC cleanly if an uploaded 14-column CSV omits Budget_BAC
        def _infer_bac(row: pd.Series) -> float:
            pct = float(row["Percent_Complete"])
            ev = float(row["Earned_Value_EV"])
            pv = float(row["Planned_Value_PV"])
            if pct > 0 and ev > 0:
                return max(pv, round(ev / (pct / 100.0), 2))
            return pv

        out["Budget_BAC"] = out.apply(_infer_bac, axis=1)

    out["Is_Critical_Path"] = _coerce_bool(out["Is_Critical_Path"])
    out["Phase"] = out["Phase"].astype(str).str.strip()
    out["Status"] = out["Status"].astype(str).str.strip()
    return out


def normalize_cutover_df(df: pd.DataFrame) -> pd.DataFrame:
    """Clean types and booleans for cutover readiness checklist."""
    out = df.copy()
    out["Target_Date"] = pd.to_datetime(out["Target_Date"], errors="coerce")
    out["Signoff_Required"] = _coerce_bool(out["Signoff_Required"])
    for col in ["Workstream", "Priority", "Status"]:
        out[col] = out[col].astype(str).str.strip()
    return out


def normalize_raid_df(df: pd.DataFrame) -> pd.DataFrame:
    """Clean numeric severity/probability/impact fields for RAID log."""
    out = df.copy()
    out["Probability"] = pd.to_numeric(out["Probability"], errors="coerce").fillna(1).clip(1, 5).astype(int)
    out["Impact"] = pd.to_numeric(out["Impact"], errors="coerce").fillna(1).clip(1, 5).astype(int)
    out["Risk_Score"] = out["Probability"] * out["Impact"]
    for col in ["Type", "Severity", "Status", "Linked_Phase"]:
        out[col] = out[col].astype(str).str.strip()
    return out


def normalize_cr_df(df: pd.DataFrame) -> pd.DataFrame:
    """Clean numeric impacts and statuses for Change Requests."""
    out = df.copy()
    out["Cost_Impact_USD"] = pd.to_numeric(out["Cost_Impact_USD"], errors="coerce").fillna(0.0)
    out["Schedule_Impact_Days"] = pd.to_numeric(out["Schedule_Impact_Days"], errors="coerce").fillna(0).astype(int)
    for col in ["Status", "Risk_Level", "Linked_Phase"]:
        out[col] = out[col].astype(str).str.strip()
    return out


def load_default_datasets(data_dir: Optional[Path] = None) -> Dict[str, pd.DataFrame]:
    """Load and normalize the four default CSV datasets from disk."""
    base = data_dir or DEFAULT_DATA_DIR
    schedule_df = normalize_schedule_df(pd.read_csv(base / "project_schedule_evm.csv"))
    cutover_df = normalize_cutover_df(pd.read_csv(base / "cutover_checklist.csv"))
    raid_df = normalize_raid_df(pd.read_csv(base / "raid_log.csv"))
    cr_df = normalize_cr_df(pd.read_csv(base / "change_requests.csv"))
    return {
        "schedule": schedule_df,
        "cutover": cutover_df,
        "raid": raid_df,
        "change_requests": cr_df,
    }


def load_uploaded_excel(file_obj: BinaryIO) -> Tuple[Optional[Dict[str, pd.DataFrame]], List[str]]:
    """Parse a multi-tab Excel workbook matching the master template schema."""
    errors: List[str] = []
    sheet_map = {
        "schedule": ["Schedule_EVM", "project_schedule_evm", "Schedule"],
        "cutover": ["Cutover_Checklist", "cutover_checklist", "Cutover"],
        "raid": ["RAID_Log", "raid_log", "RAID"],
        "change_requests": ["Change_Requests", "change_requests", "CRs"],
    }
    try:
        xl = pd.ExcelFile(file_obj, engine="openpyxl")
    except Exception as exc:
        return None, [f"Unable to read Excel workbook: {exc}"]

    parsed: Dict[str, pd.DataFrame] = {}
    for key, candidates in sheet_map.items():
        matched = next((name for name in candidates if name in xl.sheet_names), None)
        if not matched:
            errors.append(f"Missing worksheet for '{key}' (expected one of: {', '.join(candidates)}).")
            continue
        df = xl.parse(matched)
        ok, missing = validate_columns(df, key)
        if not ok:
            errors.append(f"Sheet '{matched}' missing required columns: {', '.join(missing)}")
            continue
        parsed[key] = df

    if errors:
        return None, errors

    return {
        "schedule": normalize_schedule_df(parsed["schedule"]),
        "cutover": normalize_cutover_df(parsed["cutover"]),
        "raid": normalize_raid_df(parsed["raid"]),
        "change_requests": normalize_cr_df(parsed["change_requests"]),
    }, []


def load_uploaded_csv(file_obj: BinaryIO, dataset_key: str) -> Tuple[Optional[pd.DataFrame], List[str]]:
    """Parse and validate a single uploaded CSV file for one dataset."""
    try:
        df = pd.read_csv(file_obj)
    except Exception as exc:
        return None, [f"Unable to read CSV: {exc}"]

    ok, missing = validate_columns(df, dataset_key)
    if not ok:
        return None, [f"Uploaded CSV for '{dataset_key}' missing required columns: {', '.join(missing)}"]

    normalizers = {
        "schedule": normalize_schedule_df,
        "cutover": normalize_cutover_df,
        "raid": normalize_raid_df,
        "change_requests": normalize_cr_df,
    }
    return normalizers[dataset_key](df), []
