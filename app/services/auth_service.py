import secrets
import time
from typing import Tuple, Optional
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app.repositories.base import BaseRepository
from app.models.user import User, PasswordResetToken
from app.services.reset_delivery_service import ResetDeliveryService
from app.utilities.validators import (
    validate_username,
    validate_email,
    validate_phone_number,
    normalize_phone_number,
)

GENERIC_RESET_MESSAGE = (
    "If an account matches that email or mobile number, a 6-digit verification code has been sent."
)
RESET_CODE_TTL_SECONDS = 900  # 15 minutes
MAX_RESET_ATTEMPTS = 5


class AuthService:
    def __init__(self, repository: BaseRepository):
        self.repo = repository

    def register_user(self, username: str, email: str, password: str, phone_number: Optional[str] = None) -> Tuple[bool, str, Optional[User]]:
        return self.register(username, email, password, phone_number=phone_number)

    def login_user(self, username_or_email: str, password: str) -> Tuple[bool, str, Optional[User]]:
        return self.login(username_or_email, password)

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self.get_user(user_id)

    @staticmethod
    def verify_password(password_hash: str, password: str) -> bool:
        return check_password_hash(password_hash, password)

    def register(self, username: str, email: str, password: str, phone_number: Optional[str] = None) -> Tuple[bool, str, Optional[User]]:
        valid_user, user_msg = validate_username(username)
        if not valid_user:
            return False, user_msg, None

        valid_email, clean_email = validate_email(email)
        if not valid_email:
            return False, clean_email, None

        clean_phone = None
        if phone_number is not None and str(phone_number).strip():
            valid_phone, phone_msg = validate_phone_number(str(phone_number))
            if not valid_phone:
                return False, phone_msg, None
            clean_phone = phone_msg

        if not password or len(password) < 6:
            return False, "Password must be at least 6 characters long.", None

        # Check duplicate email
        if self.repo.get_user_by_email(clean_email):
            return False, "An account with this email address already exists.", None

        # Check duplicate username
        if self.repo.get_user_by_username(user_msg):
            return False, "Username is already taken. Please choose another.", None

        # Check duplicate mobile number
        if clean_phone and self.repo.get_user_by_phone(clean_phone):
            return False, "An account with this mobile number already exists.", None

        pwd_hash = generate_password_hash(password, method='pbkdf2:sha256')
        user = User(
            username=user_msg,
            email=clean_email,
            phone_number=clean_phone,
            password_hash=pwd_hash,
            last_login_at=datetime.utcnow().isoformat()
        )
        saved_user = self.repo.create_user(user)
        return True, "Account registered successfully.", saved_user

    def login(self, username_or_email: str, password: str) -> Tuple[bool, str, Optional[User]]:
        if not username_or_email or not password:
            return False, "Username, Email, or Mobile Number and password are required.", None

        query = username_or_email.strip()
        user = self.repo.get_user_by_email(query) or self.repo.get_user_by_username(query)
        if not user:
            norm_phone = normalize_phone_number(query)
            if norm_phone:
                user = self.repo.get_user_by_phone(norm_phone)

        if not user or not check_password_hash(user.password_hash, password):
            # Generic error message to prevent user enumeration
            return False, "Invalid credentials.", None

        if not user.is_active:
            return False, "Account is disabled.", None

        user.last_login_at = datetime.utcnow().isoformat()
        user.updated_at = datetime.utcnow().isoformat()
        self.repo.update_user(user)

        return True, "Login successful.", user

    def _find_user_by_email_or_phone(self, identifier: str) -> Tuple[Optional[User], Optional[str]]:
        """Resolve a user from an email or mobile number. Returns (user, detected_channel)."""
        if not identifier or not isinstance(identifier, str):
            return None, None
        raw = identifier.strip()
        if '@' in raw:
            valid, clean_email = validate_email(raw)
            if not valid:
                return None, 'invalid_email'
            return self.repo.get_user_by_email(clean_email), 'email'

        valid_phone, clean_phone = validate_phone_number(raw)
        if not valid_phone:
            return None, 'invalid_phone'
        return self.repo.get_user_by_phone(clean_phone), 'sms'

    def request_password_reset(self, identifier: str, channel: str = "auto") -> Tuple[bool, str, Optional[str]]:
        """
        Create a 6-digit password reset code and deliver it via Email or SMS.
        Returns (valid_input, public_message, raw_code_for_dev_or_tests).
        """
        if not identifier or not str(identifier).strip():
            return False, "Please enter your registered email address or mobile number.", None

        raw = str(identifier).strip()
        if '@' in raw:
            valid_email, clean_email = validate_email(raw)
            if not valid_email:
                return False, clean_email, None
            user = self.repo.get_user_by_email(clean_email)
            detected_channel = 'email'
        else:
            valid_phone, clean_phone = validate_phone_number(raw)
            if not valid_phone:
                return False, "Please enter a valid email address or mobile number.", None
            user = self.repo.get_user_by_phone(clean_phone)
            detected_channel = 'sms'

        if not user or not user.is_active:
            return True, GENERIC_RESET_MESSAGE, None

        chosen_channel = channel.lower() if channel and channel.lower() in ('email', 'sms') else detected_channel
        if chosen_channel == 'sms' and not user.phone_number:
            return True, GENERIC_RESET_MESSAGE, None
        if chosen_channel == 'email' and not user.email:
            return True, GENERIC_RESET_MESSAGE, None

        target = user.phone_number if chosen_channel == 'sms' else user.email
        code = f"{secrets.randbelow(1000000):06d}"
        code_hash = generate_password_hash(code, method='pbkdf2:sha256')

        self.repo.invalidate_user_password_resets(user.user_id)
        reset_token = PasswordResetToken(
            user_id=user.user_id,
            channel=chosen_channel,
            target=target,
            code_hash=code_hash,
            expires_at=time.time() + RESET_CODE_TTL_SECONDS,
            attempts=0,
        )
        self.repo.save_password_reset(reset_token)

        if chosen_channel == 'sms':
            ResetDeliveryService.send_sms_code(target, code, user.username)
        else:
            ResetDeliveryService.send_email_code(target, code, user.username)

        return True, GENERIC_RESET_MESSAGE, code

    def reset_password(self, identifier: str, code: str, new_password: str) -> Tuple[bool, str]:
        if not identifier or not str(identifier).strip():
            return False, "Email address or mobile number is required."
        if not code or not str(code).strip().isdigit() or len(str(code).strip()) != 6:
            return False, "Verification code must be a 6-digit number."
        if not new_password or len(new_password) < 6:
            return False, "New password must be at least 6 characters long."

        user, detected = self._find_user_by_email_or_phone(str(identifier))
        if detected in ('invalid_email', 'invalid_phone') or not user or not user.is_active:
            return False, "Invalid or expired verification code."

        reset_token = self.repo.get_latest_password_reset(user.user_id)
        if not reset_token or reset_token.used_at is not None:
            return False, "Invalid or expired verification code."

        if time.time() > reset_token.expires_at:
            reset_token.used_at = datetime.utcnow().isoformat()
            self.repo.save_password_reset(reset_token)
            return False, "Verification code has expired. Please request a new one."

        if reset_token.attempts >= MAX_RESET_ATTEMPTS:
            reset_token.used_at = datetime.utcnow().isoformat()
            self.repo.save_password_reset(reset_token)
            return False, "Too many failed attempts. Please request a new verification code."

        if not check_password_hash(reset_token.code_hash, str(code).strip()):
            reset_token.attempts += 1
            if reset_token.attempts >= MAX_RESET_ATTEMPTS:
                reset_token.used_at = datetime.utcnow().isoformat()
            self.repo.save_password_reset(reset_token)
            return False, "Invalid or expired verification code."

        reset_token.used_at = datetime.utcnow().isoformat()
        self.repo.save_password_reset(reset_token)

        user.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
        user.updated_at = datetime.utcnow().isoformat()
        self.repo.update_user(user)
        return True, "Password reset successfully. You can now log in with your new password."

    def get_user(self, user_id: str) -> Optional[User]:
        if not user_id:
            return None
        return self.repo.get_user_by_id(user_id)

