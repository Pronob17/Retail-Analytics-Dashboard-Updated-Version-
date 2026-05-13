# Importing os library to create automated directory path as hardcoding will lead to errors.
import os

# Importing the Flask application object whose instance acts as the central object environment,
# jsonify is used to create mime-type application/json for the frontend to work on as it is returned as response.
from flask import Flask, jsonify

# From the config.py file Config class is selected as it sets the configurations and gets the key-value pairs from the
# .env file.
from config import Config
# All the extensions are stored in extensions package and are being imported here for lazy loading, luckily all the
# extensions comes with init_app() function that is used to connect the extensions object to the application object.
from .extensions import (
    db,
    jwt,
    migrate,
    cors,
    User,
    setup_logging,
    register_error_handlers,
    limiter

)
# From the core package we have imported the blueprints to be registered here and hence register the operations to the
# 'app' Flask application object.
from .core import (
    auth_bp,
    post_bp,
    calc_bp
)


# This is the application factory method where the create_app() function is created for lazy loading, and the Flask when
# run automatically looks for this create_app() function. We can create multiple instances, say, one for testing the
# app and another for the real usage.
def create_app(test_config=None):
    """
        The Application Factory: The central 'engine room' of the project.

        This pattern is chosen over a global 'app' object to ensure:
        1. Modular Testing: We can inject 'test_config' to run unit tests without
           touching the actual 'rad.sqlite' database.
        2. Scalability: It prevents 'Circular Imports' by allowing extensions
           (like DB and JWT) to be defined in separate files and 'attached' later.
        3. Environment Isolation: It handles the transition between local development
           on Linux Mint and the eventual 2027 production deployment.

        :return: Flask Application Object
        """
    # The WSGI application object is being created here that acts as the central registry.
    app = Flask(__name__, instance_relative_config=False)

    # Data from the config.py file is added here, that configures the various parameters for security, database url etc.
    # First it checks if there is any test_config file, if not then the main config.py is used.
    if test_config is None:
        app.config.from_object(Config)
    else:
        app.config.from_mapping(test_config)

    # Here, if the instance directory is not present, os library creates it and if there is, we are simply moving on.
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # ── CORS – allow frontend origins (update for production) ──
    # The flask extension for handling Cross Origin Resource Sharing (CORS) is initialized here by passing it
    # app object.
    cors.init_app(app,
         supports_credentials=True,
         origins=[
             "http://localhost:3000",  # bro's local address
             "http://127.0.0.1:3000",
             "http://localhost:5173",
             "https://your-frontend-domain.com",  # ← replace with real domain later
         ],
         allow_headers=["Content-Type", "X-CSRF-TOKEN"],
         expose_headers=["X-CSRF-TOKEN"],
         methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

    # ── JWTManager - Registers the jwt object to the app instance
    # This callback is the "Identity Bridge" between the stateless JWT and the stateful Database.
    # It allows Flask-JWT-Extended to automatically populate the 'current_user' object.
    jwt.init_app(app)
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        """
                Automatically converts the 'sub' (subject) claim from a decoded JWT into a SQLAlchemy User object.

                Logic Flow:
                1. Decodes the incoming 'Authorization: Bearer <token>' header.
                2. Extracts the 'sub' field (which we set as the User.id during login).
                3. Attempts to query the database using SQLAlchemy's Identity Map.
                4. If found, the User object is attached to the request context.
                   This enables the use of `current_user` in any @jwt_required() route.
                """
        # identity represents the 'sub' claim in the JWT payload.
        identity = jwt_data['sub']
        try:
            # We cast to int() because JWT claims are often stored as strings;
            # User.query.get() is an O(1) operation if the user is already in the session.
            return db.session.get(User, int(identity))
        except (ValueError, TypeError):
            # If the ID is malformed or the user was deleted from the DB,
            # returning None will trigger a 401 Unauthorized automatically.
            return None

    # Initializing the db database and connecting the database here to 'app' object.
    db.init_app(app)

    # Initializing the migrate instance and connecting the migrate object to 'app' object.
    migrate.init_app(app, db)

    # Registering authorization, posts and calculation blueprint to 'app' instance object.
    app.register_blueprint(auth_bp)
    app.register_blueprint(post_bp)
    app.register_blueprint(calc_bp)

    # Base route link broadcasting in the base page of server,
    # for personal use currently but later needs to be removed preferably, we will see.
    @app.route('/', methods=['GET'])
    def index():
        return jsonify(
            {
                "name": "Flask Retail Analytics App.",
                "version": "1.0",
                "description": "Retail analytics app for simple & complex calculations and posts",
                "endpoints": {
                    "auth": {
                        "register": "POST /auth/register",
                        "login": "POST /auth/login",
                        "profile": "GET /auth/profile (protected)",
                        "logout": "POST /auth/logout (protected)",
                        "refresh": "POST /auth/refresh (protected – silent token renewal)",
                    },
                    "blog": {
                        "list_posts": "GET /posts",
                        "create_post": "POST /posts (protected)",
                        "get_post": "GET /posts/<id>",
                        "update_post": "PUT /posts/<id> (protected)",
                        "delete_post": "DELETE /posts/<id> (protected)",
                        "my_posts": "GET /posts/my (protected)",
                    },
                    "calculations": {
                        "kpi": "POST /kpi (protected)",
                        "ml": "POST /ml (protected)",
                        "preview": "GET /preview (protected)",
                    }
                },
                "docs": "Coming soon here too."
            }
        ), 200

    # To check for the debug configuration testing,
    # ── SYSTEM DIAGNOSTICS & ENVIRONMENT VALIDATION ──
    # This route acts as a 'Health Check' for the application's configuration state.
    # It allows for real-time verification of critical environment variables without
    # exposing the actual secret values, maintaining security during development.
    @app.route('/debug-config')
    def debug_config():
        """
        Diagnostic endpoint to verify that the Application Factory has correctly
        loaded configuration from the root Config class, .env files, or instance/config.py.

        Usage:
        Hit this endpoint via browser or Insomnia/Postman to confirm that the
        database URI is absolute and that security keys are initialized.
        """
        return jsonify({
            # Check if security keys exist in memory without leaking the actual strings.
            "SECRET_KEY_set": bool(app.config.get('SECRET_KEY')),
            "JWT_SECRET_KEY_set": bool(app.config.get('JWT_SECRET_KEY')),

            # Verify the security state of JWT cookies (Crucial for the React handshake).
            "JWT_COOKIE_SECURE": app.config.get('JWT_COOKIE_SECURE'),

            # Confirm the absolute path of the SQLite database to avoid 'Database not found' errors.
            "SQLALCHEMY_DATABASE_URI": app.config.get('SQLALCHEMY_DATABASE_URI')
        })

    # ====================== FINAL SETUP ======================
    # These must be called after blueprints are registered
    # Setting up the logging first
    setup_logging(app)
    # Setting up the error handling
    register_error_handlers(app)

    # FIX: Explicitly tell the limiter to use the URI from the app config
    # This prevents it from falling back to the 'localhost' default
    if app.config.get("RATELIMIT_STORAGE_URI"):
        limiter.storage_uri = app.config.get("RATELIMIT_STORAGE_URI")
    # Initializing the limiter instance and connecting the limiter object to 'app' object atlast.
    limiter.init_app(app)

    # Log Successful app startup
    app.logger.info('RAD Application Factory created successfully.')
    app.logger.info(f'Registered Blueprints: auth, posts, calculations')
    app.logger.info('Flask-Limiter initialized with Redis backend')

    # =========================================================================
    # FINAL ASSEMBLY COMPLETE: Return the Application Instance
    # =========================================================================
    # At this point, the 'app' object has undergone its full lifecycle:
    # 1. Initialization: The WSGI kernel was birthed via Flask(__name__).
    # 2. Configuration: Environmental variables and .env secrets were injected.
    # 3. Extension Attachment: DB, JWT, and CORS were 'lazy-loaded' onto the app.
    # 4. Routing: Blueprints (Auth, Posts, Calc) were registered to the URL map.
    #
    # The factory now returns this fully-equipped 'app' object to the caller
    # (usually the 'run.py' entry point or a WSGI server like Gunicorn/Waitress),
    # ready to begin listening for incoming HTTP traffic.

    @app.route('/test-error')
    def test_error():
        return 1 / 0  # This triggers a crash

    return app


