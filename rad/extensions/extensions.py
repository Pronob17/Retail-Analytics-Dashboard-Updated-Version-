# All the flask extension objects are imported here for object instance creation.
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS


# The database object instance is created but is not connected to flask 'app' object yet.
db = SQLAlchemy()
# Similarly, jwt object is instantiated without connecting to flask object.
jwt = JWTManager()
# Migrate object instance is created.
migrate = Migrate()
# CORS object instance is created.
cors = CORS()
