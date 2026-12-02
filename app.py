"""IT Transition & EVM Command Center — Main Streamlit Application."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import html
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_loader import (
    DEFAULT_DATA_DIR,
    PHASE_ORDER,
    load_default_datasets,
    load_uploaded_csv,
    load_uploaded_excel,
)
from src.evm_engine import (
    RAG_COLORS,
    build_s_curve_series,
    compute_evm_metrics,
    compute_phase_metrics,
    infer_status_date,
)
from src.readiness_engine import evaluate_cutover_readiness
from src.report_exporter import (
    build_executive_summary_df,
    export_executive_csv,
    export_executive_excel,
)
from src.simulator import simulate_change_requests

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

st.set_page_config(
    page_title="IT Transition & EVM Command Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom Executive Enterprise CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
    .stApp {
        background-color: #F8FAFC;
        color: #1E293B;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
    }
    .exec-header {
        background: linear-gradient(135deg, #0F172A 0%, #006666 100%);
        color: #FFFFFF;
        padding: 1.25rem 1.75rem;
        border-radius: 12px;
        margin-bottom: 1.25rem;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
    }
    .exec-header h1 {
        margin: 0;
        font-size: 1.65rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #FFFFFF;
    }
    .exec-header p {
        margin: 0.35rem 0 0 0;
        font-size: 0.92rem;
        color: #CCFBF1;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #006666;
        border-radius: 10px;
        padding: 0.95rem 1.1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.76rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.80rem;
        color: #475569;
        margin-top: 0.35rem;
    }
    .rag-badge {
        display: inline-block;
        padding: 0.14rem 0.55rem;
        border-radius: 9999px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        margin-left: 0.35rem;
        vertical-align: middle;
    }
    .rag-Green { background-color: #ECFDF5; color: #065F46; border: 1px solid #10B981; }
    .rag-Amber { background-color: #FFFBEB; color: #92400E; border: 1px solid #F59E0B; }
    .rag-Red   { background-color: #FEF2F2; color: #991B1B; border: 1px solid #EF4444; }
    .gate-banner {
        border-radius: 12px;
        padding: 1.1rem 1.5rem;
        margin-bottom: 1.15rem;
        border: 1px solid;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
    }
    .ws-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.6rem;
    }
    .section-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0.75rem 0 0.5rem 0;
        border-left: 4px solid #006666;
        padding-left: 0.6rem;
    }
    div[data-testid="stTabs"] button[role="tab"] {
        font-weight: 600;
        color: #334155;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: #006666;
        border-bottom-color: #006666;
    }
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Session State Initialization & Reset Helpers
# ---------------------------------------------------------------------------
def init_state(force_reset: bool = False) -> None:
    if force_reset or "datasets" not in st.session_state:
        defaults = load_default_datasets()
        st.session_state["datasets"] = defaults
        st.session_state["cutover_live"] = defaults["cutover"].copy()
        st.session_state["data_source_label"] = "Default Enterprise Dataset (Month 4 / UAT)"


init_state(force_reset=False)


def render_kpi_card(label: str, value: str, sub: str, accent_color: str, badge_text: str = "", badge_rag: str = "") -> str:
    badge_html = ""
    if badge_text and badge_rag:
        badge_html = f'<span class="rag-badge rag-{badge_rag}">{html.escape(badge_text)}</span>'
    return (
        f'<div class="kpi-card" style="border-top-color: {accent_color};">'
        f'<div class="kpi-label">{html.escape(label)}{badge_html}</div>'
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f'<div class="kpi-sub">{html.escape(sub)}</div>'
        f"</div>"
    )


# ---------------------------------------------------------------------------
# Sidebar: Data Source Upload & Program Pulse
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### PMO Control Panel")
    st.caption(f"Active Dataset: **{st.session_state['data_source_label']}**")

    if st.button("Reset to Default Dataset", width="stretch"):
        init_state(force_reset=True)
        st.rerun()

    st.divider()
    st.markdown("#### Custom Data Upload")
    upload_mode = st.radio(
        "Upload Format",
        ["Multi-Tab Master Excel (.xlsx)", "Individual CSV Files"],
        horizontal=False,
    )

    if upload_mode == "Multi-Tab Master Excel (.xlsx)":
        xl_file = st.file_uploader(
            "Upload Master Workbook",
            type=["xlsx"],
            help="Workbook with sheets: Schedule_EVM, Cutover_Checklist, RAID_Log, Change_Requests",
        )
        if xl_file is not None:
            parsed, errs = load_uploaded_excel(xl_file)
            if errs:
                for err in errs:
                    st.error(err)
            elif parsed is not None:
                st.session_state["datasets"] = parsed
                st.session_state["cutover_live"] = parsed["cutover"].copy()
                st.session_state["data_source_label"] = f"Uploaded: {xl_file.name}"
                st.success("Loaded custom workbook successfully.")
    else:
        csv_targets = {
            "schedule": st.file_uploader("Schedule & EVM CSV", type=["csv"], key="up_sched"),
            "cutover": st.file_uploader("Cutover Checklist CSV", type=["csv"], key="up_cut"),
            "raid": st.file_uploader("RAID Log CSV", type=["csv"], key="up_raid"),
            "change_requests": st.file_uploader("Change Requests CSV", type=["csv"], key="up_cr"),
        }
        if any(v is not None for v in csv_targets.values()):
            updated = False
            for key, file_obj in csv_targets.items():
                if file_obj is not None:
                    df_parsed, errs = load_uploaded_csv(file_obj, key)
                    if errs:
                        for err in errs:
                            st.error(err)
                    elif df_parsed is not None:
                        st.session_state["datasets"][key] = df_parsed
                        if key == "cutover":
                            st.session_state["cutover_live"] = df_parsed.copy()
                        updated = True
            if updated:
                st.session_state["data_source_label"] = "Custom CSV Upload"
                st.success("Applied uploaded CSV dataset(s).")

    master_xlsx = DEFAULT_DATA_DIR / "IT_Transition_Master_Data.xlsx"
    if master_xlsx.exists():
        st.download_button(
            label="Download Master Template (.xlsx)",
            data=master_xlsx.read_bytes(),
            file_name="IT_Transition_Master_Data.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )

# ---------------------------------------------------------------------------
# Compute Core Metrics for Active Session Datasets
# ---------------------------------------------------------------------------
datasets = st.session_state["datasets"]
schedule_df: pd.DataFrame = datasets["schedule"]
cutover_live_df: pd.DataFrame = st.session_state["cutover_live"]
raid_df: pd.DataFrame = datasets["raid"]
cr_df: pd.DataFrame = datasets["change_requests"]

evm = compute_evm_metrics(schedule_df)
phase_df = compute_phase_metrics(schedule_df)
status_date = infer_status_date(schedule_df)
s_curve_df = build_s_curve_series(schedule_df, evm, status_date=status_date)
readiness = evaluate_cutover_readiness(cutover_live_df)

with st.sidebar:
    st.divider()
    st.markdown("#### Live Program Pulse")
    st.metric("SPI (Schedule)", f"{evm.spi:.3f}", f"{evm.sv:+,.0f} SV")
    st.metric("CPI (Cost)", f"{evm.cpi:.3f}", f"{evm.cv:+,.0f} CV")
    st.metric("Cutover Gate", readiness.decision, f"{readiness.readiness_score_pct:.1f}% Ready")
    st.caption(f"Data Date: {status_date.strftime('%Y-%m-%d')}")

# ---------------------------------------------------------------------------
# Executive Banner
# ---------------------------------------------------------------------------
st.markdown(
    f"""
<div class="exec-header">
    <h1>IT Transition &amp; EVM Command Center</h1>
    <p>Enterprise CRM &amp; ERP Cloud Migration &bull; Reporting Data Date: <strong>{status_date.strftime('%b %d, %Y')}</strong> &bull; Unified PMI Earned Value, ITIL Cutover Readiness &amp; CCB Simulator</p>
</div>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Top KPI Strip (5 RAG Cards)
# ---------------------------------------------------------------------------
k1, k2, k3, k4, k5 = st.columns(5)

eac_rag = "Green" if evm.vac >= 0 else ("Amber" if evm.cpi >= 0.90 else "Red")
with k1:
    st.markdown(
        render_kpi_card(
            "BAC / EAC",
            f"${evm.eac:,.0f}",
            f"BAC: ${evm.bac:,.0f} | VAC: ${evm.vac:+,.0f}",
            RAG_COLORS[eac_rag],
            badge_text=eac_rag.upper(),
            badge_rag=eac_rag,
        ),
        unsafe_allow_html=True,
    )

with k2:
    st.markdown(
        render_kpi_card(
            "SPI (EV / PV)",
            f"{evm.spi:.3f}",
            f"SV: ${evm.sv:+,.0f} ({(evm.spi - 1) * 100:+.1f}%)",
            RAG_COLORS[evm.spi_rag],
            badge_text=evm.spi_rag.upper(),
            badge_rag=evm.spi_rag,
        ),
        unsafe_allow_html=True,
    )

with k3:
    st.markdown(
        render_kpi_card(
            "CPI (EV / AC)",
            f"{evm.cpi:.3f}",
            f"CV: ${evm.cv:+,.0f} ({(evm.cpi - 1) * 100:+.1f}%)",
            RAG_COLORS[evm.cpi_rag],
            badge_text=evm.cpi_rag.upper(),
            badge_rag=evm.cpi_rag,
        ),
        unsafe_allow_html=True,
    )

golive_rag = "Green" if evm.golive_variance_days <= 0 else ("Amber" if evm.golive_variance_days <= 14 else "Red")
base_gl_str = evm.baseline_golive.strftime("%b %d, %Y") if pd.notna(evm.baseline_golive) else "N/A"
fcst_gl_str = evm.forecast_golive.strftime("%b %d, %Y") if pd.notna(evm.forecast_golive) else "N/A"
with k4:
    st.markdown(
        render_kpi_card(
            "Projected Go-Live",
            fcst_gl_str,
            f"Baseline: {base_gl_str} ({evm.golive_variance_days:+d}d)",
            RAG_COLORS[golive_rag],
            badge_text=f"{evm.golive_variance_days:+d}D",
            badge_rag=golive_rag,
        ),
        unsafe_allow_html=True,
    )

gate_rag = "Green" if readiness.decision == "GO" else ("Amber" if readiness.decision == "CONDITIONAL GO" else "Red")
with k5:
    st.markdown(
        render_kpi_card(
            "Go/No-Go Readiness",
            f"{readiness.readiness_score_pct:.1f}%",
            f"{readiness.decision} | {readiness.open_p1_blockers} Open P1 Blockers",
            readiness.decision_color,
            badge_text=readiness.decision,
            badge_rag=gate_rag,
        ),
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 4-Module Executive Tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "1. Executive Overview & EVM",
        "2. Cutover Readiness & Go/No-Go",
        "3. RAID Log & CR Simulator",
        "4. Governance & Executive Report",
    ]
)

# ===========================================================================
# MODULE 1: Executive Overview & EVM Performance Baseline
# ===========================================================================
with tab1:
    d1, d2, d3, d4, d5, d6 = st.columns(6)
    d1.metric("Planned Value (PV)", f"${evm.pv:,.0f}")
    d2.metric("Earned Value (EV)", f"${evm.ev:,.0f}")
    d3.metric("Actual Cost (AC)", f"${evm.ac:,.0f}")
    d4.metric("Estimate to Complete (ETC)", f"${evm.etc:,.0f}")
    d5.metric("TCPI (to BAC)", f"{evm.tcpi_bac:.3f}", help="Efficiency required on remaining work to hit original BAC")
    d6.metric("EAC (CPI × SPI)", f"${evm.eac_cpi_spi:,.0f}", help="Worst-case composite cost+schedule forecast")

    col_left, col_right = st.columns([1.25, 1.0])

    with col_left:
        st.markdown('<div class="section-title">Cumulative EVM S-Curve &amp; Projected EAC Trendline</div>', unsafe_allow_html=True)
        fig_s = go.Figure()
        fig_s.add_trace(
            go.Scatter(
                x=s_curve_df["Date"],
                y=s_curve_df["Planned_Value_PV"],
                mode="lines",
                name="Planned Value (PV / Baseline)",
                line=dict(color="#1E293B", width=2.5),
            )
        )
        fig_s.add_trace(
            go.Scatter(
                x=s_curve_df["Date"],
                y=s_curve_df["Earned_Value_EV"],
                mode="lines+markers",
                name="Earned Value (EV)",
                line=dict(color="#006666", width=3),
                marker=dict(size=5),
            )
        )
        fig_s.add_trace(
            go.Scatter(
                x=s_curve_df["Date"],
                y=s_curve_df["Actual_Cost_AC"],
                mode="lines+markers",
                name="Actual Cost (AC)",
                line=dict(color="#EF4444", width=2.5),
                marker=dict(size=5),
            )
        )
        fig_s.add_trace(
            go.Scatter(
                x=s_curve_df["Date"],
                y=s_curve_df["Projected_EAC"],
                mode="lines",
                name="Projected EAC Trendline",
                line=dict(color="#F59E0B", width=2.5, dash="dash"),
            )
        )
        fig_s.add_vline(
            x=status_date.timestamp() * 1000,
            line_width=1.5,
            line_dash="dot",
            line_color="#64748B",
            annotation_text="Data Date (Month 4)",
            annotation_position="top left",
        )
        fig_s.update_layout(
            template="plotly_white",
            height=390,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis_title="Cumulative Cost (USD)",
            yaxis_tickprefix="$",
            yaxis_tickformat=",",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            hovermode="x unified",
        )
        st.plotly_chart(fig_s, width="stretch")

    with col_right:
        st.markdown('<div class="section-title">Phase Health Matrix (PV vs. EV vs. AC)</div>', unsafe_allow_html=True)
        fig_phase = go.Figure()
        fig_phase.add_trace(go.Bar(name="Planned Value (PV)", x=phase_df["Phase"], y=phase_df["PV"], marker_color="#94A3B8"))
        fig_phase.add_trace(go.Bar(name="Earned Value (EV)", x=phase_df["Phase"], y=phase_df["EV"], marker_color="#006666"))
        fig_phase.add_trace(go.Bar(name="Actual Cost (AC)", x=phase_df["Phase"], y=phase_df["AC"], marker_color="#EF4444"))

        # Annotate Critical Path slippage above slipped phases
        for _, prow in phase_df.iterrows():
            if int(prow["Max_CP_Slip_Days"]) > 0:
                y_top = max(prow["PV"], prow["EV"], prow["AC"], 15000)
                fig_phase.add_annotation(
                    x=prow["Phase"],
                    y=y_top,
                    text=f"+{int(prow['Max_CP_Slip_Days'])}d CP Slip",
                    showarrow=False,
                    yshift=14,
                    font=dict(size=10, color="#991B1B", family="sans-serif"),
                    bgcolor="#FEF2F2",
                    bordercolor="#EF4444",
                    borderwidth=1,
                )

        fig_phase.update_layout(
            barmode="group",
            template="plotly_white",
            height=390,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis_title="USD",
            yaxis_tickprefix="$",
            yaxis_tickformat=",",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        )
        st.plotly_chart(fig_phase, width="stretch")

    st.markdown('<div class="section-title">Interactive WBS Schedule: Baseline vs. Forecast Timeline</div>', unsafe_allow_html=True)
    f1, f2, f3 = st.columns([1.2, 1.2, 1])
    with f1:
        sel_phases = st.multiselect(
            "Filter Phases",
            options=PHASE_ORDER,
            default=PHASE_ORDER,
            key="gantt_phases",
        )
    with f2:
        teams = sorted(schedule_df["Owner_Team"].unique().tolist())
        sel_teams = st.multiselect("Filter Owner Teams", options=teams, default=teams, key="gantt_teams")
    with f3:
        cp_only = st.checkbox("Critical Path Tasks Only", value=False, key="gantt_cp")

    gantt_src = schedule_df[
        schedule_df["Phase"].isin(sel_phases) & schedule_df["Owner_Team"].isin(sel_teams)
    ].copy()
    if cp_only:
        gantt_src = gantt_src[gantt_src["Is_Critical_Path"]]

    if not gantt_src.empty:
        gantt_rows = []
        for _, row in gantt_src.iterrows():
            label = f"{row['Task_ID']}: {row['Task_Name'][:34]}"
            gantt_rows.append(
                {
                    "Task": label,
                    "Start": row["Baseline_Start"],
                    "Finish": row["Baseline_End"],
                    "Series": "Baseline Schedule",
                    "Phase": row["Phase"],
                    "Status": row["Status"],
                    "CP": "Yes" if row["Is_Critical_Path"] else "No",
                }
            )
            fcst_start = row["Actual_Start"] if pd.notna(row["Actual_Start"]) else row["Baseline_Start"]
            fcst_end = row["Forecast_End"] if pd.notna(row["Forecast_End"]) else row["Baseline_End"]
            if pd.notna(fcst_start) and pd.notna(fcst_end) and fcst_end <= fcst_start:
                fcst_end = fcst_start + pd.Timedelta(days=1)
            series_name = "Forecast (Critical Path)" if row["Is_Critical_Path"] else "Forecast (Non-Critical)"
            gantt_rows.append(
                {
                    "Task": label,
                    "Start": fcst_start,
                    "Finish": fcst_end,
                    "Series": series_name,
                    "Phase": row["Phase"],
                    "Status": row["Status"],
                    "CP": "Yes" if row["Is_Critical_Path"] else "No",
                }
            )
        gantt_df = pd.DataFrame(gantt_rows)
        fig_gantt = px.timeline(
            gantt_df,
            x_start="Start",
            x_end="Finish",
            y="Task",
            color="Series",
            hover_data=["Phase", "Status", "CP"],
            color_discrete_map={
                "Baseline Schedule": "#CBD5E1",
                "Forecast (Critical Path)": "#EF4444",
                "Forecast (Non-Critical)": "#006666",
            },
        )
        fig_gantt.update_yaxes(autorange="reversed")
        fig_gantt.update_layout(
            template="plotly_white",
            height=max(380, min(850, len(gantt_src) * 24 + 90)),
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis_title="Timeline",
            yaxis_title="",
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0),
        )
        st.plotly_chart(fig_gantt, width="stretch")
    else:
        st.info("No WBS tasks match the selected filters.")


# ===========================================================================
# MODULE 2: Go-Live Cutover & Readiness Tracker
# ===========================================================================
with tab2:
    bg_map = {
        "GO": ("#ECFDF5", "#10B981", "#065F46"),
        "CONDITIONAL GO": ("#FFFBEB", "#F59E0B", "#92400E"),
        "NO-GO": ("#FEF2F2", "#EF4444", "#991B1B"),
    }
    bg_fill, border_col, txt_col = bg_map[readiness.decision]
    st.markdown(
        f"""
<div class="gate-banner" style="background:{bg_fill}; border-color:{border_col}; color:{txt_col};">
    <div>
        <div style="font-size:0.78rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em;">Automated ITIL Cutover Gate Decision</div>
        <div style="font-size:1.55rem; font-weight:800; margin-top:0.15rem;">{readiness.decision} &mdash; {readiness.readiness_score_pct:.1f}% Readiness</div>
        <div style="font-size:0.9rem; margin-top:0.2rem;">{html.escape(readiness.rationale)}</div>
    </div>
    <div style="text-align:right; font-size:0.88rem;">
        <div><strong>{readiness.completed_items} / {readiness.total_items}</strong> Items Completed</div>
        <div><strong>{readiness.open_p1_blockers}</strong> Open P1-Blockers &bull; <strong>{readiness.pending_signoffs}</strong> Pending Sign-offs</div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">Workstream Readiness Progress</div>', unsafe_allow_html=True)
    ws_cols = st.columns(len(readiness.workstream_df) if not readiness.workstream_df.empty else 1)
    for idx, (_, ws_row) in enumerate(readiness.workstream_df.iterrows()):
        with ws_cols[idx]:
            p1_tag = f" | {int(ws_row['Open_P1_Blockers'])} P1 Open" if ws_row["Open_P1_Blockers"] > 0 else " | P1 Clear"
            st.markdown(
                f"<div class='ws-card'><strong>{html.escape(str(ws_row['Workstream']))}</strong><br/>"
                f"<span style='font-size:1.25rem;font-weight:700;color:#006666;'>{ws_row['Readiness_Pct']:.1f}%</span> "
                f"<span style='font-size:0.8rem;color:#64748B;'>({int(ws_row['Completed'])}/{int(ws_row['Total'])}{p1_tag})</span></div>",
                unsafe_allow_html=True,
            )
            st.progress(min(1.0, float(ws_row["Readiness_Pct"]) / 100.0))

    st.markdown('<div class="section-title">Interactive Pre-Go-Live Checklist (Toggle Status Live)</div>', unsafe_allow_html=True)
    cf1, cf2, cf3, cf4 = st.columns([1.2, 1.1, 1.1, 0.8])
    with cf1:
        ws_opts = ["All"] + sorted(cutover_live_df["Workstream"].unique().tolist())
        f_ws = st.selectbox("Workstream", ws_opts, key="chk_ws")
    with cf2:
        pri_opts = ["All", "P1-Blocker", "P2-High", "P3-Medium"]
        f_pri = st.selectbox("Priority", pri_opts, key="chk_pri")
    with cf3:
        stat_opts = ["All", "Completed", "In Progress", "Blocked", "Pending"]
        f_stat = st.selectbox("Status", stat_opts, key="chk_stat")
    with cf4:
        st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
        if st.button("Reset Checklist", width="stretch"):
            st.session_state["cutover_live"] = datasets["cutover"].copy()
            st.rerun()

    mask = pd.Series(True, index=cutover_live_df.index)
    if f_ws != "All":
        mask &= cutover_live_df["Workstream"] == f_ws
    if f_pri != "All":
        mask &= cutover_live_df["Priority"] == f_pri
    if f_stat != "All":
        mask &= cutover_live_df["Status"] == f_stat

    filtered_cutover = cutover_live_df.loc[mask].copy()
    filtered_cutover["Target_Date"] = pd.to_datetime(filtered_cutover["Target_Date"]).dt.strftime("%Y-%m-%d")

    edited_view = st.data_editor(
        filtered_cutover,
        width="stretch",
        hide_index=True,
        num_rows="fixed",
        disabled=["Item_ID", "Workstream", "Checklist_Item", "Owner", "Priority", "Target_Date", "Signoff_Required"],
        column_config={
            "Status": st.column_config.SelectboxColumn(
                "Status",
                options=["Completed", "In Progress", "Blocked", "Pending"],
                required=True,
            ),
            "Signoff_Required": st.column_config.CheckboxColumn("Sign-off Req."),
        },
        key="cutover_editor",
    )

    # Sync any live status changes back to session_state and immediately refresh Go/No-Go banner
    if not edited_view.empty:
        changed = False
        for _, erow in edited_view.iterrows():
            item_mask = st.session_state["cutover_live"]["Item_ID"] == erow["Item_ID"]
            curr_val = st.session_state["cutover_live"].loc[item_mask, "Status"].values[0]
            if curr_val != erow["Status"]:
                st.session_state["cutover_live"].loc[item_mask, "Status"] = erow["Status"]
                changed = True
        if changed:
            st.rerun()


# ===========================================================================
# MODULE 3: Linked RAID Log & Change-Request (CR) Impact Simulator
# ===========================================================================
with tab3:
    r_left, r_right = st.columns([1.0, 1.35])

    with r_left:
        st.markdown('<div class="section-title">RAID Heatmap (Probability &times; Impact)</div>', unsafe_allow_html=True)
        heatmap_matrix = pd.DataFrame(0, index=[5, 4, 3, 2, 1], columns=[1, 2, 3, 4, 5])
        active_raid = raid_df[raid_df["Status"] != "Mitigated"]
        for _, rrow in active_raid.iterrows():
            p = int(rrow["Probability"])
            i = int(rrow["Impact"])
            heatmap_matrix.loc[p, i] += 1

        fig_hm = go.Figure(
            data=go.Heatmap(
                z=heatmap_matrix.values,
                x=[f"Impact {c}" for c in heatmap_matrix.columns],
                y=[f"Prob {r}" for r in heatmap_matrix.index],
                colorscale=[
                    [0.0, "#F1F5F9"],
                    [0.25, "#FEF3C7"],
                    [0.6, "#F59E0B"],
                    [1.0, "#EF4444"],
                ],
                text=heatmap_matrix.values,
                texttemplate="%{text}",
                textfont={"size": 14, "color": "#0F172A"},
                showscale=False,
            )
        )
        fig_hm.update_layout(
            template="plotly_white",
            height=330,
            margin=dict(l=20, r=20, t=15, b=20),
            xaxis_title="Impact Severity (1–5)",
            yaxis_title="Probability (1–5)",
        )
        st.plotly_chart(fig_hm, width="stretch")

    with r_right:
        st.markdown('<div class="section-title">Filterable Enterprise RAID Log</div>', unsafe_allow_html=True)
        rf1, rf2, rf3 = st.columns(3)
        with rf1:
            r_type = st.multiselect("Type", sorted(raid_df["Type"].unique()), default=sorted(raid_df["Type"].unique()))
        with rf2:
            r_sev = st.multiselect("Severity", ["Critical", "High", "Medium", "Low"], default=["Critical", "High", "Medium", "Low"])
        with rf3:
            r_stat = st.multiselect("Status", sorted(raid_df["Status"].unique()), default=sorted(raid_df["Status"].unique()))

        raid_filtered = raid_df[
            raid_df["Type"].isin(r_type) & raid_df["Severity"].isin(r_sev) & raid_df["Status"].isin(r_stat)
        ].sort_values(by="Risk_Score", ascending=False)
        st.dataframe(
            raid_filtered[["RAID_ID", "Type", "Severity", "Probability", "Impact", "Risk_Score", "Linked_Phase", "Owner", "Status", "Description", "Mitigation_Plan"]],
            width="stretch",
            height=275,
            hide_index=True,
        )

    st.divider()
    st.markdown('<div class="section-title">Live Change-Request (CR) Impact Simulator</div>', unsafe_allow_html=True)
    st.caption(
        "Toggle Pending CCB Change Requests or model a hypothetical scope/schedule change to recalculate Revised BAC, EAC, SPI, CPI, and Projected Go-Live Date in real time."
    )

    sim_left, sim_right = st.columns([1.05, 1.35])

    with sim_left:
        selectable_crs = cr_df[cr_df["Status"].isin(["Pending CCB", "Rejected"])].copy()
        cr_label_map = {
            f"{row['CR_ID']} | {row['Title']} (${row['Cost_Impact_USD']:+,.0f}, {row['Schedule_Impact_Days']:+d}d) [{row['Status']}]": row["CR_ID"]
            for _, row in selectable_crs.iterrows()
        }
        selected_labels = st.multiselect(
            "Select Change Requests to Simulate",
            options=list(cr_label_map.keys()),
            default=[],
            key="sim_cr_select",
        )
        selected_cr_ids = [cr_label_map[lbl] for lbl in selected_labels]

        with st.expander("Add Hypothetical Custom Change Request", expanded=True):
            use_custom = st.checkbox("Include Custom Hypothetical CR", value=False, key="sim_custom_on")
            custom_title = st.text_input("Custom CR Title", value="Emergency Middleware Performance Optimization", key="sim_custom_title")
            cc1, cc2 = st.columns(2)
            with cc1:
                custom_cost = st.number_input("Cost Impact (USD)", min_value=-150000, max_value=500000, value=35000, step=5000, key="sim_custom_cost")
            with cc2:
                custom_days = st.number_input("Schedule Impact (Days)", min_value=-30, max_value=90, value=6, step=1, key="sim_custom_days")

        custom_payload = {
            "enabled": use_custom,
            "title": custom_title,
            "cost_impact_usd": custom_cost,
            "schedule_impact_days": custom_days,
        }
        sim_result = simulate_change_requests(evm, schedule_df, cr_df, selected_cr_ids, custom_payload)
        st.session_state["last_sim_result"] = sim_result

    with sim_right:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(
            "Revised BAC",
            f"${sim_result.revised_bac:,.0f}",
            f"${sim_result.revised_bac - sim_result.baseline_bac:+,.0f}",
            delta_color="inverse",
        )
        m2.metric(
            "Revised EAC",
            f"${sim_result.revised_eac:,.0f}",
            f"${sim_result.revised_eac - sim_result.baseline_eac:+,.0f}",
            delta_color="inverse",
        )
        m3.metric(
            "Revised SPI / CPI",
            f"{sim_result.revised_spi:.3f} / {sim_result.revised_cpi:.3f}",
            f"SPI {sim_result.revised_spi - sim_result.baseline_spi:+.3f} | CPI {sim_result.revised_cpi - sim_result.baseline_cpi:+.3f}",
        )
        rev_gl_str = sim_result.revised_forecast_golive.strftime("%Y-%m-%d") if pd.notna(sim_result.revised_forecast_golive) else "N/A"
        m4.metric(
            "Revised Go-Live",
            rev_gl_str,
            f"{sim_result.added_schedule_days:+d}d sim ({sim_result.revised_variance_days:+d}d vs base)",
            delta_color="inverse",
        )

        # Before vs After Visual Delta Chart
        delta_df = pd.DataFrame(
            [
                {"Metric": "BAC ($K)", "Scenario": "Baseline", "Value": sim_result.baseline_bac / 1000.0},
                {"Metric": "BAC ($K)", "Scenario": "Simulated", "Value": sim_result.revised_bac / 1000.0},
                {"Metric": "EAC ($K)", "Scenario": "Baseline", "Value": sim_result.baseline_eac / 1000.0},
                {"Metric": "EAC ($K)", "Scenario": "Simulated", "Value": sim_result.revised_eac / 1000.0},
                {"Metric": "ETC ($K)", "Scenario": "Baseline", "Value": sim_result.baseline_etc / 1000.0},
                {"Metric": "ETC ($K)", "Scenario": "Simulated", "Value": sim_result.revised_etc / 1000.0},
            ]
        )
        fig_delta = px.bar(
            delta_df,
            x="Metric",
            y="Value",
            color="Scenario",
            barmode="group",
            text_auto=".1f",
            color_discrete_map={"Baseline": "#64748B", "Simulated": "#006666"},
        )
        fig_delta.update_layout(
            template="plotly_white",
            height=290,
            margin=dict(l=20, r=20, t=25, b=20),
            yaxis_title="USD (Thousands)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        )
        st.plotly_chart(fig_delta, width="stretch")

    with st.expander("View All Change Requests & Simulation Methodology"):
        st.markdown(
            """
**PMO CR Simulation Formulas:**
- `Revised BAC = Baseline BAC + Σ(Cost_Impact_USD)`
- `Simulated CPI = EV / (AC + Σ(Cost_Impact_USD))`
- `Simulated SPI = EV / (PV + Σ(Schedule_Impact_Days) × Daily_PV_Rate)`
- `Revised EAC = AC + (Revised_BAC - EV) / Baseline_CPI`
- `Revised Go-Live = Forecast_GoLive + Σ(Schedule_Impact_Days)`
            """
        )
        st.dataframe(cr_df, width="stretch", hide_index=True)


# ===========================================================================
# MODULE 4: Governance Blueprint & Executive Reporting
# ===========================================================================
with tab4:
    g_col, exp_col = st.columns([1.35, 1.0])

    with g_col:
        st.markdown('<div class="section-title">Change Control Board (CCB) &amp; Cutover Rollback Governance</div>', unsafe_allow_html=True)
        mmd_path = ASSETS_DIR / "governance_workflow.mmd"
        mmd_code = mmd_path.read_text(encoding="utf-8") if mmd_path.exists() else "flowchart TD\n  A[No workflow found]"

        mermaid_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    margin: 0;
                    padding: 12px;
                    background: #FFFFFF;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                }}
                .mermaid {{
                    display: flex;
                    justify-content: center;
                }}
            </style>
            <script type="module">
                import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
                mermaid.initialize({{ startOnLoad: true, theme: 'base', securityLevel: 'loose' }});
            </script>
        </head>
        <body>
            <pre class="mermaid">
{html.escape(mmd_code)}
            </pre>
        </body>
        </html>
        """
        st.iframe(mermaid_html, height=580)
        with st.expander("View Mermaid Source (`assets/governance_workflow.mmd`)"):
            st.code(mmd_code, language="mermaid")

    with exp_col:
        st.markdown('<div class="section-title">1-Click Weekly PMO Executive Status Export</div>', unsafe_allow_html=True)
        active_sim = st.session_state.get("last_sim_result")
        include_sim = st.checkbox("Include Active CR Simulation in Report", value=True, key="exp_inc_sim")
        sim_for_export = active_sim if include_sim else None

        timestamp_slug = datetime.now().strftime("%Y%m%d")
        excel_bytes = export_executive_excel(evm, readiness, phase_df, raid_df, cr_df, sim=sim_for_export)
        csv_bytes = export_executive_csv(evm, readiness, sim=sim_for_export)

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                label="Download Excel Status Report (.xlsx)",
                data=excel_bytes,
                file_name=f"PMO_Executive_Status_Report_{timestamp_slug}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
                type="primary",
            )
        with dl2:
            st.download_button(
                label="Download Summary (.csv)",
                data=csv_bytes,
                file_name=f"PMO_Executive_Summary_{timestamp_slug}.csv",
                mime="text/csv",
                width="stretch",
            )

        st.markdown("#### Executive Report Preview")
        preview_df = build_executive_summary_df(evm, readiness, sim=sim_for_export)
        st.dataframe(preview_df, width="stretch", height=460, hide_index=True)
