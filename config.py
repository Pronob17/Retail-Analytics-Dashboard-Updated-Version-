import os
from datetime import timedelta
# this function from the library is used to parse/convert the .env.dev file specs to the required configurations as defined
# there
from dotenv import load_dotenv
import logging
logger = logging.getLogger(__name__)

# Get the directory of this config.py file (the root)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# This looks for a .env.dev file and loads the variables into the environment
load_dotenv()


# This is the Config class that is imported to the main file and the mapped key-values are used to configure the flask
# application object
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError('No SECRET_KEY set in .env.dev file!')

    # ── JWT configuration with short access + long refresh ──
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    if not JWT_SECRET_KEY:
        raise ValueError('No JWT_SECRET_KEY set in .env.dev file!')

    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_ACCESS_COOKIE_NAME = "access_token_cookie"
    JWT_REFRESH_COOKIE_NAME = "refresh_token_cookie"
    JWT_COOKIE_SECURE = os.environ.get('JWT_COOKIE_SECURE', 'False').lower() == 'true'  # ← set True in production (HTTPS). Very Important.
    JWT_COOKIE_SAMESITE = "Strict"
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_CSRF_CHECK_FORM = True
    JWT_ACCESS_CSRF_COOKIE_NAME = "csrf_access_token"
    JWT_REFRESH_CSRF_COOKIE_NAME = "csrf_refresh_token"
    JWT_ACCESS_CSRF_HEADER_NAME = "X-CSRF-TOKEN"

    # Short access (security) + long refresh (good UX + silent renewal)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)  # ← reduced to 15 min (standard)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    # Manually point to the instance folder
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(
        BASE_DIR, 'instance', 'rad.sqlite'
    )
    # to check which database this connected to...
    if SQLALCHEMY_DATABASE_URI == os.environ.get('DATABASE_URL'):
        print("POSTGRESQL database connected successfully")
    elif SQLALCHEMY_DATABASE_URI.startswith('sqlite:///'):
        print("SQLite database connected successfully")
    elif SQLALCHEMY_DATABASE_URI is None:
        raise ValueError("No database connection string provided")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    RATELIMIT_STORAGE_URI = os.environ.get('RATELIMIT_STORAGE_URI', 'redis://redis:6379/0')
