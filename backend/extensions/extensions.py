# All the flask extension objects are imported here for object instance creation.
import os
from flask_caching import Cache
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_mail import Mail
from flask_apscheduler import APScheduler

# This ensures it looks for the service name 'redis' defined in your YAML
redis_host = os.getenv("RATELIMIT_STORAGE_URI", "redis://redis:6379/0")


# The database object instance is created but is not connected to flask 'app' object yet.
db = SQLAlchemy()

# Similarly, jwt object is instantiated without connecting to flask object.
jwt = JWTManager()

# Migrate object instance is created.
migrate = Migrate()

# CORS object instance is created.
cors = CORS()

#Limiter instance is created
# FIX: Change storage_uri to use the redis_host variable
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=['200 per day', '50 per hour'],
    storage_uri=redis_host,           # <-- Use the variable, not the string!
    strategy="fixed-window",
    headers_enabled=True,
    swallow_errors=False
)

# Mail recovery service
mail = Mail()

# Adding cache instance
cache = Cache()

# scheduler need to be added later, up for debate, we will see
scheduler = APScheduler()
