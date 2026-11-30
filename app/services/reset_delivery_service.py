import base64
import smtplib
import urllib.parse
import urllib.request
from email.message import EmailMessage
from app.config import Config
from app.utilities.logger import logger


class ResetDeliveryService:
    """Dispatches password reset verification codes via SMTP Email or Twilio SMS."""

    @staticmethod
    def send_email_code(to_email: str, code: str, username: str) -> bool:
        smtp_host = Config.SMTP_HOST
        if not smtp_host:
            if Config.DEBUG:
                logger.info(f"[DEV] Email password reset code for {username} ({to_email}): {code}")
            else:
                logger.warning(f"SMTP_HOST not configured; email reset code for {to_email} was not dispatched.")
            return True

        msg = EmailMessage()
        msg['Subject'] = 'FocusSync Password Reset Code'
        msg['From'] = Config.SMTP_FROM or Config.SMTP_USER or 'noreply@focussync.app'
        msg['To'] = to_email
        msg.set_content(
            f"Hi {username},\n\n"
            f"Your FocusSync password reset code is: {code}\n\n"
            f"This code expires in 15 minutes. If you did not request this, you can safely ignore this email.\n"
        )

        try:
            with smtplib.SMTP(smtp_host, Config.SMTP_PORT, timeout=10) as server:
                if Config.SMTP_USE_TLS:
                    server.starttls()
                if Config.SMTP_USER and Config.SMTP_PASSWORD:
                    server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
                server.send_message(msg)
            logger.info(f"Password reset email sent to {to_email}")
            return True
        except Exception as exc:
            logger.error(f"Failed to send password reset email to {to_email}: {exc}")
            return False

    @staticmethod
    def send_sms_code(to_phone: str, code: str, username: str) -> bool:
        sid = Config.TWILIO_ACCOUNT_SID
        token = Config.TWILIO_AUTH_TOKEN
        from_number = Config.TWILIO_FROM_NUMBER

        if not (sid and token and from_number):
            if Config.DEBUG:
                logger.info(f"[DEV] SMS password reset code for {username} ({to_phone}): {code}")
            else:
                logger.warning(f"Twilio not configured; SMS reset code for {to_phone} was not dispatched.")
            return True

        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
        body = urllib.parse.urlencode({
            'To': to_phone,
            'From': from_number,
            'Body': f"FocusSync: Hi {username}, your password reset code is {code}. It expires in 15 minutes."
        }).encode('utf-8')

        auth_bytes = f"{sid}:{token}".encode('utf-8')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')

        req = urllib.request.Request(
            url,
            data=body,
            headers={
                'Authorization': f'Basic {auth_b64}',
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            method='POST'
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    logger.info(f"Password reset SMS sent to {to_phone}")
                    return True
            return False
        except Exception as exc:
            logger.error(f"Failed to send password reset SMS to {to_phone}: {exc}")
            return False
