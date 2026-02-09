import os
from datetime import timedelta
from flask import Flask, jsonify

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

    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-insecure-change-me'),

        # ── JWT configuration with short access + long refresh ──
        JWT_SECRET_KEY=os.environ.get('JWT_SECRET_KEY', 'jwt-dev-insecure-change-me'),
        JWT_TOKEN_LOCATION=["cookies"],
        JWT_ACCESS_COOKIE_NAME="access_token_cookie",
        JWT_REFRESH_COOKIE_NAME="refresh_token_cookie",
        JWT_COOKIE_SECURE=False,  # ← set True in production (HTTPS). Very Important.
        JWT_COOKIE_SAMESITE="Strict",
        JWT_COOKIE_CSRF_PROTECT=True,
        JWT_CSRF_CHECK_FORM=True,
        JWT_ACCESS_CSRF_COOKIE_NAME="csrf_access_token",
        JWT_REFRESH_CSRF_COOKIE_NAME="csrf_refresh_token",
        JWT_ACCESS_CSRF_HEADER_NAME="X-CSRF-TOKEN",

        # Short access (security) + long refresh (good UX + silent renewal)
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(minutes=15),  # ← reduced to 15 min (standard)
        JWT_REFRESH_TOKEN_EXPIRES=timedelta(days=30),

        SQLALCHEMY_DATABASE_URI='sqlite:///' + os.path.join(app.instance_path, 'rad.sqlite'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    if test_config is None:
        app.config.from_pyfile('config.py', silent=True)
    else:
        app.config.from_mapping(test_config)

    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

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

    return app


