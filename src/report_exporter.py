"""Executive Weekly PMO Status Report exporter (Excel and CSV)."""

from __future__ import annotations

from io import BytesIO
from typing import Optional
import pandas as pd

from src.evm_engine import EVMSummary
from src.readiness_engine import ReadinessSummary
from src.simulator import SimulationResult


def build_executive_summary_df(
    evm: EVMSummary,
    readiness: ReadinessSummary,
    sim: Optional[SimulationResult] = None,
) -> pd.DataFrame:
    """Assemble a crisp executive KPI summary table for export."""
    rows = [
        ("Budget at Completion (BAC)", f"${evm.bac:,.0f}", "Baseline authorized budget"),
        ("Planned Value (PV)", f"${evm.pv:,.0f}", "Authorized work scheduled to-date"),
        ("Earned Value (EV)", f"${evm.ev:,.0f}", "Authorized work completed to-date"),
        ("Actual Cost (AC)", f"${evm.ac:,.0f}", "Realized cost incurred to-date"),
        ("Schedule Variance (SV)", f"${evm.sv:,.0f}", "EV - PV"),
        ("Cost Variance (CV)", f"${evm.cv:,.0f}", "EV - AC"),
        ("Schedule Performance Index (SPI)", f"{evm.spi:.3f}", f"RAG Status: {evm.spi_rag}"),
        ("Cost Performance Index (CPI)", f"{evm.cpi:.3f}", f"RAG Status: {evm.cpi_rag}"),
        ("Estimate at Completion (EAC)", f"${evm.eac:,.0f}", "BAC / CPI (Typical variance)"),
        ("Estimate to Complete (ETC)", f"${evm.etc:,.0f}", "EAC - AC"),
        ("Variance at Completion (VAC)", f"${evm.vac:,.0f}", "BAC - EAC"),
        ("To-Complete Perf. Index (TCPI)", f"{evm.tcpi_bac:.3f}", "(BAC - EV) / (BAC - AC)"),
        ("Baseline Go-Live Date", evm.baseline_golive.strftime("%Y-%m-%d") if pd.notna(evm.baseline_golive) else "N/A", "Target Cutover Exit"),
        ("Projected Go-Live Date", evm.forecast_golive.strftime("%Y-%m-%d") if pd.notna(evm.forecast_golive) else "N/A", f"{evm.golive_variance_days:+d} days vs baseline"),
        ("Go / No-Go Decision", readiness.decision, readiness.rationale),
        ("Cutover Readiness Score", f"{readiness.readiness_score_pct:.1f}%", f"{readiness.completed_items}/{readiness.total_items} items complete | {readiness.open_p1_blockers} open P1 blockers"),
    ]

    if sim is not None:
        sim_golive = sim.revised_forecast_golive.strftime("%Y-%m-%d") if pd.notna(sim.revised_forecast_golive) else "N/A"
        rows.extend(
            [
                ("--- CCB Simulation ---", "---", f"CRs modeled: {', '.join(sim.selected_cr_ids) or 'Custom Only'}"),
                ("Simulated Cost Impact", f"${sim.added_cost_usd:+,.0f}", f"Schedule delta: {sim.added_schedule_days:+d} days"),
                ("Simulated Revised BAC", f"${sim.revised_bac:,.0f}", f"Delta: ${sim.revised_bac - sim.baseline_bac:+,.0f}"),
                ("Simulated Revised EAC", f"${sim.revised_eac:,.0f}", f"Delta: ${sim.revised_eac - sim.baseline_eac:+,.0f}"),
                ("Simulated Revised SPI", f"{sim.revised_spi:.3f}", f"RAG: {sim.revised_spi_rag} (was {sim.baseline_spi:.3f})"),
                ("Simulated Revised CPI", f"{sim.revised_cpi:.3f}", f"RAG: {sim.revised_cpi_rag} (was {sim.baseline_cpi:.3f})"),
                ("Simulated Go-Live Date", sim_golive, f"{sim.revised_variance_days:+d} days vs baseline"),
            ]
        )

    return pd.DataFrame(rows, columns=["Metric", "Value", "Notes"])


def export_executive_excel(
    evm: EVMSummary,
    readiness: ReadinessSummary,
    phase_df: pd.DataFrame,
    raid_df: pd.DataFrame,
    cr_df: pd.DataFrame,
    sim: Optional[SimulationResult] = None,
) -> bytes:
    """Generate a formatted multi-sheet Executive PMO Status Report (.xlsx)."""
    summary_df = build_executive_summary_df(evm, readiness, sim)
    blockers_df = readiness.blocker_df.copy()
    if blockers_df.empty:
        blockers_df = pd.DataFrame([{"Status": "No open P1 or Blocked cutover items"}])

    active_raid = raid_df[raid_df["Status"].isin(["Open", "Escalated"])].copy()

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Executive_Summary", index=False)
        phase_df.to_excel(writer, sheet_name="Phase_EVM_Health", index=False)
        blockers_df.to_excel(writer, sheet_name="Active_P1_Blockers", index=False)
        active_raid.to_excel(writer, sheet_name="Open_Escalated_RAID", index=False)
        cr_df.to_excel(writer, sheet_name="Change_Requests", index=False)

        for name, df in [
            ("Executive_Summary", summary_df),
            ("Phase_EVM_Health", phase_df),
            ("Active_P1_Blockers", blockers_df),
            ("Open_Escalated_RAID", active_raid),
            ("Change_Requests", cr_df),
        ]:
            ws = writer.sheets[name]
            ws.freeze_panes = "A2"
            for idx, col in enumerate(df.columns, start=1):
                col_max = df[col].fillna("").astype(str).str.len().max() if not df.empty else 0
                width = max(len(str(col)), int(col_max) if pd.notna(col_max) else 0) + 4
                ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = min(width, 50)

    return output.getvalue()


def export_executive_csv(
    evm: EVMSummary,
    readiness: ReadinessSummary,
    sim: Optional[SimulationResult] = None,
) -> bytes:
    """Generate a lightweight CSV Executive Status Summary."""
    summary_df = build_executive_summary_df(evm, readiness, sim)
    return summary_df.to_csv(index=False).encode("utf-8")
