import os
from flask import Flask, jsonify

from config import Config
from .extensions import (
    db,
    jwt,
    migrate,
    cors,
    User
)
from .core import (
    auth_bp,
    post_bp,
    calc_bp
)


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    # Data from the config.py file is added here
    app.config.from_object(Config)

    if test_config is None:
        app.config.from_pyfile('config.py', silent=True)
    else:
        app.config.from_mapping(test_config)

    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Setting Database URI here
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(
        app.instance_path, 'rad.sqlite'
    )

    # ── CORS – allow frontend origins (update for production) ──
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

    jwt.init_app(app)
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = jwt_data['sub']
        try:
            return User.query.get(int(identity))
        except (ValueError, TypeError):
            return None

    # connecting the database
    db.init_app(app)

    # connecting the migrate object
    migrate.init_app(app, db)

    # registering authorization, posts and calculation blueprint
    app.register_blueprint(auth_bp)
    app.register_blueprint(post_bp)
    app.register_blueprint(calc_bp)

    # base route link broadcasting in the base page of server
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
                        "kpi": "POST /kpi (protected)"
                    }
                },
                "docs": "Coming soon here too."
            }
        ), 200

    # to check for the debug configuration testing
    @app.route('/debug-config')
    def debug_config():
        return jsonify({
            "SECRET_KEY_set": bool(app.config.get('SECRET_KEY')),
            "JWT_SECRET_KEY_set": bool(app.config.get('JWT_SECRET_KEY')),
            "JWT_COOKIE_SECURE": app.config.get('JWT_COOKIE_SECURE'),
            "SQLALCHEMY_DATABASE_URI": app.config.get('SQLALCHEMY_DATABASE_URI')
        })

    return app


