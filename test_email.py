import os
import imaplib
import smtplib
from dotenv import load_dotenv

load_dotenv()

email_addr = os.getenv("EMAIL", "").strip()
password = os.getenv("PASSWORD", "").strip()
password_clean = password.replace(" ", "")
imap_server = os.getenv("IMAP_SERVER", "imap.gmail.com").strip()

print(f"Testing connection for: {email_addr}")
print(f"IMAP Server: {imap_server}")
print(f"Password length: {len(password_clean)} chars (without spaces)")

print("\n--- 1. Testing IMAP SSL (Port 993) ---")
try:
    mail = imaplib.IMAP4_SSL(imap_server)
    mail.login(email_addr, password)
    print("[SUCCESS] IMAP Login Success (with spaces)!")
    mail.logout()
except Exception as e:
    print(f"[FAIL] IMAP (with spaces): {repr(e)}")
    try:
        mail = imaplib.IMAP4_SSL(imap_server)
        mail.login(email_addr, password_clean)
        print("[SUCCESS] IMAP Login Success (without spaces)!")
        mail.logout()
    except Exception as e2:
        print(f"[FAIL] IMAP (without spaces): {repr(e2)}")

print("\n--- 2. Testing SMTP (Port 587) ---")
try:
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(email_addr, password)
    print("[SUCCESS] SMTP Login Success (with spaces)!")
    server.quit()
except Exception as e:
    print(f"[FAIL] SMTP (with spaces): {repr(e)}")
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(email_addr, password_clean)
        print("[SUCCESS] SMTP Login Success (without spaces)!")
        server.quit()
    except Exception as e2:
        print(f"[FAIL] SMTP (without spaces): {repr(e2)}")
