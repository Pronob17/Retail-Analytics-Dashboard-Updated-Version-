# all the flask extension objects are imported here for object creation
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS


# the database object is created but is not connected to flask object yet
db = SQLAlchemy()
# similarly, jwt object is created without connection here to flask object
jwt = JWTManager()
# migrate object is created
migrate = Migrate()
# cors object is created
cors = CORS()
