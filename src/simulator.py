"""Dynamic Change-Request (CR) Impact Simulator.

Recalculates Before vs. After EVM metrics (BAC, EAC, SPI, CPI, VAC, ETC)
and Projected Go-Live Date when Pending CCB or hypothetical CRs are modeled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional
import pandas as pd

from src.evm_engine import EVMSummary, classify_index_rag, safe_divide


@dataclass(frozen=True)
class SimulationResult:
    selected_cr_ids: List[str]
    added_cost_usd: float
    added_schedule_days: int
    baseline_bac: float
    revised_bac: float
    baseline_eac: float
    revised_eac: float
    baseline_spi: float
    revised_spi: float
    baseline_cpi: float
    revised_cpi: float
    baseline_vac: float
    revised_vac: float
    baseline_etc: float
    revised_etc: float
    baseline_forecast_golive: Optional[pd.Timestamp]
    revised_forecast_golive: Optional[pd.Timestamp]
    baseline_variance_days: int
    revised_variance_days: int
    revised_spi_rag: str
    revised_cpi_rag: str


def simulate_change_requests(
    baseline_summary: EVMSummary,
    schedule_df: pd.DataFrame,
    cr_df: pd.DataFrame,
    selected_cr_ids: List[str],
    custom_cr: Optional[Dict[str, object]] = None,
) -> SimulationResult:
    """Simulate the financial and schedule impact of selected + custom CRs.

    Methodology:
    - Revised BAC = Baseline BAC + Sum(Cost_Impact_USD)
    - Unrebaselined Cost Pressure (CPI_sim) = EV / (AC + Sum(Cost_Impact_USD))
    - Unrebaselined Schedule Pressure (SPI_sim) = EV / (PV + Sum(Schedule_Impact_Days) * Daily_PV_Rate)
      where Daily_PV_Rate = Baseline_BAC / Baseline_Duration_Days.
      Negative schedule days (schedule crashing) improve SPI_sim.
    - Revised EAC = AC + (Revised_BAC - EV) / Baseline_CPI  (reflecting new scope at current CPI)
      adjusted so cost-saving CRs reduce EAC proportionally.
    - Revised Forecast Go-Live = Baseline_Forecast_GoLive + Sum(Schedule_Impact_Days)
    """
    added_cost = 0.0
    added_days = 0

    if not cr_df.empty and selected_cr_ids:
        chosen = cr_df[cr_df["CR_ID"].isin(selected_cr_ids)]
        added_cost += float(chosen["Cost_Impact_USD"].sum())
        added_days += int(chosen["Schedule_Impact_Days"].sum())

    if custom_cr and bool(custom_cr.get("enabled", False)):
        added_cost += float(custom_cr.get("cost_impact_usd", 0.0))
        added_days += int(custom_cr.get("schedule_impact_days", 0))

    # Calculate baseline daily burn rate for schedule pressure sensitivity
    if not schedule_df.empty and schedule_df["Baseline_Start"].notna().any() and schedule_df["Baseline_End"].notna().any():
        duration_days = max(
            30,
            int((schedule_df["Baseline_End"].max() - schedule_df["Baseline_Start"].min()).days),
        )
    else:
        duration_days = 180

    daily_pv_rate = safe_divide(baseline_summary.bac, duration_days, default=6500.0)

    revised_bac = max(0.0, baseline_summary.bac + added_cost)

    # Effective AC & PV under simulated CR exposure (zero-division safe)
    simulated_ac = max(1.0, baseline_summary.ac + added_cost)
    simulated_pv = max(baseline_summary.ev * 0.5, baseline_summary.pv + (added_days * daily_pv_rate))

    revised_cpi = round(safe_divide(baseline_summary.ev, simulated_ac, default=baseline_summary.cpi), 4)
    revised_spi = round(safe_divide(baseline_summary.ev, simulated_pv, default=baseline_summary.spi), 4)

    # Revised EAC: current AC + remaining revised work performed at baseline CPI efficiency
    remaining_work_rev = max(0.0, revised_bac - baseline_summary.ev)
    revised_eac = round(
        baseline_summary.ac + safe_divide(remaining_work_rev, baseline_summary.cpi, default=remaining_work_rev),
        2,
    )
    revised_etc = round(max(0.0, revised_eac - baseline_summary.ac), 2)
    revised_vac = round(revised_bac - revised_eac, 2)

    if pd.notna(baseline_summary.forecast_golive):
        revised_golive = baseline_summary.forecast_golive + pd.Timedelta(days=added_days)
    else:
        revised_golive = None

    revised_variance_days = baseline_summary.golive_variance_days + added_days

    return SimulationResult(
        selected_cr_ids=list(selected_cr_ids),
        added_cost_usd=round(added_cost, 2),
        added_schedule_days=added_days,
        baseline_bac=baseline_summary.bac,
        revised_bac=round(revised_bac, 2),
        baseline_eac=baseline_summary.eac,
        revised_eac=revised_eac,
        baseline_spi=baseline_summary.spi,
        revised_spi=revised_spi,
        baseline_cpi=baseline_summary.cpi,
        revised_cpi=revised_cpi,
        baseline_vac=baseline_summary.vac,
        revised_vac=revised_vac,
        baseline_etc=baseline_summary.etc,
        revised_etc=revised_etc,
        baseline_forecast_golive=baseline_summary.forecast_golive,
        revised_forecast_golive=revised_golive,
        baseline_variance_days=baseline_summary.golive_variance_days,
        revised_variance_days=revised_variance_days,
        revised_spi_rag=classify_index_rag(revised_spi),
        revised_cpi_rag=classify_index_rag(revised_cpi),
    )
