# All the flask extension objects are imported here for object instance creation.
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# The database object instance is created but is not connected to flask 'app' object yet.
db = SQLAlchemy()

# Similarly, jwt object is instantiated without connecting to flask object.
jwt = JWTManager()

# Migrate object instance is created.
migrate = Migrate()

# CORS object instance is created.
cors = CORS()

#Limiter instance is created
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=['200 per day', '50 per hour'],
    storage_uri="redis://localhost:6379",
    strategy="fixed-window",
    headers_enabled=True,            # This forces the inclusion of Retry-After headers
    swallow_errors=False            # Set True in productions to prevent errors to crash request
)
