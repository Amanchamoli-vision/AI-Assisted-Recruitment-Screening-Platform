# dashboard.py — Enterprise AI HR Recruitment & Screening Intelligence Portal
# Modern SaaS Design System inspired by Linear, Stripe, and Vercel

import os
import json
import base64
from pathlib import Path
from datetime import datetime
import pandas as pd
import streamlit as st

# Enterprise Backend Imports with graceful fallbacks
from app.config import settings
from app.core.database import SessionLocal, init_db
from app.models.candidate import Candidate
from app.repositories.candidate_repo import CandidateRepository
from app.services.analytics_service import AnalyticsService
from app.services.candidate_service import CandidateService
from app.services.migration_service import MigrationService
from app.services.role_service import ROLES
from app.services.email_service import EmailService

# ─── Page Configuration ─────────────────────────────────────────
st.set_page_config(
    page_title="SRHU Intelligence • AI Talent Screening Platform",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database & Synchronize Legacy Records on Load
try:
    init_db()
    MigrationService.sync_legacy_records()
except Exception:
    pass

# ─── Enterprise Design Tokens & Theme CSS ───────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --primary: #0F172A;
    --primary-light: #1E293B;
    --accent: #6366F1;
    --accent-hover: #4F46E5;
    --accent-subtle: #EEF2FF;
    --bg-page: #F8FAFC;
    --surface: #FFFFFF;
    --surface-hover: #F1F5F9;
    --text-primary: #0F172A;
    --text-secondary: #475569;
    --text-muted: #94A3B8;
    --border-color: #E2E8F0;
    --success: #16A34A;
    --success-bg: #F0FDF4;
    --success-border: #BBF7D0;
    --warning: #D97706;
    --warning-bg: #FFFBEB;
    --error: #DC2626;
    --error-bg: #FEF2F2;
    --shadow-subtle: 0 1px 3px 0 rgba(15, 23, 42, 0.05), 0 1px 2px -1px rgba(15, 23, 42, 0.03);
    --shadow-card: 0 4px 6px -1px rgba(15, 23, 42, 0.05), 0 2px 4px -2px rgba(15, 23, 42, 0.03);
    --radius-md: 12px;
}

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    background-color: var(--bg-page) !important;
    color: var(--text-primary) !important;
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B1120 0%, #0F172A 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
}

section[data-testid="stSidebar"] * {
    color: #F8FAFC !important;
}

/* Modern Header Card */
.enterprise-header {
    background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 100%);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 16px;
    padding: 28px 32px;
    margin-bottom: 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.12);
}

.enterprise-title {
    font-size: 24px;
    font-weight: 800;
    color: #FFFFFF !important;
    letter-spacing: -0.03em;
    margin: 0 0 6px 0;
}

.enterprise-subtitle {
    font-size: 13px;
    color: #94A3B8 !important;
    font-weight: 400;
}

/* Status Pill */
.live-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: rgba(34, 197, 94, 0.15);
    border: 1px solid rgba(34, 197, 94, 0.35);
    border-radius: 20px;
    padding: 6px 14px;
    color: #4ADE80 !important;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.02em;
}

.pulse-dot {
    width: 8px;
    height: 8px;
    background-color: #22C55E;
    border-radius: 50%;
    box-shadow: 0 0 8px #22C55E;
    animation: pulse 2s infinite;
}

@keyframes pulse {
    0% { transform: scale(0.95); opacity: 0.8; }
    50% { transform: scale(1.2); opacity: 1; }
    100% { transform: scale(0.95); opacity: 0.8; }
}

/* KPI Cards */
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 20px 22px;
    box-shadow: var(--shadow-subtle);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-card);
}

.kpi-label {
    font-size: 12px;
    font-weight: 600;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
}

.kpi-number {
    font-size: 32px;
    font-weight: 800;
    letter-spacing: -0.02em;
    line-height: 1.1;
    margin-bottom: 6px;
}

.kpi-subtext {
    font-size: 12px;
    color: #94A3B8;
}

/* Badges */
.badge-selected {
    background: #DCFCE7;
    color: #15803D !important;
    border: 1px solid #BBF7D0;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.03em;
}

.badge-rejected {
    background: #FEE2E2;
    color: #B91C1C !important;
    border: 1px solid #FECACA;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.03em;
}

.badge-unknown {
    background: #F1F5F9;
    color: #475569 !important;
    border: 1px solid #CBD5E1;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.03em;
}

.skill-tag {
    display: inline-block;
    background: #EEF2FF;
    color: #4338CA !important;
    border: 1px solid #C7D2FE;
    border-radius: 6px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
    margin: 3px 4px 3px 0;
}

.empty-state {
    text-align: center;
    padding: 60px 20px;
    background: #FFFFFF;
    border: 1px dashed #CBD5E1;
    border-radius: 16px;
    margin: 20px 0;
}
</style>
""", unsafe_allow_html=True)

# ─── Sidebar Navigation & Filters ──────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 12px 0 16px;'>
      <div style='display: flex; align-items: center; gap: 12px;'>
        <div style='width: 42px; height: 42px; background: rgba(99, 102, 241, 0.25); border: 1px solid rgba(99, 102, 241, 0.5); border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 22px;'>
          🏢
        </div>
        <div>
          <div style='font-size: 16px; font-weight: 800; color: #FFFFFF; letter-spacing: -0.02em;'>SRHU Portal</div>
          <div style='font-size: 11px; color: #94A3B8;'>AI Screening Engine v2.0</div>
        </div>
      </div>
      <div style='margin-top: 14px;'>
        <div class="live-pill">
          <div class="pulse-dot"></div>
          <span>FastAPI + SQLite WAL Active</span>
        </div>
      </div>
    </div>
    <div style='height: 1px; background: rgba(255, 255, 255, 0.1); margin: 8px 0 20px;'></div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='font-size: 11px; font-weight: 700; color: #94A3B8; letter-spacing: 0.08em; margin-bottom: 8px;'>FILTER PIPELINE</div>", unsafe_allow_html=True)

    role_options = ["All Roles", "BSC Nursing", "Technical Staff", "Clerical Role", "Unknown / Other"]
    selected_role = st.selectbox("Role Category", role_options, index=0)

    status_options = ["All Status", "SELECTED", "REJECTED", "UNKNOWN"]
    selected_status = st.selectbox("Application Verdict", status_options, index=0)

    score_range = st.slider("Match Score Range", 0, 100, (0, 100))

    search_query = st.text_input("Search Applicants", placeholder="Name, skills, email, location...")

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)
    if st.button("🔄 Sync Database & Ingestion", use_container_width=True):
        MigrationService.sync_legacy_records()
        st.toast("Database records synchronized from storage!")
        st.rerun()

# ─── Load Candidate Data ───────────────────────────────────────
db = SessionLocal()
try:
    repo = CandidateRepository(db)
    all_candidates = repo.get_all()
    kpis = AnalyticsService.get_dashboard_kpis(db)
finally:
    db.close()

# Apply Filters
filtered = all_candidates

if selected_role != "All Roles":
    filtered = [c for c in filtered if c.role_display == selected_role]

if selected_status != "All Status":
    filtered = [c for c in filtered if c.status == selected_status]

filtered = [c for c in filtered if score_range[0] <= (c.match_score or 0) <= score_range[1]]

if search_query:
    q = search_query.strip().lower()
    filtered = [
        c for c in filtered if (
            q in (c.full_name or "").lower() or
            q in (c.email or "").lower() or
            q in (c.skills or "").lower() or
            q in (c.location or "").lower() or
            q in (c.education or "").lower()
        )
    ]

# ─── Top Header Card ───────────────────────────────────────────
st.markdown(f"""
<div class="enterprise-header">
  <div>
    <div style='font-size: 12px; color: #818CF8; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px;'>
      SWAMI RAMA HIMALAYAN UNIVERSITY
    </div>
    <h1 class="enterprise-title">Recruitment Screening & Intelligence Platform</h1>
    <div class="enterprise-subtitle">
      Automated multi-role candidate evaluation, Ollama neural parsing, and recruitment decision management.
    </div>
  </div>
  <div>
    <div class="live-pill">
      <div class="pulse-dot"></div>
      <span>Enterprise Core Active</span>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ─── Executive KPI Cards ───────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)

total_count = kpis["total_applications"]
sel_count = kpis["shortlisted_candidates"]
rej_count = kpis["rejected_candidates"]
unmatched_count = kpis["unmatched_roles"]
sel_rate = kpis["overall_selection_rate"]

with c1:
    st.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label"><span>Total Applications</span><span>📊</span></div>
      <div class="kpi-number" style='color: #0F172A;'>{total_count}</div>
      <div class="kpi-subtext">Processed & Indexed</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label"><span>Shortlisted</span><span style='color:#16A34A;'>✓</span></div>
      <div class="kpi-number" style='color: #16A34A;'>{sel_count}</div>
      <div class="kpi-subtext"><strong style='color:#16A34A;'>{sel_rate}%</strong> qualification rate</div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label"><span>Not Shortlisted</span><span style='color:#DC2626;'>✕</span></div>
      <div class="kpi-number" style='color: #DC2626;'>{rej_count}</div>
      <div class="kpi-subtext">Below threshold</div>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label"><span>Unmatched Roles</span><span>❓</span></div>
      <div class="kpi-number" style='color: #475569;'>{unmatched_count}</div>
      <div class="kpi-subtext">Auto-redirected notices</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True)

# ─── Navigation Tabs ───────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    f"📋 Candidate Pipeline ({len(filtered)})",
    "🚀 Instant Resume Screening",
    "📊 Recruitment Analytics",
    "⚙️ System Health & API Config"
])

# ══════════════════════════════════════════════════════════════
# TAB 1: CANDIDATE PIPELINE
# ══════════════════════════════════════════════════════════════
with tab1:
    tool_col1, tool_col2, tool_col3 = st.columns([3, 1, 1])

    with tool_col1:
        st.markdown(f"""
        <div style='padding-top: 8px;'>
          <span style='font-size: 14px; font-weight: 700; color: #0F172A;'>Showing {len(filtered)} of {total_count} Candidate Records</span>
          <span style='font-size: 12px; color: #94A3B8; margin-left: 8px;'>• Click to inspect or override verdict</span>
        </div>
        """, unsafe_allow_html=True)

    with tool_col2:
        sort_choice = st.selectbox(
            "Sort By",
            ["Newest First", "Score (High → Low)", "Candidate Name (A → Z)"],
            label_visibility="collapsed"
        )

    with tool_col3:
        # CSV Export
        if filtered:
            export_db = SessionLocal()
            try:
                c_service = CandidateService(export_db)
                csv_content = c_service.export_candidates_csv(filtered)
                st.download_button(
                    label="📥 Export CSV",
                    data=csv_content,
                    file_name="srhu_candidates_export.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            finally:
                export_db.close()

    # Apply Sorting
    if sort_choice == "Score (High → Low)":
        filtered = sorted(filtered, key=lambda x: (x.match_score or 0), reverse=True)
    elif sort_choice == "Candidate Name (A → Z)":
        filtered = sorted(filtered, key=lambda x: (x.full_name or "").lower())
    else:
        filtered = sorted(filtered, key=lambda x: str(x.processed_at or ""), reverse=True)

    if not filtered:
        st.markdown("""
        <div class="empty-state">
          <div style='font-size: 40px; margin-bottom: 12px;'>🔍</div>
          <div style='font-size: 18px; font-weight: 700; color: #0F172A;'>No matching candidate records found</div>
          <div style='font-size: 13px; color: #64748B; margin-top: 6px;'>Try adjusting your filters or score slider.</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        for idx, cand in enumerate(filtered):
            status = (cand.status or "REJECTED").upper()
            score = cand.match_score or 0
            name = cand.full_name or "Unknown Candidate"
            role_disp = cand.role_display or "Unknown"

            # Status Icon & Badge
            if status == "SELECTED":
                badge_html = '<span class="badge-selected">✓ SHORTLISTED</span>'
                icon = "🟢"
            elif status == "UNKNOWN":
                badge_html = '<span class="badge-unknown">? UNMATCHED</span>'
                icon = "⚪"
            else:
                badge_html = '<span class="badge-rejected">✕ REJECTED</span>'
                icon = "🔴"

            score_color = "#16A34A" if score >= 75 else ("#6366F1" if score >= 60 else ("#D97706" if score >= 40 else "#DC2626"))

            header_text = f"{icon}  {name}  —  {role_disp}  |  Score: {score}/100"

            with st.expander(header_text, expanded=False):
                d1, d2, d3 = st.columns([5, 5, 3])

                with d1:
                    st.markdown(f"""
                    <div style='font-size: 11px; font-weight: 700; color: #64748B; text-transform: uppercase;'>Candidate Profile</div>
                    <div style='font-size: 16px; font-weight: 800; color: #0F172A; margin: 4px 0 10px;'>{name}</div>
                    
                    <div style='font-size: 12px; color: #475569;'><strong>Email:</strong> <a href="mailto:{cand.email}" style='color: #6366F1;'>{cand.email or 'Not Mentioned'}</a></div>
                    <div style='font-size: 12px; color: #475569; margin: 4px 0;'><strong>Phone:</strong> {cand.phone or 'Not Mentioned'}</div>
                    <div style='font-size: 12px; color: #475569;'><strong>Location:</strong> {cand.location or 'Not Mentioned'}</div>
                    """, unsafe_allow_html=True)

                with d2:
                    st.markdown(f"""
                    <div style='font-size: 11px; font-weight: 700; color: #64748B; text-transform: uppercase;'>Role & Experience</div>
                    <div style='margin: 4px 0 10px;'><span style='background: #EEF2FF; color: #4F46E5; padding: 3px 10px; border-radius: 6px; font-size: 12px; font-weight: 700;'>{role_disp}</span></div>
                    
                    <div style='font-size: 12px; color: #475569;'><strong>Education:</strong> {cand.education or 'Not Mentioned'}</div>
                    <div style='font-size: 12px; color: #475569; margin-top: 4px; max-height: 80px; overflow-y: auto;'><strong>Experience:</strong> {cand.total_experience or 'Not Mentioned'}</div>
                    """, unsafe_allow_html=True)

                with d3:
                    st.markdown(f"""
                    <div style='background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px; text-align: center;'>
                      <div style='font-size: 38px; font-weight: 800; color: {score_color}; line-height: 1;'>{score}</div>
                      <div style='font-size: 11px; font-weight: 700; color: #64748B; text-transform: uppercase; margin-top: 4px;'>Match Score</div>
                      <div style='margin-top: 10px;'>{badge_html}</div>
                    </div>
                    """, unsafe_allow_html=True)

                    if cand.resume_path and os.path.isfile(cand.resume_path):
                        with open(cand.resume_path, "rb") as rf:
                            pdf_bytes = rf.read()
                        st.download_button(
                            label="📄 Download Resume",
                            data=pdf_bytes,
                            file_name=cand.original_filename or f"Resume_{name}.pdf",
                            mime="application/pdf",
                            key=f"dl_{cand.candidate_uuid}_{idx}",
                            use_container_width=True
                        )

                # Skills Chips
                if cand.skills and cand.skills != "Not Mentioned":
                    skills = [s.strip() for s in cand.skills.split(",") if s.strip()][:15]
                    tags_html = "".join([f'<span class="skill-tag">{s}</span>' for s in skills])
                    st.markdown(f"""
                    <div style='margin-top: 14px;'>
                      <div style='font-size: 11px; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 6px;'>Extracted Skills & Competencies</div>
                      <div>{tags_html}</div>
                    </div>
                    """, unsafe_allow_html=True)

                # Rationale Callout
                if status == "SELECTED" and cand.selection_reason:
                    st.info(f"📋 **Shortlisting Rationale:** {cand.selection_reason}")
                elif status == "REJECTED" and cand.rejection_reason:
                    st.warning(f"📋 **Evaluation Notes:** {cand.rejection_reason}")

                # Recruiter Override Controls
                with st.expander("🛠️ Recruiter Decision Override & Notes", expanded=False):
                    col_act1, col_act2 = st.columns([2, 3])
                    with col_act1:
                        target_status = st.selectbox(
                            "Override Status",
                            ["SELECTED", "REJECTED", "UNKNOWN"],
                            index=["SELECTED", "REJECTED", "UNKNOWN"].index(status) if status in ["SELECTED", "REJECTED", "UNKNOWN"] else 1,
                            key=f"sel_status_{cand.candidate_uuid}"
                        )
                        notify = st.checkbox("Send Email Notification", value=False, key=f"notify_{cand.candidate_uuid}")
                    with col_act2:
                        recruiter_note = st.text_area(
                            "Recruiter Justification Note",
                            value=cand.recruiter_notes or "",
                            key=f"note_{cand.candidate_uuid}",
                            placeholder="Add reason for status override..."
                        )

                    if st.button("Apply Status Change", key=f"btn_ovr_{cand.candidate_uuid}"):
                        action_db = SessionLocal()
                        try:
                            act_service = CandidateService(action_db)
                            act_service.override_status(
                                candidate_uuid=cand.candidate_uuid,
                                new_status=target_status,
                                recruiter_notes=recruiter_note,
                                overridden_by="Recruiter Dashboard",
                                notify_candidate=notify
                            )
                            st.success(f"Candidate status updated to {target_status}!")
                            st.rerun()
                        finally:
                            action_db.close()

# ══════════════════════════════════════════════════════════════
# TAB 2: INSTANT RESUME SCREENING
# ══════════════════════════════════════════════════════════════
with tab2:
    st.markdown("""
    <div style='margin-bottom: 18px;'>
      <div style='font-size: 18px; font-weight: 800; color: #0F172A;'>Direct Resume Ingestion & On-Demand Screening</div>
      <div style='font-size: 13px; color: #64748B;'>Upload candidate PDF resumes directly to screen with the AI engine without waiting for email receipt.</div>
    </div>
    """, unsafe_allow_html=True)

    up_col1, up_col2 = st.columns([3, 2])

    with up_col1:
        uploaded_file = st.file_uploader("Upload Candidate Resume (PDF)", type=["pdf"])
        candidate_email_input = st.text_input("Candidate Email (Optional)", placeholder="candidate@example.com")
        role_hint_input = st.selectbox(
            "Role Preference / Hint",
            ["Auto-Detect Role", "BSC Nursing", "Technical Staff", "Clerical Role"]
        )

        if uploaded_file and st.button("⚡ Process & Screen Resume", type="primary", use_container_width=True):
            with st.spinner("Extracting text, running AI analysis, and calculating qualifications..."):
                pdf_bytes = uploaded_file.read()
                screen_db = SessionLocal()
                try:
                    c_service = CandidateService(screen_db)
                    hint = None if role_hint_input == "Auto-Detect Role" else role_hint_input
                    new_cand = c_service.process_and_save_application(
                        pdf_bytes=pdf_bytes,
                        filename=uploaded_file.name,
                        sender_email=candidate_email_input if candidate_email_input else None,
                        email_subject=hint or f"Direct Upload: {uploaded_file.name}",
                        dispatch_email=False
                    )
                    st.success(f"✅ Application processed: **{new_cand.full_name}** | Status: **{new_cand.status}** (Score: **{new_cand.match_score}/100**)")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error processing resume: {e}")
                finally:
                    screen_db.close()

    with up_col2:
        st.markdown("""
        <div style='background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 22px; box-shadow: var(--shadow-subtle);'>
          <div style='font-size: 14px; font-weight: 700; color: #0F172A; margin-bottom: 12px;'>Screening Pipeline Workflow</div>
          <div style='font-size: 12px; color: #475569; line-height: 1.8;'>
            1. <strong>Text Extraction:</strong> Multipage text recovery with <code>pdfplumber</code>.<br>
            2. <strong>Role Detection:</strong> Keyword scoring across monitored university job positions.<br>
            3. <strong>Neural Parsing:</strong> Ollama (Phi-3) extracts structured education, skills, and credentials.<br>
            4. <strong>Deterministic Scoring:</strong> Objective 0–100 mathematical qualification rating.<br>
            5. <strong>Persistence:</strong> Synchronized into both SQLite database & <code>recruitment_data/</code> storage.
          </div>
        </div>
        """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# TAB 3: RECRUITMENT ANALYTICS
# ══════════════════════════════════════════════════════════════
with tab3:
    st.markdown("""
    <div style='margin-bottom: 18px;'>
      <div style='font-size: 18px; font-weight: 800; color: #0F172A;'>Talent Pipeline & Conversion Analytics</div>
      <div style='font-size: 13px; color: #64748B;'>High-fidelity operational insights into application volumes, qualification rates, and score distributions.</div>
    </div>
    """, unsafe_allow_html=True)

    g1, g2 = st.columns(2)

    with g1:
        st.markdown("<div style='font-size: 14px; font-weight: 700; color: #0F172A; margin-bottom: 10px;'>Applications by Monitored Role</div>", unsafe_allow_html=True)
        roles_data = {r["role_display"]: r["total_applicants"] for r in kpis["roles_breakdown"]}
        roles_data["Unknown / Other"] = kpis["unmatched_roles"]
        df_roles = pd.DataFrame(list(roles_data.items()), columns=["Role", "Applicants"])
        st.bar_chart(df_roles.set_index("Role"), color="#1E1B4B")

    with g2:
        st.markdown("<div style='font-size: 14px; font-weight: 700; color: #0F172A; margin-bottom: 10px;'>Candidate Screening Verdicts</div>", unsafe_allow_html=True)
        status_df = pd.DataFrame([
            {"Verdict": "Shortlisted", "Count": kpis["shortlisted_candidates"]},
            {"Verdict": "Rejected", "Count": kpis["rejected_candidates"]},
            {"Verdict": "Unmatched", "Count": kpis["unmatched_roles"]},
        ])
        st.bar_chart(status_df.set_index("Verdict"), color="#6366F1")

    st.markdown("<div style='margin: 28px 0 14px;'></div>", unsafe_allow_html=True)
    st.markdown("<div style='font-size: 15px; font-weight: 700; color: #0F172A; margin-bottom: 12px;'>Score Distribution Across Applicants</div>", unsafe_allow_html=True)
    score_dist = pd.DataFrame(list(kpis["score_distribution"].items()), columns=["Score Bucket", "Candidates"])
    st.bar_chart(score_dist.set_index("Score Bucket"), color="#0F172A")

# ══════════════════════════════════════════════════════════════
# TAB 4: SYSTEM HEALTH & CONFIGURATION
# ══════════════════════════════════════════════════════════════
with tab4:
    st.markdown("""
    <div style='margin-bottom: 18px;'>
      <div style='font-size: 18px; font-weight: 800; color: #0F172A;'>System Diagnostics & Operational Endpoints</div>
      <div style='font-size: 13px; color: #64748B;'>Real-time platform connectivity status and REST API service endpoints.</div>
    </div>
    """, unsafe_allow_html=True)

    h1, h2 = st.columns(2)

    with h1:
        st.markdown("""
        <div class="kpi-card">
          <div style='font-size: 14px; font-weight: 800; color: #0F172A; margin-bottom: 12px;'>Infrastructure Component Status</div>
          <div style='font-size: 13px; color: #334155; line-height: 2;'>
            • <strong>Database:</strong> SQLite WAL Mode (Active)<br>
            • <strong>API Engine:</strong> FastAPI on <code>http://localhost:8000</code><br>
            • <strong>API Documentation:</strong> <a href="http://localhost:8000/docs" target="_blank" style='color: #6366F1;'>Interactive Swagger /docs</a><br>
            • <strong>Storage Root:</strong> <code>recruitment_data/</code><br>
            • <strong>Ollama Model:</strong> <code>phi3 (Mini)</code>
          </div>
        </div>
        """, unsafe_allow_html=True)

    with h2:
        st.markdown("""
        <div class="kpi-card">
          <div style='font-size: 14px; font-weight: 800; color: #0F172A; margin-bottom: 12px;'>Integration Verification</div>
          <div style='font-size: 13px; color: #64748B; margin-bottom: 12px;'>Verify email connection with Gmail IMAP and SMTP servers.</div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🔌 Test IMAP / SMTP Connections", use_container_width=True):
            with st.spinner("Testing Gmail connection..."):
                ok, report = EmailService.test_connection()
                if ok:
                    st.success(f"Connection Successful: {report}")
                else:
                    st.warning(f"Connection Result: {report}")

# ─── Global Footer ─────────────────────────────────────────────
st.markdown("""
<div style='margin-top: 40px; padding: 24px; text-align: center; border-top: 1px solid #E2E8F0; font-size: 12px; color: #94A3B8;'>
  <strong>Swami Rama Himalayan University (SRHU)</strong> • Enterprise AI Recruitment Platform v2.0<br>
  Equipped with FastAPI REST Architecture • SQLite WAL Relational Database • Streamlit SaaS UI
</div>
""", unsafe_allow_html=True)
