# config file
import os
from datetime import timedelta
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv()


class Config:
    """
    DYNAMIC CONFIGURATION MATRIX

    Strictly reads runtime keys directly from the host system environment.
    Automatically detects local vs production execution context to toggle
    cookie domains and security rules cleanly.
    """
    # Core Security Keys (Fail-fast mechanics)
    SECRET_KEY = os.environ['SECRET_KEY']
    JWT_SECRET_KEY = os.environ['JWT_SECRET_KEY']

    # JWT Storage & Delivery Architecture
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_ACCESS_COOKIE_NAME = "access_token_cookie"
    JWT_REFRESH_COOKIE_NAME = "refresh_token_cookie"

    # Double-Submit CSRF Protection Matrix
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_CSRF_CHECK_FORM = True
    JWT_ACCESS_CSRF_COOKIE_NAME = "csrf_access_token"
    JWT_REFRESH_CSRF_COOKIE_NAME = "csrf_refresh_token"
    JWT_ACCESS_CSRF_HEADER_NAME = "X-CSRF-TOKEN"

    # Token Expiration Windows
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    # Database Infrastructure Binding
    SQLALCHEMY_DATABASE_URI = os.environ['DATABASE_URL']
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Security Rate Limiter Storage Engine
    RATELIMIT_STORAGE_URI = os.environ['RATELIMIT_STORAGE_URI']

    # =========================================================================
    # ENVIRONMENT AUTO-DETECTION MATRIX
    # =========================================================================
    # We check if a DOMAIN_NAME env var exists. If it doesn't, we fall back to local dev mode.
    TARGET_DOMAIN = os.environ.get('DOMAIN_NAME', 'localhost')

    if TARGET_DOMAIN == 'localhost':
        # --- LOCAL DEVELOPMENT RULES ---
        logger.info("Initializing application in LOCAL DEVELOPMENT mode.")
        JWT_COOKIE_SECURE = False  # Allows cookies over plain http:// for local testing
        JWT_COOKIE_DOMAIN = None  # None lets 'localhost' and 'api.localhost' share cookies naturally
        JWT_COOKIE_SAMESITE = "Lax"
    else:
        # --- PRODUCTION DEPLOYMENT RULES ---
        logger.info(f"Initializing application in PRODUCTION mode bound to {TARGET_DOMAIN}")
        JWT_COOKIE_SECURE = True  # Enforces secure HTTPS-only cookies in production
        JWT_COOKIE_DOMAIN = f".{TARGET_DOMAIN}"  # Dynamically adds the leading dot (e.g., .purohitvision.com)
        JWT_COOKIE_SAMESITE = "Lax"

    # ==================== EMAIL CONFIG ====================
    MAIL_SERVER = 'smtp.gmail.com'  # Change if using other provider
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', MAIL_USERNAME)

    # Password Reset Token Expiry (seconds)
    PASSWORD_RESET_TOKEN_EXPIRY = 3600  # 1 hour

    # ==================== CACHE CONFIG ====================
    # ==================== CACHE CONFIG ====================
    # ✅ Fix: Use RedisCache with correct variable names
    CACHE_TYPE = "RedisCache"
    CACHE_REDIS_HOST = os.getenv('VALKEY_HOST', 'valkey')  # ← Changed from CACHE_VALKEY_HOST
    CACHE_REDIS_PORT = int(os.getenv('VALKEY_PORT', 6379))  # ← Changed from CACHE_VALKEY_PORT
    CACHE_REDIS_DB = int(os.getenv('VALKEY_DB', 0))  # ← Added
    CACHE_REDIS_URL = os.getenv('RATELIMIT_STORAGE_URI', 'redis://valkey:6379/0')  # ← Added
    CACHE_KEY_PREFIX = 'rad_cache:'
    CACHE_DEFAULT_TIMEOUT = 300
    CACHE_REDIS_SOCKET_TIMEOUT = 5
    CACHE_REDIS_CONNECT_RETRY = 3
