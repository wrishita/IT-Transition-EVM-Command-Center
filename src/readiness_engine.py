"""Go-Live Cutover Readiness & Automated Go / No-Go Gate Engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List
import pandas as pd

PRIORITY_WEIGHTS: Dict[str, int] = {
    "P1-Blocker": 3,
    "P2-High": 2,
    "P3-Medium": 1,
}

WORKSTREAM_ORDER = [
    "Infrastructure",
    "Data Migration",
    "Security & Compliance",
    "QA/UAT",
    "Business Sign-off",
]


@dataclass(frozen=True)
class ReadinessSummary:
    readiness_score_pct: float
    decision: str          # "GO", "CONDITIONAL GO", "NO-GO"
    decision_color: str    # Hex color
    rationale: str
    total_items: int
    completed_items: int
    open_p1_blockers: int
    blocked_items: int
    pending_signoffs: int
    workstream_df: pd.DataFrame
    blocker_df: pd.DataFrame


def evaluate_cutover_readiness(cutover_df: pd.DataFrame) -> ReadinessSummary:
    """Compute weighted Go/No-Go score, workstream progress, and gate decision."""
    if cutover_df.empty:
        return ReadinessSummary(
            readiness_score_pct=0.0,
            decision="NO-GO",
            decision_color="#EF4444",
            rationale="No cutover checklist items loaded.",
            total_items=0,
            completed_items=0,
            open_p1_blockers=0,
            blocked_items=0,
            pending_signoffs=0,
            workstream_df=pd.DataFrame(),
            blocker_df=pd.DataFrame(),
        )

    df = cutover_df.copy()
    df["Weight"] = df["Priority"].map(lambda p: PRIORITY_WEIGHTS.get(str(p), 1))
    df["Is_Completed"] = df["Status"].str.lower() == "completed"
    df["Is_Blocked"] = df["Status"].str.lower() == "blocked"
    df["Is_P1"] = df["Priority"].str.lower().str.startswith("p1")

    total_weight = float(df["Weight"].sum())
    completed_weight = float(df.loc[df["Is_Completed"], "Weight"].sum())
    readiness_score = round((completed_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0

    total_items = len(df)
    completed_items = int(df["Is_Completed"].sum())

    open_p1_mask = df["Is_P1"] & (~df["Is_Completed"])
    open_p1_blockers = int(open_p1_mask.sum())
    blocked_items = int(df["Is_Blocked"].sum())
    pending_signoffs = int((df["Signoff_Required"] & (~df["Is_Completed"])).sum())

    blocker_df = df[open_p1_mask | df["Is_Blocked"]].copy()

    # Strict ITIL / Enterprise Go-Live Gate Rules
    if open_p1_blockers > 0 or blocked_items > 0:
        decision = "NO-GO"
        decision_color = "#EF4444"
        reasons: List[str] = []
        if open_p1_blockers > 0:
            reasons.append(f"{open_p1_blockers} open P1-Blocker item(s)")
        if blocked_items > 0:
            reasons.append(f"{blocked_items} explicitly Blocked item(s)")
        rationale = "Automatic NO-GO triggered by " + " and ".join(reasons) + "."
    elif readiness_score >= 90.0:
        decision = "GO"
        decision_color = "#10B981"
        rationale = (
            f"All P1-Blockers cleared and weighted readiness score is {readiness_score:.1f}% (>= 90% threshold)."
        )
    elif readiness_score >= 75.0:
        decision = "CONDITIONAL GO"
        decision_color = "#F59E0B"
        rationale = (
            f"Zero P1-Blockers, but readiness is {readiness_score:.1f}% (75%–89.9%). "
            "Requires Executive Sponsor waiver for remaining P2/P3 items."
        )
    else:
        decision = "NO-GO"
        decision_color = "#EF4444"
        rationale = f"Readiness score {readiness_score:.1f}% is below the 75% minimum cutover threshold."

    # Workstream breakdown
    ws_rows = []
    present_ws = list(dict.fromkeys(WORKSTREAM_ORDER + df["Workstream"].unique().tolist()))
    for ws in present_ws:
        sub = df[df["Workstream"] == ws]
        if sub.empty:
            continue
        ws_total_w = float(sub["Weight"].sum())
        ws_done_w = float(sub.loc[sub["Is_Completed"], "Weight"].sum())
        ws_pct = round((ws_done_w / ws_total_w) * 100.0, 1) if ws_total_w > 0 else 0.0
        ws_open_p1 = int((sub["Is_P1"] & (~sub["Is_Completed"])).sum())
        ws_rows.append(
            {
                "Workstream": ws,
                "Completed": int(sub["Is_Completed"].sum()),
                "Total": len(sub),
                "Readiness_Pct": ws_pct,
                "Open_P1_Blockers": ws_open_p1,
                "Blocked": int(sub["Is_Blocked"].sum()),
            }
        )
    workstream_df = pd.DataFrame(ws_rows)

    return ReadinessSummary(
        readiness_score_pct=readiness_score,
        decision=decision,
        decision_color=decision_color,
        rationale=rationale,
        total_items=total_items,
        completed_items=completed_items,
        open_p1_blockers=open_p1_blockers,
        blocked_items=blocked_items,
        pending_signoffs=pending_signoffs,
        workstream_df=workstream_df,
        blocker_df=blocker_df,
    )
