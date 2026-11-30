import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DEFAULT_INSECURE_SECRET = 'focussync-secret-key-super-secure-2026'
    SECRET_KEY = os.environ.get('SECRET_KEY', DEFAULT_INSECURE_SECRET)
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() in ('true', '1', 't')
    PUBLIC_BASE_URL = os.environ.get('PUBLIC_BASE_URL', '')
    GOOGLE_SITE_VERIFICATION = os.environ.get('GOOGLE_SITE_VERIFICATION', '')

    # Cookie security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() in ('true', '1', 't')
    
    # PostgreSQL / Supabase Database configuration
    DB_HOST = os.environ.get('DATABASE_HOST') or os.environ.get('POSTGRES_HOST') or os.environ.get('MYSQL_HOST', '')
    DB_PORT = int(os.environ.get('DATABASE_PORT') or os.environ.get('POSTGRES_PORT') or os.environ.get('MYSQL_PORT', 5432))
    DB_USER = os.environ.get('DATABASE_USER') or os.environ.get('POSTGRES_USER') or os.environ.get('MYSQL_USER', '')
    DB_PASSWORD = os.environ.get('DATABASE_PASSWORD') or os.environ.get('POSTGRES_PASSWORD') or os.environ.get('MYSQL_PASSWORD', '')
    DB_NAME = os.environ.get('DATABASE_NAME') or os.environ.get('POSTGRES_DB') or os.environ.get('MYSQL_DB', 'postgres')
    DB_SSLMODE = os.environ.get('DATABASE_SSLMODE', 'require')

    # Backward compatibility aliases
    MYSQL_HOST = DB_HOST
    MYSQL_PORT = DB_PORT
    MYSQL_USER = DB_USER
    MYSQL_PASSWORD = DB_PASSWORD
    MYSQL_DB = DB_NAME
    
    # SocketIO CORS configuration
    SOCKETIO_CORS_ORIGINS = os.environ.get('SOCKETIO_CORS_ORIGINS', '*')

    # Email (SMTP) configuration for password reset
    SMTP_HOST = os.environ.get('SMTP_HOST', '')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USER = os.environ.get('SMTP_USER', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
    SMTP_FROM = os.environ.get('SMTP_FROM', '')
    SMTP_USE_TLS = os.environ.get('SMTP_USE_TLS', 'True').lower() in ('true', '1', 't')

    # SMS (Twilio) configuration for mobile password reset
    TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
    TWILIO_FROM_NUMBER = os.environ.get('TWILIO_FROM_NUMBER', '')
    
    # Defaults
    DEFAULT_FOCUS_MINUTES = 25
    DEFAULT_SHORT_BREAK_MINUTES = 5
    DEFAULT_LONG_BREAK_MINUTES = 15
    MAX_PARTICIPANTS = 5
