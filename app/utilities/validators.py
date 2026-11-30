import re
from app.utilities.constants import MIN_DURATION_MINUTES, MAX_DURATION_MINUTES

def validate_username(username: str) -> tuple[bool, str]:
    if not username or not isinstance(username, str):
        return False, "Username is required."
    
    cleaned = username.strip()
    if len(cleaned) < 2:
        return False, "Username must be at least 2 characters long."
    if len(cleaned) > 20:
        return False, "Username must be 20 characters or less."
    if not re.match(r'^[a-zA-Z0-9_\-\s]+$', cleaned):
        return False, "Username contains invalid characters."
        
    return True, cleaned

def validate_session_code(code: str) -> tuple[bool, str]:
    if not code or not isinstance(code, str):
        return False, "Session code is required."
        
    cleaned = code.strip().upper()
    if not re.match(r'^[A-Z0-9]{6}$', cleaned):
        return False, "Session code must be exactly 6 alphanumeric characters."
        
    return True, cleaned

def validate_duration(duration: int, field_name: str = "Duration") -> tuple[bool, str]:
    try:
        val = int(duration)
        if val < MIN_DURATION_MINUTES or val > MAX_DURATION_MINUTES:
            return False, f"{field_name} must be between {MIN_DURATION_MINUTES} and {MAX_DURATION_MINUTES} minutes."
        return True, ""
    except (ValueError, TypeError):
        return False, f"Invalid value for {field_name}."

def validate_interval(interval: int, field_name: str = "Long break interval") -> tuple[bool, str]:
    try:
        val = int(interval)
        if val < 2 or val > 8:
            return False, f"{field_name} must be between 2 and 8 focus sessions."
        return True, ""
    except (ValueError, TypeError):
        return False, f"Invalid value for {field_name}."


def normalize_phone_number(phone: str) -> str:
    """Normalize mobile number by stripping spaces, dashes, and parentheses."""
    if not phone or not isinstance(phone, str):
        return ""
    cleaned = re.sub(r'[\s\-\(\)]+', '', phone.strip())
    if cleaned.startswith('00'):
        cleaned = '+' + cleaned[2:]
    return cleaned


def validate_phone_number(phone: str) -> tuple[bool, str]:
    """Validate an international or local mobile number (10 to 15 digits, optional leading +)."""
    cleaned = normalize_phone_number(phone)
    if not cleaned:
        return False, "Mobile number is required."
    if not re.match(r'^\+?[0-9]{10,15}$', cleaned):
        return False, "Mobile number must contain 10 to 15 digits (e.g. +919876543210 or 9876543210)."
    return True, cleaned


def validate_email(email: str) -> tuple[bool, str]:
    if not email or not isinstance(email, str):
        return False, "Email address is required."
    cleaned = email.strip().lower()
    if not re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', cleaned):
        return False, "Invalid email address format."
    return True, cleaned

