# app/background/ingestion_worker.py — Background Email Ingestion Daemon
import os
import sys
import time
import email
import imaplib
from email.utils import parseaddr
from datetime import datetime
from typing import Optional, Set
from sqlalchemy.orm import Session
from app.config import settings
from app.core.database import SessionLocal, init_db
from app.core.logging import logger
from app.services.candidate_service import CandidateService
from app.services.migration_service import MigrationService

class IngestionWorker:
    """Production-grade email poller that automatically ingests resumes and invokes screening."""

    def __init__(self):
        self.running = False
        self.processed_ids = set()

    def connect_imap(self) -> Optional[imaplib.IMAP4_SSL]:
        if not settings.EMAIL or not settings.PASSWORD:
            logger.error("Gmail credentials (EMAIL / PASSWORD) are not configured in .env")
            return None

        try:
            clean_pw = settings.PASSWORD.replace(" ", "")
            mail = imaplib.IMAP4_SSL(settings.IMAP_SERVER, settings.IMAP_PORT)
            mail.login(settings.EMAIL, clean_pw)
            logger.info("✅ Connected to IMAP Server successfully.")
            return mail
        except Exception as error:
            logger.error(f"❌ IMAP Connection Failed: {error}")
            return None

    def process_email_message(self, mail: imaplib.IMAP4_SSL, email_id: bytes, db: Session):
        if email_id in self.processed_ids:
            return

        self.processed_ids.add(email_id)

        try:
            status, msg_data = mail.fetch(email_id, "(RFC822)")
            if status != "OK" or not msg_data or not msg_data[0]:
                return

            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)

            sender_email = parseaddr(msg.get("From"))[1]
            subject = msg.get("Subject", "Job Application")

            logger.info(f"📩 Inbound Application Email from: {sender_email} | Subject: {subject}")

            pdf_count = 0
            candidate_service = CandidateService(db)

            for part in msg.walk():
                if part.get_content_disposition() != "attachment":
                    continue

                filename = part.get_filename()
                if not filename or not filename.lower().endswith(".pdf"):
                    continue

                pdf_data = part.get_payload(decode=True)
                if not pdf_data:
                    continue

                pdf_count += 1
                logger.info(f"📄 Processing attached resume: {filename} ({len(pdf_data)} bytes)")

                # Process through full lifecycle
                candidate_service.process_and_save_application(
                    pdf_bytes=pdf_data,
                    filename=filename,
                    sender_email=sender_email,
                    email_subject=subject,
                    dispatch_email=True
                )

            if pdf_count == 0:
                logger.debug(f"Email from {sender_email} had no PDF attachments.")

        except Exception as e:
            logger.error(f"Error processing email ID {email_id}: {e}", exc_info=True)

    def run(self):
        """Starts main daemon loop."""
        self.running = True
        logger.info("=" * 60)
        logger.info("🚀 SRHU AI EMAIL INGESTION WORKER STARTED")
        logger.info(f"   Listening Account: {settings.EMAIL}")
        logger.info(f"   Poll Interval    : {settings.POLL_INTERVAL_SECONDS}s")
        logger.info(f"   Threshold Score  : {settings.SELECTION_SCORE_THRESHOLD}/100")
        logger.info("=" * 60)

        # Initialize DB and sync
        init_db()
        MigrationService.sync_legacy_records()

        mail = self.connect_imap()
        if not mail:
            logger.error("Worker exiting: initial IMAP connection failed. Check credentials.")
            return

        backoff = settings.POLL_INTERVAL_SECONDS

        while self.running:
            db = SessionLocal()
            try:
                mail.select("inbox")
                status, messages = mail.search(None, "UNSEEN")

                if status == "OK" and messages[0]:
                    email_ids = messages[0].split()
                    if email_ids:
                        logger.info(f"📬 {len(email_ids)} unread email application(s) detected.")
                    for email_id in email_ids:
                        self.process_email_message(mail, email_id, db)
                
                # Reset backoff on success
                backoff = settings.POLL_INTERVAL_SECONDS
                time.sleep(backoff)

            except KeyboardInterrupt:
                logger.info("Worker stopped by user.")
                break

            except (imaplib.IMAP4.abort, imaplib.IMAP4_SSL.error, OSError) as conn_err:
                logger.warning(f"Connection dropped ({conn_err}). Reconnecting in {backoff}s...")
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                try:
                    mail = self.connect_imap()
                except Exception:
                    pass

            except Exception as e:
                logger.error(f"Unexpected worker error: {e}")
                time.sleep(5)
            finally:
                db.close()

        logger.info("Ingestion Worker shutdown complete.")
