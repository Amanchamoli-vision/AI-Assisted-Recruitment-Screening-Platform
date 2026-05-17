# dashboard.py — AI HR Recruitment Dashboard (Streamlit)
# Run: streamlit run dashboard.py

import streamlit as st
import json
import os
import pandas as pd
from datetime import datetime
from pathlib import Path

# ─── Page Config ───────────────────────────────────────────────
st.set_page_config(
    page_title="AI HR Recruitment Platform",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.main { background: #f0f2f6; }
.block-container { padding: 1.5rem 2rem; }

.metric-card {
    background: white;
    border-radius: 16px;
    padding: 20px 24px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    border: 1px solid #e8edf2;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
}
.metric-card.total::before    { background: linear-gradient(90deg, #6366f1, #8b5cf6); }
.metric-card.selected::before { background: linear-gradient(90deg, #10b981, #059669); }
.metric-card.rejected::before { background: linear-gradient(90deg, #f59e0b, #d97706); }
.metric-card.nursing::before  { background: linear-gradient(90deg, #ec4899, #be185d); }
.metric-card.technical::before{ background: linear-gradient(90deg, #3b82f6, #1d4ed8); }
.metric-card.clerical::before { background: linear-gradient(90deg, #8b5cf6, #6d28d9); }
.metric-card.unknown::before  { background: linear-gradient(90deg, #9ca3af, #6b7280); }

.metric-value { font-size: 36px; font-weight: 800; color: #1a1a2e; line-height: 1; margin: 8px 0 4px; }
.metric-label { font-size: 12px; font-weight: 600; color: #8892a4; text-transform: uppercase; letter-spacing: 0.8px; }
.metric-icon  { font-size: 28px; margin-bottom: 4px; }

.badge-selected { background: #d1fae5; color: #065f46; padding: 3px 12px; border-radius: 20px; font-size: 12px; font-weight: 700; letter-spacing: 0.5px; }
.badge-rejected { background: #fee2e2; color: #991b1b; padding: 3px 12px; border-radius: 20px; font-size: 12px; font-weight: 700; letter-spacing: 0.5px; }
.badge-unknown  { background: #f3f4f6; color: #374151; padding: 3px 12px; border-radius: 20px; font-size: 12px; font-weight: 700; letter-spacing: 0.5px; }

.badge-nursing   { background: #fce7f3; color: #9d174d; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.badge-technical { background: #dbeafe; color: #1e40af; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.badge-clerical  { background: #ede9fe; color: #5b21b6; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.badge-other     { background: #f3f4f6; color: #374151; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }

.skill-chip {
    display: inline-block;
    background: #f3f4f6;
    color: #374151;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 500;
    margin: 2px 3px 2px 0;
}

.detail-label {
    font-size: 11px;
    font-weight: 700;
    color: #9ca3af;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    margin-bottom: 2px;
}
.detail-value {
    font-size: 14px;
    color: #1f2937;
    font-weight: 500;
    margin-bottom: 12px;
}

section[data-testid="stSidebar"] { background: #1a1a2e; }
</style>
""", unsafe_allow_html=True)


# ─── Data Loading ──────────────────────────────────────────────
BASE_DIR = "recruitment_data"

def load_all_candidates():
    candidates = []
    if not os.path.exists(BASE_DIR):
        return candidates

    role_folders = {
        "bsc_nursing":    "BSC Nursing",
        "technical_staff":"Technical Staff",
        "clerical_role":  "Clerical Role",
        "unknown_role":   "Unknown / Other",
    }

    for folder_name, role_display in role_folders.items():
        role_dir = os.path.join(BASE_DIR, folder_name)
        for status in ["selected", "rejected"]:
            status_dir = os.path.join(role_dir, status)
            if not os.path.exists(status_dir):
                continue
            for candidate_folder in os.listdir(status_dir):
                candidate_dir = os.path.join(status_dir, candidate_folder)
                info_file = os.path.join(candidate_dir, "candidate_info.json")
                if os.path.isfile(info_file):
                    try:
                        with open(info_file, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        data["_folder"]       = candidate_dir
                        data["_role_display"] = role_display
                        data["_status"]       = data.get("status", status.upper())
                        data["_folder_name"]  = candidate_folder
                        candidates.append(data)
                    except Exception:
                        pass

    candidates.sort(key=lambda x: x.get("processed_at", ""), reverse=True)
    return candidates


def get_score_color(score):
    score = int(score or 0)
    if score >= 80:   return "#10b981"
    elif score >= 60: return "#f59e0b"
    elif score >= 40: return "#6366f1"
    else:             return "#ef4444"


# ─── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 20px 0 10px;'>
      <div style='font-size:28px; margin-bottom:4px;'>🏥</div>
      <div style='color:white; font-size:18px; font-weight:800; line-height:1.2;'>AI HR Recruitment</div>
      <div style='color:#8892a4; font-size:12px; margin-top:4px;'>Intelligent Screening Platform</div>
    </div>
    <hr style='border-color:#2d3748; margin: 16px 0;'>
    """, unsafe_allow_html=True)

    st.markdown("<div style='color:#8892a4; font-size:11px; text-transform:uppercase; letter-spacing:1px; margin-bottom:8px;'>FILTERS</div>", unsafe_allow_html=True)

    filter_role = st.selectbox(
        "Role",
        ["All Roles", "BSC Nursing", "Technical Staff", "Clerical Role", "Unknown / Other"],
        label_visibility="collapsed"
    )

    filter_status = st.selectbox(
        "Status",
        ["All Status", "SELECTED", "REJECTED", "UNKNOWN"],
        label_visibility="collapsed"
    )

    search_query = st.text_input("🔍 Search candidate...", placeholder="Name, email, skills...")

    st.markdown("<hr style='border-color:#2d3748; margin: 20px 0;'>", unsafe_allow_html=True)
    st.markdown("""
    <div style='color:#8892a4; font-size:11px; line-height:1.6;'>
    <div style='color:white; font-weight:600; font-size:12px; margin-bottom:6px;'>HOW IT WORKS</div>
    📧 Resume received via email<br>
    🤖 AI detects role & analyzes<br>
    📂 Auto-organized in folders<br>
    ✉️ Candidate notified instantly<br>
    ❓ Unknown roles → redirect email
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()


# ─── Load & Filter Data ────────────────────────────────────────
all_candidates = load_all_candidates()
filtered = all_candidates

if filter_role != "All Roles":
    filtered = [c for c in filtered if c.get("_role_display") == filter_role]

if filter_status != "All Status":
    filtered = [c for c in filtered if c.get("_status") == filter_status]

if search_query:
    q = search_query.lower()
    filtered = [c for c in filtered if (
        q in c.get("full_name", "").lower() or
        q in c.get("email", "").lower() or
        q in c.get("skills", "").lower() or
        q in c.get("location", "").lower()
    )]


# ─── Header ────────────────────────────────────────────────────
st.markdown("""
<div style='margin-bottom: 28px;'>
  <div style='font-size:28px; font-weight:800; color:#1a1a2e;'>Recruitment Dashboard</div>
  <div style='font-size:14px; color:#6b7280; margin-top:4px;'>
    AI-powered screening • BSC Nursing • Technical Staff • Clerical Role
  </div>
</div>
""", unsafe_allow_html=True)


# ─── Metrics ───────────────────────────────────────────────────
total          = len(all_candidates)
selected_count = sum(1 for c in all_candidates if c.get("_status") == "SELECTED")
rejected_count = sum(1 for c in all_candidates if c.get("_status") == "REJECTED")
unknown_count  = sum(1 for c in all_candidates if c.get("_status") == "UNKNOWN")
nursing_count  = sum(1 for c in all_candidates if c.get("_role_display") == "BSC Nursing")
tech_count     = sum(1 for c in all_candidates if c.get("_role_display") == "Technical Staff")
clerical_count = sum(1 for c in all_candidates if c.get("_role_display") == "Clerical Role")
selection_rate = round((selected_count / total * 100) if total > 0 else 0, 1)

col1, col2, col3, col4, col5, col6, col7 = st.columns(7)

metrics = [
    (col1, "total",    "📊", total,          "Total Applications"),
    (col2, "selected", "✅", selected_count, f"Selected ({selection_rate}%)"),
    (col3, "rejected", "❌", rejected_count, "Rejected"),
    (col4, "unknown",  "❓", unknown_count,  "Unknown Role"),
    (col5, "nursing",  "🏥", nursing_count,  "BSC Nursing"),
    (col6, "technical","💻", tech_count,     "Technical Staff"),
    (col7, "clerical", "📋", clerical_count, "Clerical Role"),
]

for col, card_class, icon, value, label in metrics:
    with col:
        st.markdown(f"""
        <div class="metric-card {card_class}">
          <div class="metric-icon">{icon}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<div style='margin: 24px 0;'></div>", unsafe_allow_html=True)


# ─── Tabs ──────────────────────────────────────────────────────
tab1, tab2 = st.tabs([f"📋 Candidates ({len(filtered)})", "📊 Analytics"])

with tab1:
    if not filtered:
        if total == 0:
            st.info("📭 No candidates yet. The system is monitoring your inbox for resumes.")
        else:
            st.warning("No candidates match your current filters.")
    else:
        sort_col, _ = st.columns([2, 4])
        with sort_col:
            sort_by = st.selectbox(
                "Sort by",
                ["Newest First", "Match Score (High→Low)", "Name A→Z", "Role"],
                label_visibility="collapsed"
            )

        if sort_by == "Match Score (High→Low)":
            filtered = sorted(filtered, key=lambda x: int(x.get("match_score", 0) or 0), reverse=True)
        elif sort_by == "Name A→Z":
            filtered = sorted(filtered, key=lambda x: x.get("full_name", "").lower())
        elif sort_by == "Role":
            filtered = sorted(filtered, key=lambda x: x.get("_role_display", ""))

        for candidate in filtered:
            name          = candidate.get("full_name", "Unknown")
            email_addr    = candidate.get("email", "Not Mentioned")
            phone         = candidate.get("phone", "Not Mentioned")
            location      = candidate.get("location", "Not Mentioned")
            experience    = candidate.get("total_experience", "Not Mentioned")
            skills_raw    = candidate.get("skills", "")
            education     = candidate.get("education", "Not Mentioned")
            status        = candidate.get("_status", "REJECTED")
            role_display  = candidate.get("_role_display", "Unknown")
            match_score   = int(candidate.get("match_score", 0) or 0)
            key_strengths = candidate.get("key_strengths", "")
            concerns      = candidate.get("concerns", "")
            processed_at  = candidate.get("processed_at", "")
            sel_reason    = candidate.get("selection_reason", "")
            rej_reason    = candidate.get("rejection_reason", "")

            try:
                dt = datetime.fromisoformat(processed_at)
                time_str = dt.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                time_str = "—"

            # Role badge
            role_badge = {
                "BSC Nursing":    "badge-nursing",
                "Technical Staff":"badge-technical",
                "Clerical Role":  "badge-clerical",
                "Unknown / Other":"badge-other",
            }.get(role_display, "badge-other")

            # Status badge & icon
            if status == "SELECTED":
                status_badge = "badge-selected"
                status_icon  = "✅"
            elif status == "UNKNOWN":
                status_badge = "badge-unknown"
                status_icon  = "❓"
            else:
                status_badge = "badge-rejected"
                status_icon  = "❌"

            score_color = get_score_color(match_score)

            skills_list = [s.strip() for s in skills_raw.split(",") if s.strip()][:8]
            skills_html = "".join(f'<span class="skill-chip">{s}</span>' for s in skills_list)
            if not skills_html:
                skills_html = '<span style="color:#9ca3af; font-size:12px;">Not mentioned</span>'

            expander_label = f"{status_icon}  {name}  •  {role_display}"
            if status != "UNKNOWN":
                expander_label += f"  •  Score: {match_score}/100"

            with st.expander(expander_label, expanded=False):
                c1, c2, c3 = st.columns([2, 2, 1])

                with c1:
                    st.markdown(f"""
                    <div class="detail-label">Full Name</div>
                    <div class="detail-value">{name}</div>
                    <div class="detail-label">Email</div>
                    <div class="detail-value">{email_addr}</div>
                    <div class="detail-label">Phone</div>
                    <div class="detail-value">{phone}</div>
                    <div class="detail-label">Location</div>
                    <div class="detail-value">{location}</div>
                    """, unsafe_allow_html=True)

                with c2:
                    st.markdown(f"""
                    <div class="detail-label">Experience</div>
                    <div class="detail-value">{experience}</div>
                    <div class="detail-label">Education</div>
                    <div class="detail-value">{education}</div>
                    <div class="detail-label">Processed On</div>
                    <div class="detail-value">{time_str}</div>
                    <div class="detail-label">Applied Role</div>
                    <div class="detail-value"><span class="{role_badge}">{role_display}</span></div>
                    """, unsafe_allow_html=True)

                with c3:
                    if status == "UNKNOWN":
                        st.markdown(f"""
                        <div style='text-align:center; padding: 10px;'>
                          <div style='font-size:36px;'>❓</div>
                          <div style='font-size:11px; color:#9ca3af; margin-top:6px;'>No Matching Role</div>
                          <div style='margin-top:12px;'>
                            <span class="{status_badge}">{status}</span>
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style='text-align:center; padding: 10px;'>
                          <div style='font-size:42px; font-weight:800; color:{score_color};'>{match_score}</div>
                          <div style='font-size:11px; color:#9ca3af; text-transform:uppercase; letter-spacing:0.5px;'>Match Score</div>
                          <div style='margin-top:12px;'>
                            <span class="{status_badge}">{status}</span>
                          </div>
                        </div>
                        """, unsafe_allow_html=True)

                # Skills
                st.markdown(f"""
                <div class="detail-label">Skills</div>
                <div style='margin-bottom:12px;'>{skills_html}</div>
                """, unsafe_allow_html=True)

                # Key Strengths
                if key_strengths and key_strengths.lower() not in ["not mentioned", "n/a"]:
                    st.markdown(f"""
                    <div class="detail-label">Key Strengths</div>
                    <div class="detail-value" style='color:#065f46; background:#d1fae5; padding:8px 12px; border-radius:8px;'>
                      💪 {key_strengths}
                    </div>
                    """, unsafe_allow_html=True)

                # Concerns
                if concerns and concerns.lower() not in ["not mentioned", "n/a", "none"]:
                    st.markdown(f"""
                    <div class="detail-label">Concerns</div>
                    <div class="detail-value" style='color:#92400e; background:#fef3c7; padding:8px 12px; border-radius:8px;'>
                      ⚠️ {concerns}
                    </div>
                    """, unsafe_allow_html=True)

                # ── Selection / Rejection Reason (sirf dashboard pe) ──
                if status == "SELECTED" and sel_reason:
                    st.markdown(f"""
                    <div class="detail-label" style='margin-top:8px;'>Selection Reason</div>
                    <div style='color:#065f46; background:#d1fae5; padding:10px 14px; border-radius:8px; font-size:13px; line-height:1.6; margin-bottom:12px;'>
                      ✅ {sel_reason}
                    </div>
                    """, unsafe_allow_html=True)

                elif status == "REJECTED" and rej_reason:
                    st.markdown(f"""
                    <div class="detail-label" style='margin-top:8px;'>Rejection Reason</div>
                    <div style='color:#92400e; background:#fef3c7; padding:10px 14px; border-radius:8px; font-size:13px; line-height:1.6; margin-bottom:12px;'>
                      ❌ {rej_reason}
                    </div>
                    """, unsafe_allow_html=True)

                elif status == "UNKNOWN":
                    st.markdown(f"""
                    <div class="detail-label" style='margin-top:8px;'>Reason</div>
                    <div style='color:#374151; background:#f3f4f6; padding:10px 14px; border-radius:8px; font-size:13px; line-height:1.6; margin-bottom:12px;'>
                      ❓ Resume did not match BSC Nursing, Technical Staff, or Clerical Role. Candidate was informed via email about open positions.
                    </div>
                    """, unsafe_allow_html=True)

                # Saved folder path
                folder_path = candidate.get("_folder", "")
                if folder_path:
                    st.markdown(f"""
                    <div class="detail-label" style='margin-top:8px;'>Saved Location</div>
                    <div style='font-family: "DM Mono", monospace; font-size:11px; color:#6b7280; background:#f9fafb; padding:6px 10px; border-radius:6px;'>{folder_path}</div>
                    """, unsafe_allow_html=True)


with tab2:
    st.markdown("<div style='font-size:20px; font-weight:700; color:#1a1a2e; margin-bottom:20px;'>Analytics Overview</div>", unsafe_allow_html=True)

    if total == 0:
        st.info("📭 No data available yet.")
    else:
        a1, a2 = st.columns(2)

        with a1:
            st.markdown("**Applications by Role**")
            role_data = {
                "BSC Nursing 🏥":    nursing_count,
                "Technical Staff 💻": tech_count,
                "Clerical Role 📋":   clerical_count,
                "Unknown / Other ❓": unknown_count,
            }
            role_df = pd.DataFrame(list(role_data.items()), columns=["Role", "Count"])
            st.bar_chart(role_df.set_index("Role"))

        with a2:
            st.markdown("**Application Status**")
            status_data = {
                "✅ Selected": selected_count,
                "❌ Rejected": rejected_count,
                "❓ Unknown":  unknown_count,
            }
            status_df = pd.DataFrame(list(status_data.items()), columns=["Status", "Count"])
            st.bar_chart(status_df.set_index("Status"))

        st.markdown("---")
        st.markdown("**Selection Rate by Role**")

        for role_name, icon in [
            ("BSC Nursing", "🏥"),
            ("Technical Staff", "💻"),
            ("Clerical Role", "📋"),
        ]:
            role_candidates = [c for c in all_candidates if c.get("_role_display") == role_name]
            role_total    = len(role_candidates)
            role_selected = sum(1 for c in role_candidates if c.get("_status") == "SELECTED")
            rate = (role_selected / role_total * 100) if role_total > 0 else 0
            st.markdown(f"{icon} **{role_name}**: {role_selected}/{role_total} selected ({rate:.0f}%)")
            st.progress(rate / 100 if rate > 0 else 0)

        if unknown_count > 0:
            st.markdown(f"❓ **Unknown / Other**: {unknown_count} resumes (no matching role)")

        # Score distribution
        known = [c for c in all_candidates if c.get("_status") != "UNKNOWN"]
        if known:
            st.markdown("---")
            st.markdown("**Match Score Distribution** (known roles only)")
            scores   = [int(c.get("match_score", 0) or 0) for c in known]
            score_df = pd.DataFrame({"Match Score": scores})
            st.bar_chart(score_df["Match Score"].value_counts().sort_index())


# ─── Footer ────────────────────────────────────────────────────
st.markdown("""
<div style='margin-top: 40px; padding: 20px; text-align:center; color:#9ca3af; font-size:12px; border-top: 1px solid #e5e7eb;'>
  🤖 AI HR Recruitment Platform • Powered by Ollama + Streamlit<br>
  Roles: BSC Nursing | Technical Staff | Clerical Role | Unknown → Auto Redirect
</div>
""", unsafe_allow_html=True)