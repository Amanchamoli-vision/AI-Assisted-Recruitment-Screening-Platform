# app/services/migration_service.py — Zero-Loss Migration from Filesystem to SQLite
import os
import json
from pathlib import Path
from datetime import datetime
from sqlalchemy.orm import Session
from app.config import settings, RECRUITMENT_DATA_DIR
from app.core.database import SessionLocal
from app.models.candidate import Candidate
from app.core.logging import logger

class MigrationService:
    """Ensures 100% backward compatibility by synchronizing legacy JSON files to SQLite."""

    @classmethod
    def sync_legacy_records(cls) -> int:
        """Scans recruitment_data/ and migrates missing candidate records to SQLite."""
        if not os.path.exists(RECRUITMENT_DATA_DIR):
            logger.info("No legacy recruitment_data directory found; skipping migration.")
            return 0

        db: Session = SessionLocal()
        synced_count = 0

        try:
            role_folders = {
                "bsc_nursing": ("BSC_NURSING", "BSC Nursing"),
                "technical_staff": ("TECHNICAL_STAFF", "Technical Staff"),
                "clerical_role": ("CLERICAL_ROLE", "Clerical Role"),
                "unknown_role": ("UNKNOWN_ROLE", "Unknown / Other"),
            }

            for folder_slug, (role_key, role_display) in role_folders.items():
                role_path = RECRUITMENT_DATA_DIR / folder_slug
                if not role_path.exists():
                    continue

                for status in ["selected", "rejected"]:
                    status_path = role_path / status
                    if not status_path.exists():
                        continue

                    for candidate_folder in os.listdir(status_path):
                        candidate_dir = status_path / candidate_folder
                        if not candidate_dir.is_dir():
                            continue

                        info_file = candidate_dir / "candidate_info.json"
                        resume_pdf = candidate_dir / "resume.pdf"

                        if not info_file.exists():
                            continue

                        # Check if record already migrated
                        dir_str = str(candidate_dir.resolve())
                        existing = db.query(Candidate).filter(
                            (Candidate.folder_path == dir_str) |
                            (Candidate.folder_path == str(candidate_dir))
                        ).first()

                        if existing:
                            continue

                        try:
                            with open(info_file, "r", encoding="utf-8") as f:
                                data = json.load(f)

                            score_val = data.get("match_score", 0)
                            try:
                                score_int = int(score_val)
                            except Exception:
                                score_int = 0

                            processed_time = data.get("processed_at") or data.get("saved_at")
                            if processed_time:
                                try:
                                    dt_val = datetime.fromisoformat(processed_time)
                                except Exception:
                                    dt_val = datetime.utcnow()
                            else:
                                dt_val = datetime.utcnow()

                            candidate = Candidate(
                                full_name=data.get("full_name") or candidate_folder.replace("_", " "),
                                email=data.get("email"),
                                phone=data.get("phone"),
                                location=data.get("location"),
                                total_experience=data.get("total_experience") or data.get("work_experience"),
                                education=data.get("education"),
                                skills=data.get("skills"),
                                certifications=data.get("certifications"),
                                work_experience=data.get("work_experience"),
                                match_score=score_int,
                                status=data.get("status", status.upper()),
                                role_key=data.get("role_key", role_key),
                                role_display=data.get("role_display", role_display),
                                selection_reason=data.get("selection_reason", ""),
                                rejection_reason=data.get("rejection_reason", ""),
                                key_strengths=data.get("key_strengths", ""),
                                concerns=data.get("concerns", ""),
                                folder_path=dir_str,
                                resume_path=str(resume_pdf.resolve()) if resume_pdf.exists() else None,
                                original_filename=data.get("original_filename", "resume.pdf"),
                                sender_email=data.get("sender_email"),
                                email_subject=data.get("email_subject"),
                                raw_ai_output=data.get("raw_output", ""),
                                processed_at=dt_val,
                            )

                            candidate.matched_must_have = data.get("matched_must_have", [])
                            candidate.matched_good_to_have = data.get("matched_good_to_have", [])

                            db.add(candidate)
                            synced_count += 1
                        except Exception as err:
                            logger.warning(f"Error migrating candidate in {candidate_dir}: {err}")

            if synced_count > 0:
                db.commit()
                logger.info(f"✅ Successfully synchronized {synced_count} legacy candidate records to SQLite database.")
            else:
                logger.debug("Database is already up to date with filesystem.")

        except Exception as e:
            db.rollback()
            logger.error(f"Migration error: {e}")
        finally:
            db.close()

        return synced_count

