"""Deterministic generator for the IT Transition & EVM Command Center dataset.

Creates the four normalized CSV files and the combined multi-tab
``IT_Transition_Master_Data.xlsx`` workbook inside ``data/``.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def build_schedule_df() -> pd.DataFrame:
    rows = [
        # Phase 1: Initiation (BAC = $90,000 | PV = $90,000 | EV = $90,000 | AC = $88,000)
        ("WBS-1.1", "Initiation", "Program Charter & Steering Committee Setup", "Business", "2026-08-03", "2026-08-14", "2026-08-03", "2026-08-14", 20000, 20000, 20000, 19500, 100, True, "Completed"),
        ("WBS-1.2", "Initiation", "Legacy CRM/ERP System Discovery & Inventory", "IT", "2026-08-03", "2026-08-21", "2026-08-03", "2026-08-21", 30000, 30000, 30000, 29500, 100, True, "Completed"),
        ("WBS-1.3", "Initiation", "Vendor SOW & Cloud Environment Licensing", "Vendor", "2026-08-10", "2026-08-28", "2026-08-10", "2026-08-28", 22000, 22000, 22000, 21500, 100, False, "Completed"),
        ("WBS-1.4", "Initiation", "Security & Compliance Baseline Assessment", "Security", "2026-08-12", "2026-08-28", "2026-08-12", "2026-08-28", 18000, 18000, 18000, 17500, 100, False, "Completed"),

        # Phase 2: Design (BAC = $160,000 | PV = $160,000 | EV = $160,000 | AC = $162,000)
        ("WBS-2.1", "Design", "Target Enterprise Data Model & MDM Schema", "IT", "2026-08-31", "2026-09-18", "2026-08-31", "2026-09-18", 38000, 38000, 38000, 39000, 100, True, "Completed"),
        ("WBS-2.2", "Design", "ERP-to-CRM Order & Billing API Architecture", "IT", "2026-08-31", "2026-09-25", "2026-08-31", "2026-09-25", 42000, 42000, 42000, 44000, 100, True, "Completed"),
        ("WBS-2.3", "Design", "SSO, RBAC & Segregation of Duties (SoD) Matrix", "Security", "2026-09-02", "2026-09-21", "2026-09-02", "2026-09-21", 28000, 28000, 28000, 27500, 100, False, "Completed"),
        ("WBS-2.4", "Design", "Future-State Quote-to-Cash Process Blueprint", "Business", "2026-09-04", "2026-09-25", "2026-09-04", "2026-09-25", 30000, 30000, 30000, 30000, 100, True, "Completed"),
        ("WBS-2.5", "Design", "UAT Strategy & Automated Test Harness Design", "QA", "2026-09-07", "2026-09-25", "2026-09-07", "2026-09-25", 22000, 22000, 22000, 21500, 100, False, "Completed"),

        # Phase 3: Build & Integration (BAC = $420,000 | PV = $420,000 | EV = $392,000 | AC = $424,000)
        ("WBS-3.1", "Build & Integration", "Cloud CRM Core Configuration & Workflows", "Vendor", "2026-09-28", "2026-10-23", "2026-09-28", "2026-10-23", 65000, 65000, 65000, 66000, 100, True, "Completed"),
        ("WBS-3.2", "Build & Integration", "ERP General Ledger & Tax Engine Connector", "IT", "2026-09-28", "2026-11-06", "2026-09-29", "2026-12-10", 75000, 75000, 60000, 78000, 80, True, "Delayed"),
        ("WBS-3.3", "Build & Integration", "Bi-Directional Order Sync Middleware (MuleSoft)", "IT", "2026-10-05", "2026-11-06", "2026-10-06", "2026-12-14", 70000, 70000, 57000, 74000, 81, True, "Delayed"),
        ("WBS-3.4", "Build & Integration", "ETL Pipelines: Customer, Vendor & Item Master", "IT", "2026-10-05", "2026-11-02", "2026-10-05", "2026-11-02", 55000, 55000, 55000, 54000, 100, False, "Completed"),
        ("WBS-3.5", "Build & Integration", "SSO SAML 2.0 & Privileged Access Controls", "Security", "2026-10-12", "2026-11-04", "2026-10-12", "2026-11-04", 40000, 40000, 40000, 39000, 100, False, "Completed"),
        ("WBS-3.6", "Build & Integration", "Automated Regression & API Contract Suite", "QA", "2026-10-14", "2026-11-06", "2026-10-14", "2026-11-06", 45000, 45000, 45000, 44000, 100, False, "Completed"),
        ("WBS-3.7", "Build & Integration", "Legacy Site Archive & Read-Only Reporting Lake", "Vendor", "2026-10-12", "2026-11-06", "2026-10-12", "2026-11-06", 35000, 35000, 35000, 34500, 100, False, "Completed"),
        ("WBS-3.8", "Build & Integration", "Custom Analytics Dashboards & Executive KPIs", "Business", "2026-10-19", "2026-11-06", "2026-10-19", "2026-11-06", 35000, 35000, 35000, 34500, 100, False, "Completed"),

        # Phase 4: UAT (BAC = $250,000 | PV = $150,000 | EV = $104,000 | AC = $122,000) - Status Date: 2026-12-02
        ("WBS-4.1", "UAT", "Mock Data Migration #1 & GL Reconciliation", "IT", "2026-11-09", "2026-11-20", "2026-11-09", "2026-11-22", 40000, 40000, 40000, 42000, 100, True, "Completed"),
        ("WBS-4.2", "UAT", "End-to-End Quote-to-Cash UAT Cycle 1", "QA", "2026-11-16", "2026-12-04", "2026-11-18", "2026-12-18", 50000, 45000, 30000, 38000, 60, True, "At Risk"),
        ("WBS-4.3", "UAT", "API Integration Load & Failover Stress Test", "QA", "2026-11-23", "2026-12-11", "2026-11-25", "2026-12-24", 45000, 30000, 13500, 18500, 30, True, "At Risk"),
        ("WBS-4.4", "UAT", "Security Penetration Test & SoD Audit", "Security", "2026-11-23", "2026-12-11", "2026-11-24", "2026-12-14", 35000, 20000, 14000, 16000, 40, False, "In Progress"),
        ("WBS-4.5", "UAT", "Mock Data Migration #2 & Delta Capture Dry Run", "IT", "2026-11-26", "2026-12-15", "2026-11-27", "2026-12-28", 40000, 15000, 6500, 7500, 16, True, "In Progress"),
        ("WBS-4.6", "UAT", "Business Process Owner (BPO) UAT Sign-Off", "Business", "2026-12-14", "2026-12-18", "", "2027-01-01", 40000, 0, 0, 0, 0, True, "Not Started"),

        # Phase 5: Cutover (BAC = $160,000 | PV = $0 | EV = $0 | AC = $0)
        ("WBS-5.1", "Cutover", "Production Blackout & Final Delta Data Load", "IT", "2026-12-21", "2027-01-04", "", "2027-01-18", 50000, 0, 0, 0, 0, True, "Not Started"),
        ("WBS-5.2", "Cutover", "DNS Cutover, SSO Activation & Firewall Switch", "Security", "2027-01-04", "2027-01-08", "", "2027-01-22", 35000, 0, 0, 0, 0, True, "Not Started"),
        ("WBS-5.3", "Cutover", "Post-Cutover Smoke Test & Financial GL Tie-Out", "QA", "2027-01-08", "2027-01-13", "", "2027-01-27", 45000, 0, 0, 0, 0, True, "Not Started"),
        ("WBS-5.4", "Cutover", "Go-Live Executive Gate & Legacy Decommission", "Business", "2027-01-13", "2027-01-15", "", "2027-01-29", 30000, 0, 0, 0, 0, True, "Not Started"),

        # Phase 6: Hypercare (BAC = $120,000 | PV = $0 | EV = $0 | AC = $0)
        ("WBS-6.1", "Hypercare", "24/7 Hypercare Command Center & T1/T2/T3 Triage", "Vendor", "2027-01-16", "2027-01-29", "", "2027-02-12", 50000, 0, 0, 0, 0, False, "Not Started"),
        ("WBS-6.2", "Hypercare", "First Month-End Financial Close & Pipeline Audit", "Business", "2027-01-18", "2027-01-29", "", "2027-02-12", 40000, 0, 0, 0, 0, True, "Not Started"),
        ("WBS-6.3", "Hypercare", "ITIL Service Desk BAU Handover & CMDB Closure", "IT", "2027-01-22", "2027-01-29", "", "2027-02-12", 30000, 0, 0, 0, 0, False, "Not Started"),
    ]
    columns = [
        "Task_ID",
        "Phase",
        "Task_Name",
        "Owner_Team",
        "Baseline_Start",
        "Baseline_End",
        "Actual_Start",
        "Forecast_End",
        "Budget_BAC",
        "Planned_Value_PV",
        "Earned_Value_EV",
        "Actual_Cost_AC",
        "Percent_Complete",
        "Is_Critical_Path",
        "Status",
    ]
    return pd.DataFrame(rows, columns=columns)


def build_cutover_df() -> pd.DataFrame:
    rows = [
        # Infrastructure (5 items)
        ("CHK-01", "Infrastructure", "Production & DR Cloud Environments Load-Tested", "M. Chen (Cloud Ops)", "P1-Blocker", "2026-12-10", "Completed", True),
        ("CHK-02", "Infrastructure", "DNS TTL Lowered & Cutover Traffic Routing Verified", "M. Chen (Cloud Ops)", "P2-High", "2026-12-16", "Completed", False),
        ("CHK-03", "Infrastructure", "MuleSoft API Gateway Auto-Scaling & Failover Config", "R. Patel (Integration)", "P1-Blocker", "2026-12-14", "In Progress", True),
        ("CHK-04", "Infrastructure", "ITIL CMDB Configuration Items & Service Map Updated", "S. Rao (ITSM)", "P3-Medium", "2026-12-18", "Pending", False),
        ("CHK-05", "Infrastructure", "Automated Legacy Snapshot & Rollback Script Tested", "M. Chen (Cloud Ops)", "P1-Blocker", "2026-12-15", "Completed", True),

        # Data Migration (5 items)
        ("CHK-06", "Data Migration", "Customer & Vendor Master Data Deduplication Complete", "A. Gomez (Data Lead)", "P1-Blocker", "2026-12-05", "Completed", True),
        ("CHK-07", "Data Migration", "Mock Migration #2 Financial GL Balance Tie-Out (100%)", "A. Gomez (Data Lead)", "P1-Blocker", "2026-12-15", "In Progress", True),
        ("CHK-08", "Data Migration", "Open Sales Orders & AR/AP Delta Capture Script Validated", "A. Gomez (Data Lead)", "P1-Blocker", "2026-12-16", "Completed", True),
        ("CHK-09", "Data Migration", "Historical 5-Year Invoice Archive Indexed in Read-Only Lake", "D. Brooks (Vendor)", "P2-High", "2026-12-18", "Completed", False),
        ("CHK-10", "Data Migration", "Data Freeze & Blackout Window Cutover Runbook Timed (<6h)", "A. Gomez (Data Lead)", "P2-High", "2026-12-17", "In Progress", True),

        # Security & Compliance (4 items)
        ("CHK-11", "Security & Compliance", "SSO SAML 2.0 & MFA Enforced for 100% Provisioned Users", "L. Vance (InfoSec)", "P1-Blocker", "2026-12-08", "Completed", True),
        ("CHK-12", "Security & Compliance", "SOX Segregation of Duties (SoD) Matrix Audited & Cleared", "L. Vance (InfoSec)", "P1-Blocker", "2026-12-12", "Completed", True),
        ("CHK-13", "Security & Compliance", "External Penetration Test High/Critical Findings Remediated", "L. Vance (InfoSec)", "P2-High", "2026-12-14", "In Progress", True),
        ("CHK-14", "Security & Compliance", "PII Encryption-at-Rest & GDPR Retention Policy Verified", "L. Vance (InfoSec)", "P2-High", "2026-12-11", "Completed", False),

        # QA/UAT (4 items)
        ("CHK-15", "QA/UAT", "ERP-to-CRM Order Sync API Zero P1/P2 Defects Certified", "K. Nair (QA Lead)", "P1-Blocker", "2026-12-12", "Blocked", True),
        ("CHK-16", "QA/UAT", "Quote-to-Cash End-to-End UAT Regression (98%+ Pass Rate)", "K. Nair (QA Lead)", "P1-Blocker", "2026-12-16", "In Progress", True),
        ("CHK-17", "QA/UAT", "Peak Load Simulation (5,000 Concurrent Orders/Hr < 400ms)", "K. Nair (QA Lead)", "P2-High", "2026-12-17", "Pending", True),
        ("CHK-18", "QA/UAT", "Post-Cutover Production Smoke Test Checklist Approved", "K. Nair (QA Lead)", "P3-Medium", "2026-12-18", "Completed", False),

        # Business Sign-off (4 items)
        ("CHK-19", "Business Sign-off", "VP Finance & Controller Sign-Off on Tax & GL Mapping", "E. Thornton (Finance)", "P1-Blocker", "2026-12-18", "Pending", True),
        ("CHK-20", "Business Sign-off", "Sales Operations Super-User Training (>95% Completion)", "J. Miller (Biz Ops)", "P2-High", "2026-12-14", "Completed", False),
        ("CHK-21", "Business Sign-off", "Hypercare 24/7 War Room Roster & Escalation SLA Signed", "S. Rao (ITSM)", "P2-High", "2026-12-15", "Completed", True),
        ("CHK-22", "Business Sign-off", "Customer & Vendor Blackout Window Notice Dispatched", "J. Miller (Biz Ops)", "P3-Medium", "2026-12-18", "Pending", False),
    ]
    columns = [
        "Item_ID",
        "Workstream",
        "Checklist_Item",
        "Owner",
        "Priority",
        "Target_Date",
        "Status",
        "Signoff_Required",
    ]
    return pd.DataFrame(rows, columns=columns)


def build_raid_df() -> pd.DataFrame:
    rows = [
        ("RAID-01", "Issue", "ERP-to-CRM Order Sync API intermittent timeout under multi-line tax payloads causing UAT Cycle 1 backlog.", "UAT", "Critical", 5, 5, "R. Patel (Integration)", "Deploy async retry queue + tax payload caching patch; pair vendor architect with core IT.", "Escalated"),
        ("RAID-02", "Issue", "Legacy tax code discrepancy between EU VAT table and cloud ERP connector affecting 3.2% of test invoices.", "Build & Integration", "High", 4, 4, "E. Thornton (Finance)", "Reconcile EU VAT lookup mapping with Finance Controller and re-run automated billing suite.", "Open"),
        ("RAID-03", "Risk", "Mock Migration #2 delta capture window could exceed the 6-hour weekend blackout SLA if open order volume spikes.", "Cutover", "Critical", 4, 5, "A. Gomez (Data Lead)", "Pre-stage static master tables 48h prior and parallelize delta ETL worker threads.", "Open"),
        ("RAID-04", "Risk", "Key MuleSoft integration architect scheduled for holiday leave during Dec 24–Jan 2 cutover rehearsal.", "Cutover", "High", 3, 4, "S. Rao (ITSM)", "Cross-train backup senior developer and secure vendor on-call retainer through Hypercare.", "Mitigated"),
        ("RAID-05", "Dependency", "Cutover DNS and firewall cutover depends on external ISP circuit BGP propagation SLA (24h lead).", "Cutover", "High", 3, 4, "M. Chen (Cloud Ops)", "Submit ISP change ticket 10 business days ahead and validate secondary VPN tunnel.", "Open"),
        ("RAID-06", "Issue", "Penetration test flagged legacy OAuth token refresh expiry exceeding 8-hour enterprise security policy.", "UAT", "Medium", 3, 3, "L. Vance (InfoSec)", "Tighten token TTL to 60 minutes with silent refresh rotation before UAT sign-off.", "Open"),
        ("RAID-07", "Risk", "BPO UAT sign-off delayed if Cycle 1 critical defects are not closed by Dec 14.", "UAT", "Critical", 4, 5, "J. Miller (Biz Ops)", "Run daily 8:30 AM defect triage war-room and pre-approve compensating manual workarounds for P3s.", "Escalated"),
        ("RAID-08", "Assumption", "Legacy ERP remains in read-only archive mode for 90 days post-cutover for audit lookups.", "Hypercare", "Low", 2, 3, "M. Chen (Cloud Ops)", "Confirm archive licensing extension with vendor through Q1 2027.", "Mitigated"),
        ("RAID-09", "Dependency", "VP Finance sign-off requires 100% general ledger trial balance match on Mock Migration #2.", "UAT", "High", 4, 4, "E. Thornton (Finance)", "Schedule joint Finance + Data Engineering reconciliation workshop immediately post-Mock #2.", "Open"),
        ("RAID-10", "Risk", "Hypercare Tier-1 service desk ticket surge >200 tickets/day in Week 1 post-Go-Live.", "Hypercare", "Medium", 4, 3, "S. Rao (ITSM)", "Deploy 18 trained super-users across regional sales floors and publish quick-reference job aids.", "Mitigated"),
        ("RAID-11", "Issue", "Duplicate customer records (1,420 legacy accounts) detected in EMEA CRM import staging table.", "Build & Integration", "Medium", 3, 3, "A. Gomez (Data Lead)", "Apply fuzzy-match survivorship rules and send exception list to EMEA Sales Ops for merge.", "Mitigated"),
        ("RAID-12", "Risk", "Unplanned scope creep from regional sales directors requesting custom commission reports before Go-Live.", "UAT", "High", 4, 4, "J. Miller (Biz Ops)", "Enforce strict CCB freeze; defer non-critical reporting enhancements to Phase 2 backlog.", "Open"),
        ("RAID-13", "Assumption", "All 1,850 end users complete mandatory SSO enrollment and role training prior to Dec 18.", "Cutover", "Medium", 3, 4, "L. Vance (InfoSec)", "Track LMS completion daily and auto-escalate incomplete users to department VPs.", "Open"),
        ("RAID-14", "Dependency", "External payment gateway sandbox parity upgrade required from third-party processor before load test.", "UAT", "High", 3, 4, "D. Brooks (Vendor)", "Escalate via vendor account executive; confirm sandbox upgrade window Dec 4.", "Open"),
        ("RAID-15", "Risk", "Rollback execution exceeding 4-hour recovery point objective (RPO) if schema triggers fail.", "Cutover", "High", 2, 5, "M. Chen (Cloud Ops)", "Validated snapshot restore in staging DR drill (2h 15m achieved); automate DNS revert.", "Mitigated"),
        ("RAID-16", "Issue", "Sandbox test data refresh overwritten QA regression scripts due to uncoordinated CI/CD deploy.", "Build & Integration", "Low", 2, 2, "K. Nair (QA Lead)", "Lock QA branch permissions and store synthetic test fixtures in version-controlled repo.", "Mitigated"),
        ("RAID-17", "Dependency", "ITIL CMDB asset sync depends on ServiceNow discovery agent deployment on new cloud nodes.", "Hypercare", "Low", 2, 2, "S. Rao (ITSM)", "Include ServiceNow MID server validation in pre-cutover infrastructure checklist.", "Open"),
        ("RAID-18", "Risk", "Quarter-end financial close blackout conflict if Go-Live slips past Jan 29.", "Cutover", "Critical", 3, 5, "E. Thornton (Finance)", "Maintain strict weekly EVM SPI tracking and trigger contingency weekend cutover if SPI < 0.88.", "Open"),
    ]
    columns = [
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
    ]
    return pd.DataFrame(rows, columns=columns)


def build_change_requests_df() -> pd.DataFrame:
    rows = [
        ("CR-101", "Async Retry Queue & Tax Cache for Order Sync API", "IT Integration Lead", "Build & Integration", 38000, 5, "Pending CCB", "High", "Re-architect synchronous ERP-to-CRM order sync to event-driven retry queue to resolve UAT timeout bottleneck."),
        ("CR-102", "Automated EU Multi-Entity VAT Reconciliation Engine", "VP Finance", "UAT", 45000, 7, "Pending CCB", "Critical", "Add automated cross-border VAT ruleset and GL audit report required for EMEA statutory compliance."),
        ("CR-103", "Extended 24/7 Vendor Hypercare Staffing (+2 Weeks)", "ITSM Service Lead", "Hypercare", 28000, 0, "Pending CCB", "Medium", "Retain two Tier-3 vendor integration engineers on standby for an additional 14 days post-Go-Live."),
        ("CR-104", "Parallelized Delta ETL Worker Cluster for Cutover", "Data Migration Lead", "Cutover", 18500, -3, "Pending CCB", "Low", "Provision temporary high-memory Spark cluster during cutover weekend to compress data load window by 3 days."),
        ("CR-105", "Enterprise SSO SAML 2.0 Hardware MFA Enforcement", "CISO / InfoSec", "Design", 24000, 3, "Approved", "Medium", "Approved baseline addition for FIDO2 hardware key enforcement across privileged ERP admin roles."),
        ("CR-106", "Legacy 5-Year Invoice Read-Only Lake Indexing", "Compliance Officer", "Build & Integration", 32000, 4, "Approved", "Low", "Approved regulatory retention scope to preserve 5 years of historical invoices in searchable cloud lake."),
        ("CR-107", "Custom Regional Sales Gamification Leaderboard", "EMEA Sales Director", "UAT", 52000, 10, "Rejected", "High", "Rejected by CCB during pre-cutover scope freeze; deferred to Post-Go-Live Phase 2 release backlog."),
    ]
    columns = [
        "CR_ID",
        "Title",
        "Requested_By",
        "Linked_Phase",
        "Cost_Impact_USD",
        "Schedule_Impact_Days",
        "Status",
        "Risk_Level",
        "Description",
    ]
    return pd.DataFrame(rows, columns=columns)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    schedule_df = build_schedule_df()
    cutover_df = build_cutover_df()
    raid_df = build_raid_df()
    cr_df = build_change_requests_df()

    schedule_df.to_csv(DATA_DIR / "project_schedule_evm.csv", index=False)
    cutover_df.to_csv(DATA_DIR / "cutover_checklist.csv", index=False)
    raid_df.to_csv(DATA_DIR / "raid_log.csv", index=False)
    cr_df.to_csv(DATA_DIR / "change_requests.csv", index=False)

    xlsx_path = DATA_DIR / "IT_Transition_Master_Data.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        schedule_df.to_excel(writer, sheet_name="Schedule_EVM", index=False)
        cutover_df.to_excel(writer, sheet_name="Cutover_Checklist", index=False)
        raid_df.to_excel(writer, sheet_name="RAID_Log", index=False)
        cr_df.to_excel(writer, sheet_name="Change_Requests", index=False)

        for sheet_name, df in [
            ("Schedule_EVM", schedule_df),
            ("Cutover_Checklist", cutover_df),
            ("RAID_Log", raid_df),
            ("Change_Requests", cr_df),
        ]:
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"
            for idx, col in enumerate(df.columns, start=1):
                col_max = df[col].fillna("").astype(str).str.len().max() if not df.empty else 0
                max_len = max(len(str(col)), int(col_max) if pd.notna(col_max) else 0) + 3
                ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = min(max_len, 48)

    print("Generated CSVs and IT_Transition_Master_Data.xlsx successfully.")
    print(f"Tasks: {len(schedule_df)}, Checklist: {len(cutover_df)}, RAID: {len(raid_df)}, CRs: {len(cr_df)}")
    pv = schedule_df["Planned_Value_PV"].sum()
    ev = schedule_df["Earned_Value_EV"].sum()
    ac = schedule_df["Actual_Cost_AC"].sum()
    bac = schedule_df["Budget_BAC"].sum()
    print(f"BAC=${bac:,.0f} | PV=${pv:,.0f} | EV=${ev:,.0f} | AC=${ac:,.0f} | SPI={ev/pv:.4f} | CPI={ev/ac:.4f}")


if __name__ == "__main__":
    main()
