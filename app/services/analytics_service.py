# app/services/analytics_service.py — High-Performance Analytics & Metrics Calculation
from typing import Dict, Any, List
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.candidate import Candidate
from app.services.role_service import ROLES

class AnalyticsService:
    @staticmethod
    def get_dashboard_kpis(db: Session) -> Dict[str, Any]:
        """Aggregates platform KPIs in real time from SQLite indexed database."""
        candidates = db.query(Candidate).all()
        total = len(candidates)

        selected_count = sum(1 for c in candidates if c.status == "SELECTED")
        rejected_count = sum(1 for c in candidates if c.status == "REJECTED")
        unmatched_count = sum(1 for c in candidates if c.status == "UNKNOWN")

        selection_rate = round((selected_count / total * 100) if total > 0 else 0.0, 1)
        avg_score = round(sum(c.match_score for c in candidates) / total if total > 0 else 0.0, 1)

        # Role Breakdown
        role_breakdown = []
        for role_key, role_info in ROLES.items():
            if role_key == "UNKNOWN_ROLE":
                continue
            role_display = role_info["display_name"]
            role_cand = [c for c in candidates if c.role_key == role_key or c.role_display == role_display]
            r_total = len(role_cand)
            r_selected = sum(1 for c in role_cand if c.status == "SELECTED")
            r_rejected = sum(1 for c in role_cand if c.status == "REJECTED")
            r_rate = round((r_selected / r_total * 100) if r_total > 0 else 0.0, 1)
            r_avg = round(sum(c.match_score for c in role_cand) / r_total if r_total > 0 else 0.0, 1)

            role_breakdown.append({
                "role_key": role_key,
                "role_display": role_display,
                "total_applicants": r_total,
                "shortlisted_count": r_selected,
                "rejected_count": r_rejected,
                "selection_rate": r_rate,
                "average_score": r_avg,
            })

        # Score distribution buckets
        score_bins = {
            "0-20": 0,
            "21-40": 0,
            "41-60": 0,
            "61-80": 0,
            "81-100": 0,
        }
        for c in candidates:
            sc = c.match_score or 0
            if sc <= 20:
                score_bins["0-20"] += 1
            elif sc <= 40:
                score_bins["21-40"] += 1
            elif sc <= 60:
                score_bins["41-60"] += 1
            elif sc <= 80:
                score_bins["61-80"] += 1
            else:
                score_bins["81-100"] += 1

        # Daily timeline
        daily_counts = defaultdict(int)
        for c in candidates:
            if c.processed_at:
                day_str = c.processed_at.strftime("%Y-%m-%d")
                daily_counts[day_str] += 1

        daily_timeline = [
            {"date": d, "applications": cnt}
            for d, cnt in sorted(daily_counts.items())
        ]

        return {
            "total_applications": total,
            "shortlisted_candidates": selected_count,
            "rejected_candidates": rejected_count,
            "unmatched_roles": unmatched_count,
            "overall_selection_rate": selection_rate,
            "average_match_score": avg_score,
            "roles_breakdown": role_breakdown,
            "status_breakdown": {
                "shortlisted": selected_count,
                "rejected": rejected_count,
                "unmatched": unmatched_count,
            },
            "score_distribution": score_bins,
            "daily_applications": daily_timeline,
        }

