from dataclasses import dataclass, field
from datetime import datetime
import uuid

@dataclass
class User:
    user_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    username: str = ""
    email: str = ""
    phone_number: str = None
    password_hash: str = ""
    is_active: bool = True
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_login_at: str = None

    def to_dict(self, include_sensitive=False):
        data = {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "phone_number": self.phone_number,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_login_at": self.last_login_at
        }
        if include_sensitive:
            data["password_hash"] = self.password_hash
        return data


@dataclass
class PasswordResetToken:
    reset_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    channel: str = "email"  # 'email' or 'sms'
    target: str = ""
    code_hash: str = ""
    expires_at: float = 0.0
    attempts: int = 0
    used_at: str = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
