# app/services/candidate_service.py — Unified Business Logic for Candidate Lifecycle
import os
import json
import re
import csv
import io
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, Tuple, List
from sqlalchemy.orm import Session
from app.config import settings, RECRUITMENT_DATA_DIR
from app.models.candidate import Candidate
from app.models.audit_log import AuditLog
from app.repositories.candidate_repo import CandidateRepository
from app.services.role_service import ROLES, RoleService
from app.services.screening_service import ScreeningEngine
from app.services.email_service import EmailService
from app.core.logging import logger

class CandidateService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CandidateRepository(db)

    @staticmethod
    def sanitize_name(name: str) -> str:
        name = name.strip().title()
        name = re.sub(r"[^\w\s-]", "", name)
        name = re.sub(r"\s+", "_", name)
        return name if name else "Candidate"

    @classmethod
    def get_unique_folder_path(cls, parent_dir: Path, candidate_name: str) -> Path:
        base_name = cls.sanitize_name(candidate_name)
        candidate_dir = parent_dir / base_name
        if not candidate_dir.exists():
            return candidate_dir

        counter = 2
        while True:
            new_dir = parent_dir / f"{base_name}_{counter}"
            if not new_dir.exists():
                return new_dir
            counter += 1

    def process_and_save_application(
        self,
        pdf_bytes: bytes,
        filename: str,
        sender_email: Optional[str] = None,
        email_subject: Optional[str] = None,
        extracted_text: Optional[str] = None,
        dispatch_email: bool = True
    ) -> Candidate:
        """Processes raw application PDF through role detection, screening, persistence, and notification."""
        
        # 1. Text extraction if not provided
        if not extracted_text:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                pages_text = [page.extract_text() or "" for page in pdf.pages]
                extracted_text = "\n\n".join(pages_text).strip()

        if not extracted_text:
            raise ValueError("Unable to extract text from provided PDF document.")

        # 2. Detect Role
        role_key = RoleService.detect_role(extracted_text, email_subject or "")
        role_info = ROLES.get(role_key, ROLES["UNKNOWN_ROLE"])
        role_display = role_info["display_name"]
        role_folder = role_info["folder"]

        # 3. AI Screening & Criteria Evaluation
        if role_key == "UNKNOWN_ROLE":
            direct = ScreeningEngine.extract_direct_fields(extracted_text)
            candidate_name = direct.get("full_name") or filename.replace(".pdf", "").title()
            final_status = "UNKNOWN"
            score = 0
            matched_must, matched_good = [], []
            candidate_data = {
                "status": "UNKNOWN",
                "full_name": candidate_name,
                "email": sender_email or direct.get("email"),
                "phone": direct.get("phone"),
                "location": direct.get("location"),
                "total_experience": "Not Mentioned",
                "education": "Not Mentioned",
                "skills": "Not Mentioned",
                "certifications": "Not Mentioned",
                "work_experience": "Not Mentioned",
                "match_score": "0",
                "key_strengths": "Not Mentioned",
                "concerns": "Resume does not match currently active roles.",
                "rejection_reason": "Profile does not match BSC Nursing, Technical Staff, or Clerical Role.",
                "selection_reason": "",
                "role_key": "UNKNOWN_ROLE",
                "role_display": "Unknown / Other",
                "raw_output": "",
            }
        else:
            candidate_data = ScreeningEngine.analyze_resume(extracted_text, role_key)
            rule_selected, matched_must, matched_good = RoleService.check_selection_criteria(extracted_text, role_key)
            score = int(candidate_data.get("match_score", 0) or 0)
            
            # Final Selection Rule
            if score >= settings.SELECTION_SCORE_THRESHOLD and len(matched_must) >= settings.MUST_HAVE_MIN_MATCH:
                final_status = "SELECTED"
                candidate_data["status"] = "SELECTED"
                candidate_data["rejection_reason"] = ""
                candidate_data["selection_reason"] = ScreeningEngine.get_selection_reason(candidate_data, role_key, score)
            else:
                final_status = "REJECTED"
                candidate_data["status"] = "REJECTED"
                candidate_data["selection_reason"] = ""
                candidate_data["rejection_reason"] = ScreeningEngine.get_rejection_reason(candidate_data, role_key, score)

            candidate_name = candidate_data.get("full_name") or filename.replace(".pdf", "").title()

        # 4. Prepare File System Storage (Preserving recruitment_data structure)
        status_slug = "rejected" if final_status in ["REJECTED", "UNKNOWN"] else "selected"
        parent_dir = RECRUITMENT_DATA_DIR / role_folder / status_slug
        parent_dir.mkdir(parents=True, exist_ok=True)

        candidate_dir = self.get_unique_folder_path(parent_dir, candidate_name)
        candidate_dir.mkdir(parents=True, exist_ok=True)

        resume_path = candidate_dir / "resume.pdf"
        info_path = candidate_dir / "candidate_info.json"

        # Write PDF to disk
        with open(resume_path, "wb") as f:
            f.write(pdf_bytes)

        # Enrich dictionary for JSON backup
        candidate_data["matched_must_have"] = matched_must
        candidate_data["matched_good_to_have"] = matched_good
        candidate_data["sender_email"] = sender_email
        candidate_data["email_subject"] = email_subject
        candidate_data["original_filename"] = filename
        candidate_data["processed_at"] = datetime.utcnow().isoformat()
        candidate_data["saved_at"] = datetime.utcnow().isoformat()

        # Write JSON to disk
        with open(info_path, "w", encoding="utf-8") as f:
            json.dump(candidate_data, f, indent=4, ensure_ascii=False)

        # 5. Persist to SQLite Database via Repository
        db_payload = candidate_data.copy()
        db_payload["folder_path"] = str(candidate_dir.resolve())
        db_payload["resume_path"] = str(resume_path.resolve())
        db_candidate = self.repo.create(db_payload)

        # 6. Audit Log
        audit = AuditLog(
            action="APPLICATION_PROCESSED",
            entity_id=db_candidate.candidate_uuid,
            details=f"Processed application for {candidate_name} ({role_display}) - Result: {final_status} ({score}/100)"
        )
        self.db.add(audit)
        self.db.commit()

        # 7. Email Notification
        recipient = sender_email or db_candidate.email
        if dispatch_email and recipient and "@" in recipient:
            EmailService.send_notification(
                receiver_email=recipient,
                candidate_name=candidate_name,
                status=final_status,
                role_key=role_key
            )

        logger.info(f"✅ Ingested applicant: {candidate_name} [{role_display}] -> {final_status} (Score: {score})")
        return db_candidate

    def override_status(
        self,
        candidate_uuid: str,
        new_status: str,
        recruiter_notes: Optional[str] = None,
        overridden_by: str = "Recruiter",
        notify_candidate: bool = False
    ) -> Candidate:
        """Overrides candidate status with audit logging and optional candidate notification."""
        candidate = self.repo.get_by_uuid(candidate_uuid)
        if not candidate:
            raise ValueError(f"Candidate with UUID {candidate_uuid} not found.")

        old_status = candidate.status
        updated = self.repo.update_status(
            candidate=candidate,
            new_status=new_status.upper(),
            recruiter_notes=recruiter_notes,
            overridden_by=overridden_by
        )

        # Update JSON file on disk if exists
        if candidate.folder_path:
            info_file = Path(candidate.folder_path) / "candidate_info.json"
            if info_file.exists():
                try:
                    with open(info_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    data["status"] = new_status.upper()
                    data["status_overridden"] = True
                    data["recruiter_notes"] = recruiter_notes
                    data["updated_at"] = datetime.utcnow().isoformat()
                    with open(info_file, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=4, ensure_ascii=False)
                except Exception as e:
                    logger.warning(f"Could not update disk JSON file: {e}")

        # Audit
        audit = AuditLog(
            action="STATUS_OVERRIDE",
            entity_id=candidate.candidate_uuid,
            performed_by=overridden_by,
            details=f"Status changed from {old_status} to {new_status}. Notes: {recruiter_notes}"
        )
        self.db.add(audit)
        self.db.commit()

        # Optional dispatch
        if notify_candidate and candidate.email and "@" in candidate.email:
            EmailService.send_notification(
                receiver_email=candidate.email,
                candidate_name=candidate.full_name,
                status=new_status.upper(),
                role_key=candidate.role_key
            )

        return updated

    def export_candidates_csv(self, candidates: List[Candidate]) -> str:
        """Exports given candidates list to standard CSV string."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Candidate UUID", "Full Name", "Email", "Phone", "Location",
            "Role", "Status", "Match Score", "Total Experience", "Education",
            "Skills", "Processed Timestamp", "Notes"
        ])

        for c in candidates:
            writer.writerow([
                c.candidate_uuid, c.full_name, c.email or "", c.phone or "", c.location or "",
                c.role_display, c.status, c.match_score, c.total_experience or "",
                c.education or "", c.skills or "",
                c.processed_at.isoformat() if c.processed_at else "",
                c.recruiter_notes or ""
            ])

        return output.getvalue()

