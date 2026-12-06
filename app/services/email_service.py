# app/services/email_service.py — Enterprise Email Ingestion and Notification Service
import smtplib
import imaplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Tuple, Optional
from app.config import settings
from app.services.role_service import ROLES
from app.core.logging import logger

class EmailService:
    @staticmethod
    def get_selected_html(candidate_name: str, role_display: str) -> str:
        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{ margin: 0; padding: 0; background: #F8FAFC; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; color: #0F172A; }}
  .wrapper {{ max-width: 600px; margin: 40px auto; background: #FFFFFF; border-radius: 14px; overflow: hidden; box-shadow: 0 4px 20px rgba(15,23,42,0.06); border: 1px solid #E2E8F0; }}
  .header {{ background: #172554; padding: 40px 32px; text-align: center; border-bottom: 3px solid #6366F1; }}
  .header h1 {{ color: #FFFFFF; margin: 0; font-size: 24px; font-weight: 800; letter-spacing: -0.5px; }}
  .header p {{ color: #94A3B8; margin: 8px 0 0; font-size: 13px; font-weight: 500; }}
  .badge {{ display: inline-block; background: #16A34A; color: #FFFFFF; padding: 6px 18px; border-radius: 20px; font-size: 12px; font-weight: 700; margin-top: 18px; letter-spacing: 0.5px; }}
  .body {{ padding: 36px 32px; }}
  .greeting {{ font-size: 18px; font-weight: 700; color: #0F172A; margin-bottom: 16px; }}
  .text {{ font-size: 14px; color: #475569; line-height: 1.7; margin-bottom: 16px; }}
  .steps {{ background: #F8FAFC; border-radius: 10px; padding: 22px 24px; margin: 24px 0; border: 1px solid #E2E8F0; }}
  .steps h3 {{ font-size: 12px; font-weight: 700; color: #172554; margin: 0 0 14px; text-transform: uppercase; letter-spacing: 0.6px; }}
  .step {{ display: flex; align-items: flex-start; margin-bottom: 12px; font-size: 13px; color: #334155; line-height: 1.5; }}
  .step-num {{ background: #6366F1; color: #FFFFFF; border-radius: 50%; width: 22px; height: 22px; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; margin-right: 12px; flex-shrink: 0; text-align: center; line-height: 22px; }}
  .footer {{ background: #F8FAFC; padding: 24px 32px; text-align: center; border-top: 1px solid #E2E8F0; }}
  .footer p {{ font-size: 12px; color: #64748B; margin: 4px 0; }}
  .company {{ font-weight: 700; color: #172554; font-size: 13px; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>Application Shortlisted</h1>
    <p>Swami Rama Himalayan University (SRHU) Recruitment</p>
    <div class="badge">✓ SHORTLISTED FOR INTERVIEW</div>
  </div>
  <div class="body">
    <div class="greeting">Dear {candidate_name},</div>
    <p class="text">
      We are pleased to inform you that after a thorough review of your resume and qualifications
      for the position of <strong>{role_display}</strong>, you have been
      <strong>shortlisted</strong> for the next stage of our selection process.
    </p>
    <div class="steps">
      <h3>Next Steps in Your Application</h3>
      <div class="step">
        <div class="step-num">1</div>
        <div>Our HR Recruitment team will contact you within <strong>2–3 working days</strong> with your interview schedule.</div>
      </div>
      <div class="step">
        <div class="step-num">2</div>
        <div>Please keep your phone reachable and check your email inbox regularly for updates.</div>
      </div>
      <div class="step">
        <div class="step-num">3</div>
        <div>Keep your original certificates and identification documents ready for verification.</div>
      </div>
    </div>
    <p class="text">We look forward to speaking with you soon. Thank you for your interest in joining our institution.</p>
    <p class="text">Warm regards,<br><strong style="color: #172554;">SRHU Talent & Recruitment Team</strong></p>
  </div>
  <div class="footer">
    <p class="company">Swami Rama Himalayan University — AI Screening Platform</p>
    <p>This is an automated recruitment message. Please do not reply directly to this email.</p>
  </div>
</div>
</body>
</html>"""

    @staticmethod
    def get_rejected_html(candidate_name: str, role_display: str) -> str:
        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{ margin: 0; padding: 0; background: #F8FAFC; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; color: #0F172A; }}
  .wrapper {{ max-width: 600px; margin: 40px auto; background: #FFFFFF; border-radius: 14px; overflow: hidden; box-shadow: 0 4px 20px rgba(15,23,42,0.06); border: 1px solid #E2E8F0; }}
  .header {{ background: #172554; padding: 40px 32px; text-align: center; border-bottom: 3px solid #475569; }}
  .header h1 {{ color: #FFFFFF; margin: 0; font-size: 24px; font-weight: 800; letter-spacing: -0.5px; }}
  .header p {{ color: #94A3B8; margin: 8px 0 0; font-size: 13px; font-weight: 500; }}
  .body {{ padding: 36px 32px; }}
  .greeting {{ font-size: 18px; font-weight: 700; color: #0F172A; margin-bottom: 16px; }}
  .text {{ font-size: 14px; color: #475569; line-height: 1.7; margin-bottom: 16px; }}
  .encouragement {{ background: #F8FAFC; border-radius: 10px; padding: 20px 24px; margin: 24px 0; border: 1px solid #E2E8F0; border-left: 4px solid #6366F1; }}
  .encouragement p {{ font-size: 13px; color: #334155; margin: 0; line-height: 1.7; }}
  .footer {{ background: #F8FAFC; padding: 24px 32px; text-align: center; border-top: 1px solid #E2E8F0; }}
  .footer p {{ font-size: 12px; color: #64748B; margin: 4px 0; }}
  .company {{ font-weight: 700; color: #172554; font-size: 13px; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>Application Update</h1>
    <p>Position: {role_display} • SRHU Recruitment</p>
  </div>
  <div class="body">
    <div class="greeting">Dear {candidate_name},</div>
    <p class="text">
      Thank you for taking the time to apply for the position of
      <strong>{role_display}</strong> at Swami Rama Himalayan University. We appreciate your interest in our organization.
    </p>
    <p class="text">
      After carefully reviewing your profile and qualifications against our current requirements, we regret to inform you that we will not be moving forward with your candidacy for this position at this time.
    </p>
    <div class="encouragement">
      <p>💡 <strong>Note for Applicants:</strong> Due to a high volume of applications, our selection criteria are highly competitive. We encourage you to keep developing your skills and to apply for future positions that align with your profile.</p>
    </div>
    <p class="text">We wish you the very best in your professional journey and career ahead.</p>
    <p class="text">Best regards,<br><strong style="color: #172554;">SRHU Talent & Recruitment Team</strong></p>
  </div>
  <div class="footer">
    <p class="company">Swami Rama Himalayan University — AI Screening Platform</p>
    <p>This is an automated recruitment message. Please do not reply directly to this email.</p>
  </div>
</div>
</body>
</html>"""

    @staticmethod
    def get_unknown_role_html(candidate_name: str) -> str:
        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{ margin: 0; padding: 0; background: #F8FAFC; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; color: #0F172A; }}
  .wrapper {{ max-width: 600px; margin: 40px auto; background: #FFFFFF; border-radius: 14px; overflow: hidden; box-shadow: 0 4px 20px rgba(15,23,42,0.06); border: 1px solid #E2E8F0; }}
  .header {{ background: #172554; padding: 40px 32px; text-align: center; border-bottom: 3px solid #6366F1; }}
  .header h1 {{ color: #FFFFFF; margin: 0; font-size: 24px; font-weight: 800; letter-spacing: -0.5px; }}
  .header p {{ color: #94A3B8; margin: 8px 0 0; font-size: 13px; font-weight: 500; }}
  .body {{ padding: 36px 32px; }}
  .greeting {{ font-size: 18px; font-weight: 700; color: #0F172A; margin-bottom: 16px; }}
  .text {{ font-size: 14px; color: #475569; line-height: 1.7; margin-bottom: 16px; }}
  .info-box {{ background: #EEF2FF; border-left: 4px solid #6366F1; border-radius: 8px; padding: 16px 20px; margin: 20px 0; }}
  .info-box p {{ margin: 0; font-size: 13px; color: #312E81; line-height: 1.7; font-weight: 500; }}
  .roles-box {{ background: #F8FAFC; border-radius: 10px; padding: 20px 22px; margin: 24px 0; border: 1px solid #E2E8F0; }}
  .roles-box h3 {{ font-size: 12px; font-weight: 700; color: #172554; margin: 0 0 14px; text-transform: uppercase; letter-spacing: 0.6px; }}
  .role-item {{ font-size: 13px; color: #0F172A; margin-bottom: 10px; padding: 12px 16px; background: #FFFFFF; border-radius: 8px; border: 1px solid #E2E8F0; }}
  .role-item span {{ font-weight: 700; color: #172554; }}
  .role-sub {{ font-size: 12px; color: #64748B; margin-top: 3px; }}
  .footer {{ background: #F8FAFC; padding: 24px 32px; text-align: center; border-top: 1px solid #E2E8F0; }}
  .footer p {{ font-size: 12px; color: #64748B; margin: 4px 0; }}
  .company {{ font-weight: 700; color: #172554; font-size: 13px; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>Application Received</h1>
    <p>Swami Rama Himalayan University (SRHU) Recruitment</p>
  </div>
  <div class="body">
    <div class="greeting">Dear {candidate_name},</div>
    <p class="text">
      Thank you for submitting your resume. We appreciate your interest in pursuing career opportunities with us.
    </p>
    <div class="info-box">
      <p>ℹ️ After evaluating your profile, we observed that your resume does not match any of our <strong>currently open positions</strong>. We are actively hiring only for the roles specified below.</p>
    </div>
    <div class="roles-box">
      <h3>Currently Open Positions</h3>
      <div class="role-item">
        🏥 <span>BSC Nursing</span>
        <div class="role-sub">Clinical nursing, patient care, ICU/OT, GNM/ANM certified candidates</div>
      </div>
      <div class="role-item">
        💻 <span>Technical Staff</span>
        <div class="role-sub">Software engineers, IT operations, development, data science</div>
      </div>
      <div class="role-item">
        📋 <span>Clerical Role</span>
        <div class="role-sub">Administration, front-desk, data entry, MS Office, back office operations</div>
      </div>
    </div>
    <p class="text">
      If your qualifications and experience match any of the above roles, we warmly invite you to apply with a resume tailored to that specific opening.
    </p>
    <p class="text">We wish you the very best in your career pursuits.</p>
    <p class="text">Best regards,<br><strong style="color: #172554;">SRHU Talent & Recruitment Team</strong></p>
  </div>
  <div class="footer">
    <p class="company">Swami Rama Himalayan University — AI Screening Platform</p>
    <p>This is an automated recruitment message. Please do not reply directly to this email.</p>
  </div>
</div>
</body>
</html>"""

    @classmethod
    def send_notification(
        cls,
        receiver_email: str,
        candidate_name: str,
        status: str,
        role_key: str
    ) -> bool:
        """Sends rich branded HTML email using SMTP relay with error isolation."""
        if not settings.EMAIL or not settings.PASSWORD or not receiver_email:
            logger.warning(f"Email credentials missing or recipient empty; skipped email to {receiver_email}")
            return False

        try:
            role_config = ROLES.get(role_key, ROLES["UNKNOWN_ROLE"])
            role_display = role_config["display_name"]

            if role_key == "UNKNOWN_ROLE":
                subject = "Application Update – No Matching Position Found"
                html_body = cls.get_unknown_role_html(candidate_name)
                plain_text = f"Dear {candidate_name},\n\nThank you for applying. Currently we do not have an opening matching your profile."
            elif status == "SELECTED":
                subject = role_config.get("email_subject_selected", "Interview Call – SRHU Recruitment")
                html_body = cls.get_selected_html(candidate_name, role_display)
                plain_text = f"Dear {candidate_name},\n\nCongratulations! Your application for {role_display} has been shortlisted."
            else:
                subject = role_config.get("email_subject_rejected", "Application Update – SRHU Recruitment")
                html_body = cls.get_rejected_html(candidate_name, role_display)
                plain_text = f"Dear {candidate_name},\n\nThank you for applying for {role_display}. We will not be moving forward with your application."

            msg = MIMEMultipart("alternative")
            msg["From"] = settings.EMAIL
            msg["To"] = receiver_email
            msg["Subject"] = subject

            msg.attach(MIMEText(plain_text, "plain"))
            msg.attach(MIMEText(html_body, "html"))

            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT, timeout=15) as server:
                server.starttls()
                server.login(settings.EMAIL, settings.PASSWORD.replace(" ", ""))
                server.send_message(msg)

            logger.info(f"Notification email dispatched to {receiver_email} (Verdict: {status})")
            return True

        except Exception as e:
            logger.error(f"Failed to send email to {receiver_email}: {e}")
            return False

    @classmethod
    def test_connection(cls) -> Tuple[bool, str]:
        """Tests both IMAP and SMTP connections."""
        report = []
        # Test IMAP
        try:
            mail = imaplib.IMAP4_SSL(settings.IMAP_SERVER, settings.IMAP_PORT)
            mail.login(settings.EMAIL, settings.PASSWORD.replace(" ", ""))
            mail.logout()
            report.append("IMAP: Connected successfully")
        except Exception as e:
            report.append(f"IMAP Error: {e}")

        # Test SMTP
        try:
            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT, timeout=10) as server:
                server.starttls()
                server.login(settings.EMAIL, settings.PASSWORD.replace(" ", ""))
            report.append("SMTP: Connected successfully")
        except Exception as e:
            report.append(f"SMTP Error: {e}")

        all_ok = all("successfully" in r for r in report)
        return all_ok, " | ".join(report)

