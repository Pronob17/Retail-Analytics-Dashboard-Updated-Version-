# Importing os library to create automated directory path as hardcoding will
# lead to errors.
import os

# Importing the Flask application object whose instance acts as the central
# object environment,
# jsonify is used to create mime-type application/json for the frontend to work
# on as it is returned as response.
from flask import Flask, jsonify

# From the config.py file Config class is selected as it sets the
# configurations and gets the key-value pairs from the
# .env.dev file.
from .config import Config
# All the extensions are stored in extensions package and are being imported
# here for lazy loading, luckily all the
# extensions comes with init_app() function that is used to connect the
# extensions object to the application object.
from .extensions import (
    db,
    jwt,
    migrate,
    cors,
    User,
    setup_logging,
    register_error_handlers,
    limiter,
    mail,
    cache

)
# From the core package we have imported the blueprints to be registered here
# and hence register the operations to the
# 'app' Flask application object.
from .core import (
    auth_bp,
    post_bp,
    calc_bp
)


# This is the application factory method where the create_app() function
# is created for lazy loading, and the Flask when
# run automatically looks for this create_app() function. We can create
# multiple instances, say, one for testing the
# app and another for the real usage.
def create_app(test_config=None):
    """
        The Application Factory: The central 'engine room' of the project.

        This pattern is chosen over a global 'app' object to ensure:
        1. Modular Testing: We can inject 'test_config' to run unit tests
            without
           touching the actual 'backend.sqlite' database.
        2. Scalability: It prevents 'Circular Imports' by allowing extensions
           (like DB and JWT) to be defined in separate files and 'attached'
            later.
        3. Environment Isolation: It handles the transition between local
            development on Linux Mint and the eventual 2027 production
            deployment.

        :return: Flask Application Object
        """
    # The WSGI application object is being created here that acts as the
    # central registry.
    app = Flask(__name__, instance_relative_config=False)

    # Data from the config.py file is added here, that configures the various
    # parameters for security, database url etc.
    # First it checks if there is any test_config file, if not then the main
    # config.py is used.
    if test_config is None:
        app.config.from_object(Config)
    else:
        app.config.from_mapping(test_config)

    # Here, if the instance directory is not present, os library creates it
    # and if there is, we are simply moving on.
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # ── CORS – allow frontend origins (update for production) ──
    # The flask extension for handling Cross Origin Resource Sharing (CORS)
    # is initialized here by passing it
    # app object.
    """
    NOTE: cors will not be required for my future cases in production as we
            will be using docker and nginx and from the same origin.
    """
    cors.init_app(
        app=app,
        resources={
            r"/*": {
                # This regex automatically matches localhost or your
                # local 192.168.1.x subnet on ANY port
                "origins": r"http://(localhost|192\.168\.1\.\d+)(:\d+)?"
            }
        }
    )

    # ── JWTManager - Registers the jwt object to the app instance
    # This callback is the "Identity Bridge" between the stateless JWT
    # and the stateful Database.
    # It allows Flask-JWT-Extended to automatically populate
    # the 'current_user' object.
    jwt.init_app(app)

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        """
                Automatically converts the 'sub' (subject) claim from a decoded
                JWT into a SQLAlchemy User object.

                Logic Flow:
                1. Decodes the incoming 'Authorization: Bearer <token>' header.
                2. Extracts the 'sub' field (which we set as the User.id
                    during login).
                3. Attempts to query the database using SQLAlchemy's
                    Identity Map.
                4. If found, the User object is attached to the request
                    context.
                   This enables the use of `current_user` in any
                    @jwt_required() route.
                """
        # identity represents the 'sub' claim in the JWT payload.
        identity = jwt_data['sub']
        try:
            # We cast to int() because JWT claims are often stored as strings;
            # User.query.get() is an O(1) operation if the user is already
            # in the session.
            return db.session.get(User, int(identity))
        except (ValueError, TypeError):
            # If the ID is malformed or the user was deleted from the DB,
            # returning None will trigger a 401 Unauthorized automatically.
            return None

    # Initializing cache
    cache.init_app(app)

    # Initializing the db database and connecting the database here to
    # 'app' object.
    db.init_app(app)

    # Initializing the migrate instance and connecting the migrate object to
    # 'app' object.
    migrate.init_app(app, db)

    # Initializing the mail password recovery service.
    mail.init_app(app)

    # Registering authorization, posts and calculation blueprint to 'app'
    # instance object.
    app.register_blueprint(auth_bp, url_prefix='/api/authentications')
    app.register_blueprint(post_bp, url_prefix='/api/posts')
    app.register_blueprint(calc_bp, url_prefix='/api/calculations')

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
    # Initializing the limiter instance and connecting the limiter object to
    # 'app' object atlast.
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
    # 2. Configuration: Environmental variables and .env.dev secrets were
    #       injected.
    # 3. Extension Attachment: DB, JWT, and CORS were 'lazy-loaded'
    #       onto the app.
    # 4. Routing: Blueprints (Auth, Posts, Calc) were registered
    #       to the URL map.
    #
    # The factory now returns this fully-equipped 'app' object to the caller
    # (usually the 'run.py' entry point or a WSGI server like
    #   Gunicorn/Waitress),
    # ready to begin listening for incoming HTTP traffic.

    @app.route('/test-error')
    def test_error():
        return 1 / 0  # This triggers a crash

    @app.route('/health', methods=['GET'])
    @limiter.exempt
    def health_check():
        return {"status": "healthy"}, 200

    @app.route('/test-cache')
    def test_cache():
        """Test endpoint to verify cache is working"""
        import valkey
        from flask import jsonify

        try:
            # Try to set a value using Flask-Cache
            cache.set('test_key', 'Hello from Valkey!', timeout=60)
            value = cache.get('test_key')
            cache_status = "Connected"
            cache_message = "Cache is working!"
        except Exception as e:
            value = None
            cache_status = "Error"
            cache_message = f"Cache connection failed: {str(e)}"
            app.logger.error(f"Cache error: {str(e)}")

        # Test direct Valkey connection
        try:
            # ✅ Use CACHE_REDIS_HOST (not CACHE_VALKEY_HOST)
            client = valkey.Valkey(
                host=app.config.get('CACHE_REDIS_HOST', 'valkey'),  # ← Fixed
                port=int(app.config.get('CACHE_REDIS_PORT', 6379)),  # ← Fixed
                decode_responses=True,
                socket_connect_timeout=5
            )
            client.ping()
            valkey_status = "Connected"
            valkey_message = "Valkey server is reachable"
        except Exception as e:
            valkey_status = "Error"
            valkey_message = f"Valkey connection failed: {str(e)}"
            app.logger.error(f"Valkey error: {str(e)}")

        return jsonify({
            'cache': {
                'status': cache_status,
                'message': cache_message,
                'test_value': value,
            },
            'valkey': {
                'status': valkey_status,
                'message': valkey_message,
            },
            'config': {
                # ✅ Use CACHE_REDIS_HOST (not CACHE_VALKEY_HOST)
                'host': app.config.get('CACHE_REDIS_HOST'),
                'port': app.config.get('CACHE_REDIS_PORT'),
                'db': app.config.get('CACHE_REDIS_DB'),
                'type': app.config.get('CACHE_TYPE'),
                'url': app.config.get('CACHE_REDIS_URL'),
            }
        })

    return app


