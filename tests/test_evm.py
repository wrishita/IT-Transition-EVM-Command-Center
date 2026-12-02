"""Unit tests verifying PMI EVM math, zero-division safety, readiness rules, CR simulator, and I/O."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import sys
import pandas as pd
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.data_loader import load_default_datasets, load_uploaded_excel, normalize_schedule_df
from src.evm_engine import (
    build_s_curve_series,
    classify_index_rag,
    compute_evm_metrics,
    compute_phase_metrics,
    safe_divide,
)
from src.readiness_engine import evaluate_cutover_readiness
from src.report_exporter import export_executive_csv, export_executive_excel
from src.simulator import simulate_change_requests


def test_pmi_evm_formulas_exact() -> None:
    df = normalize_schedule_df(
        pd.DataFrame(
            [
                {
                    "Task_ID": "T-1",
                    "Phase": "Build & Integration",
                    "Task_Name": "Core Build",
                    "Owner_Team": "IT",
                    "Baseline_Start": "2026-08-01",
                    "Baseline_End": "2026-08-31",
                    "Actual_Start": "2026-08-01",
                    "Forecast_End": "2026-09-05",
                    "Budget_BAC": 100000.0,
                    "Planned_Value_PV": 80000.0,
                    "Earned_Value_EV": 60000.0,
                    "Actual_Cost_AC": 75000.0,
                    "Percent_Complete": 60.0,
                    "Is_Critical_Path": True,
                    "Status": "In Progress",
                },
                {
                    "Task_ID": "T-2",
                    "Phase": "Cutover",
                    "Task_Name": "Go-Live",
                    "Owner_Team": "Business",
                    "Baseline_Start": "2026-09-01",
                    "Baseline_End": "2026-09-15",
                    "Actual_Start": "",
                    "Forecast_End": "2026-09-20",
                    "Budget_BAC": 20000.0,
                    "Planned_Value_PV": 0.0,
                    "Earned_Value_EV": 0.0,
                    "Actual_Cost_AC": 0.0,
                    "Percent_Complete": 0.0,
                    "Is_Critical_Path": True,
                    "Status": "Not Started",
                },
            ]
        )
    )

    m = compute_evm_metrics(df)
    assert m.bac == 120000.0
    assert m.pv == 80000.0
    assert m.ev == 60000.0
    assert m.ac == 75000.0
    assert m.sv == pytest.approx(60000.0 - 80000.0)
    assert m.cv == pytest.approx(60000.0 - 75000.0)
    assert m.spi == pytest.approx(60000.0 / 80000.0, rel=1e-4)  # 0.75
    assert m.cpi == pytest.approx(60000.0 / 75000.0, rel=1e-4)  # 0.80
    assert m.eac == pytest.approx(120000.0 / 0.80, rel=1e-4)    # 150000
    assert m.etc == pytest.approx(150000.0 - 75000.0, rel=1e-4)
    assert m.vac == pytest.approx(120000.0 - 150000.0, rel=1e-4)
    assert m.tcpi_bac == pytest.approx((120000.0 - 60000.0) / (120000.0 - 75000.0), rel=1e-4)
    assert m.golive_variance_days == 5


def test_zero_division_safety() -> None:
    assert safe_divide(100.0, 0.0, default=99.0) == 99.0
    assert safe_divide(0.0, 0.0, default=1.0) == 1.0

    zero_df = normalize_schedule_df(
        pd.DataFrame(
            [
                {
                    "Task_ID": "Z-1",
                    "Phase": "Cutover",
                    "Task_Name": "Future Task",
                    "Owner_Team": "IT",
                    "Baseline_Start": "2026-12-01",
                    "Baseline_End": "2026-12-10",
                    "Actual_Start": "",
                    "Forecast_End": "2026-12-10",
                    "Budget_BAC": 50000.0,
                    "Planned_Value_PV": 0.0,
                    "Earned_Value_EV": 0.0,
                    "Actual_Cost_AC": 0.0,
                    "Percent_Complete": 0.0,
                    "Is_Critical_Path": True,
                    "Status": "Not Started",
                }
            ]
        )
    )
    m = compute_evm_metrics(zero_df)
    assert m.spi == 1.0
    assert m.cpi == 1.0
    assert m.eac == 50000.0

    empty_m = compute_evm_metrics(pd.DataFrame())
    assert empty_m.bac == 0.0
    assert empty_m.spi == 1.0


def test_rag_thresholds() -> None:
    assert classify_index_rag(1.02) == "Green"
    assert classify_index_rag(0.95) == "Green"
    assert classify_index_rag(0.91) == "Amber"
    assert classify_index_rag(0.89) == "Red"


def test_default_dataset_narrative_and_scurve() -> None:
    data = load_default_datasets()
    m = compute_evm_metrics(data["schedule"])
    assert m.bac == pytest.approx(1200000.0)
    assert m.pv == pytest.approx(820000.0)
    assert m.ev == pytest.approx(746000.0)
    assert m.ac == pytest.approx(796000.0)
    assert 0.90 <= m.spi <= 0.92
    assert 0.93 <= m.cpi <= 0.95
    assert m.golive_variance_days == 14

    phase_df = compute_phase_metrics(data["schedule"])
    assert len(phase_df) == 6
    s_curve = build_s_curve_series(data["schedule"], m)
    assert not s_curve.empty
    assert s_curve["Planned_Value_PV"].iloc[-1] == pytest.approx(1200000.0)


def test_readiness_gate_transitions() -> None:
    data = load_default_datasets()
    cutover = data["cutover"].copy()

    # Baseline has open P1 blockers -> NO-GO
    r_base = evaluate_cutover_readiness(cutover)
    assert r_base.decision == "NO-GO"
    assert r_base.open_p1_blockers > 0

    # Clear all P1 blockers -> score around ~80% -> CONDITIONAL GO
    p1_mask = cutover["Priority"] == "P1-Blocker"
    cutover.loc[p1_mask, "Status"] = "Completed"
    r_cond = evaluate_cutover_readiness(cutover)
    assert r_cond.open_p1_blockers == 0
    assert r_cond.decision == "CONDITIONAL GO"

    # Complete all items -> GO
    cutover["Status"] = "Completed"
    r_go = evaluate_cutover_readiness(cutover)
    assert r_go.decision == "GO"
    assert r_go.readiness_score_pct == 100.0


def test_cr_simulator_and_crashing() -> None:
    data = load_default_datasets()
    base_evm = compute_evm_metrics(data["schedule"])

    # Simulate CR-101 (+$38k, +5d) and CR-102 (+$45k, +7d)
    sim = simulate_change_requests(
        base_evm,
        data["schedule"],
        data["change_requests"],
        selected_cr_ids=["CR-101", "CR-102"],
        custom_cr={"enabled": False, "cost_impact_usd": 0, "schedule_impact_days": 0},
    )
    assert sim.added_cost_usd == pytest.approx(83000.0)
    assert sim.added_schedule_days == 12
    assert sim.revised_bac == pytest.approx(1283000.0)
    assert sim.revised_eac > sim.baseline_eac
    assert sim.revised_spi < sim.baseline_spi
    assert sim.revised_cpi < sim.baseline_cpi
    assert sim.revised_variance_days == sim.baseline_variance_days + 12

    # Simulate CR-104 (+$18.5k, -3d schedule crash) + custom CR
    sim_crash = simulate_change_requests(
        base_evm,
        data["schedule"],
        data["change_requests"],
        selected_cr_ids=["CR-104"],
        custom_cr={"enabled": True, "cost_impact_usd": 10000, "schedule_impact_days": -2},
    )
    assert sim_crash.added_schedule_days == -5
    assert sim_crash.revised_spi > sim_crash.baseline_spi
    assert sim_crash.revised_bac == pytest.approx(base_evm.bac + 28500.0)


def test_excel_template_and_export_roundtrip() -> None:
    xlsx_path = ROOT_DIR / "data" / "IT_Transition_Master_Data.xlsx"
    assert xlsx_path.exists()
    with open(xlsx_path, "rb") as f:
        parsed, errs = load_uploaded_excel(f)
    assert errs == []
    assert parsed is not None
    assert len(parsed["schedule"]) == 30

    evm = compute_evm_metrics(parsed["schedule"])
    phase_df = compute_phase_metrics(parsed["schedule"])
    readiness = evaluate_cutover_readiness(parsed["cutover"])
    sim = simulate_change_requests(evm, parsed["schedule"], parsed["change_requests"], ["CR-101"])

    xlsx_bytes = export_executive_excel(evm, readiness, phase_df, parsed["raid"], parsed["change_requests"], sim=sim)
    xl = pd.ExcelFile(BytesIO(xlsx_bytes), engine="openpyxl")
    assert set(["Executive_Summary", "Phase_EVM_Health", "Active_P1_Blockers", "Open_Escalated_RAID", "Change_Requests"]).issubset(set(xl.sheet_names))

    csv_bytes = export_executive_csv(evm, readiness, sim=sim)
    assert b"Budget at Completion (BAC)" in csv_bytes
