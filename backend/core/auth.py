# NOTE: Need to blacklist the tokens.

from flask import (
    # A Blueprint is a "plug-and-play" module that records routes
    # and logic in a dormant state so they can be bolted onto
    # the main application later.
    Blueprint,
    # The request object is a thread-safe "work order" that holds all the data
    #  (headers, form data, JSON) for asingle specific incoming HTTP call.
    request,
    # The jsonify() function is a utility that converts Python dictionaries
    # or lists into a JSON-formatted string and wraps them in a Response object
    #  with the correct application/json header.
    jsonify,
    # The url mapper.
    url_for,
    # current user app
    current_app,
)

from flask_jwt_extended import (
    # Generates a short-lived "entry pass" (usually 15 mins) that
    # identifies the user to the server.
    create_access_token,
    # Generates a long-lived "master key" (usually 30 days) used solely to
    # get a new entry pass when it expires.
    create_refresh_token,
    # A "security guard" decorator that blocks a route unless a valid,
    # unexpired token is found in the request.
    jwt_required,
    # A global variable that automatically fetches and holds the User object
    # from the database for the person
    # currently logged in.
    current_user,
    # Wraps the access token in a secure, HttpOnly cookie so the browser
    # handles it automatically.
    set_access_cookies,
    # Wraps the refresh token in its own secure cookie, keeping it separate
    # from the access token for safety.
    set_refresh_cookies,
    # Tells the browser to delete the cookies, effectively "locking the door"
    # and logging the user out.
    unset_jwt_cookies,
    # A tool to extract just the User ID (or "sub" claim) from the current
    # token without hitting the database.
    get_jwt_identity
)

from argon2 import (
    # The "industrial-grade forging press" that turns a plain-text password
    # into a mathematically unique,
    # un-crackable hash string using memory-hard computation.
    PasswordHasher,
    # A set of "alarm triggers" that catch specific mechanical failures,
    # such as trying to verify a password against a hash that was tampered with
    # or formatted incorrectly.
    exceptions
)
# A "structural integrity report" triggered when incoming data fails to meet
# your defined specs
# (e.g., a string was sent where an integer was expected).
from pydantic import ValidationError

# taking all the db (SQLAlchemy object), User class (database model schema) and
# AuthPydantic class (that verifies the data using Pydantic library)
from ..extensions import (
    db,
    User,
    AuthPydantic,
    limiter,
    mail,
    ForgotPasswordSchema,
    ResetPasswordSchema,
    send_ntfy
)
# verifying the signatures
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
# flask-mail message service
from flask_mail import Message
import os

# Setting up the logging in auth file
import logging
logger = logging.getLogger(__name__)

# creating the auth_bp blueprint object
auth_bp = Blueprint('authentications', __name__)

# Create Argon2 hasher once (recommended)
ph = PasswordHasher(
    time_cost=2,
    memory_cost=102400,   # 100 MiB – good balance
    parallelism=8,
    hash_len=32,
    salt_len=16
)


# Secure Token Serializer - Better to initialize with app context
def get_password_serializer():
    """Helper to get serializer using current app config"""
    secret_key = current_app.config.get('SECRET_KEY') or os.getenv('SECRET_KEY')
    if not secret_key:
        raise RuntimeError("SECRET_KEY not found in config or environment")
    return URLSafeTimedSerializer(secret_key)


# For unauthorized accessors:
def get_client_ip():
    """Get real client IP behind Nginx proxy"""
    real_ip = request.headers.get('X-Real-IP')
    if real_ip:
        return real_ip

    forwarded = request.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()

    return request.remote_addr


@auth_bp.route('/register', methods=['POST'])
@limiter.limit('30 per minute')         # 5 per hour (change to this later)
def register():
    """
    MECHANICAL WORKFLOW: USER REGISTRATION
    --------------------------------------
    1. DATA INTAKE:
       - request.get_json() extracts the payload from the HTTP body.
       - The 'or {}' ensures the logic doesn't crash if the
            request body is empty.

    2. QUALITY CONTROL (PYDANTIC):
       - AuthPydantic(**data) maps the raw dictionary into a strict schema.
       - If the 'material' (data types, lengths) is off-spec, ValidationError
         stops the assembly line and returns a 400 'Quality Failure' report.

    3. COLLISION DETECTION:
       - The system queries the 'User' table for the provided username.
       - If a match exists, it triggers a 409 'Conflict' to prevent duplicate
         identity entries in the database.

    4. PASSWORD FORGING (ARGON2):
       - ph.hash(password) takes the raw string and runs it through a
         memory-hard hashing algorithm.
       - The plain-text password is never stored; only the un-crackable
         'hash' is passed to the User object.

    5. DATABASE PERSISTENCE (SQLAlchemy):
       - db.session.add() stages the new User record in memory.
       - db.session.commit() flushes the transaction to the SQLite disk.
       - Returns 201 'Created' to confirm the successful birth of the resource.
    :return: 'response' JSON object
    """
    logger.info("Registration attempt received")
    data = request.get_json() or {}

    try:
        auth_data = AuthPydantic(**data)
    except ValidationError as e:
        logger.warning("Registration validation failed: %s", e.errors())
        # for alert
        send_ntfy(
            topic='warning',
            message=f"Registration validation failed: {e.errors()}"
        )
        return jsonify(
            {"error": "Validation Failed", "details": e.errors()}), 400

    username = auth_data.username
    password = auth_data.password

    if not username or not password:
        logger.warning("Registration failed: username or password missing")
        send_ntfy(
            topic='warning',
            message="Registration failed: username or password missing"
        )
        return jsonify({"error": "Username and Password are required"}), 400

    if User.query.filter_by(username=username).first():
        logger.warning("Registration failed: username already exists")
        send_ntfy(
            topic='warning',
            message="Registration failed: username already exists"
        )
        return jsonify({"error": f"Username '{username}' already taken"}), 409

    try:
        new_user = User(
            username=username,
            password=ph.hash(password)
        )
        db.session.add(new_user)
        db.session.commit()

        logger.info(f"User registered successfully (ID: {new_user.id})")
        send_ntfy(
            topic='info',
            message=f"User registered successfully (ID: {new_user.id})"
        )
        return jsonify({"message": "User created", "username": username}), 201

    except Exception as e:
        logger.error(
            "Unexpected error during user registration", exc_info=True)
        send_ntfy(
            topic='error',
            message="Unexpected error during user registration"
        )
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500


@auth_bp.route('/login', methods=['POST'])
@limiter.limit('30 per minute')
def login():
    """
    MECHANICAL WORKFLOW: USER AUTHENTICATION & SESSION ISSUANCE
    ---------------------------------------------------------
    1. DATA INGESTION:
       - request.get_json() pulls the login payload.
       - Pydantic (AuthPydantic) performs an immediate 'spec-check' to ensure
         the input matches required data structures.

    2. IDENTITY RETRIEVAL:
       - The system queries the 'User' table by username.
       - If the user record is missing, it returns a 401 'Unauthorized'
         to prevent leaking information about account existence.

    3. CRYPTOGRAPHIC VERIFICATION (ARGON2):
       - ph.verify() compares the stored hash against the incoming password.
       - This is a 'memory-hard' check; if it fails (VerifyMismatchError),
         a 401 is returned, blocking unauthorized access.

    4. TOKEN GENERATION (JWT):
       - create_access_token() creates a short-lived credential for API access.
       - create_refresh_token() creates a long-lived key for background
            session renewal.

    5. SECURE ENVELOPE ASSEMBLY (HttpOnly Cookies):
       - A JSON response object is initialized.
       - set_access_cookies() and set_refresh_cookies() inject the tokens into
         secure, HttpOnly, SameSite cookies.
       - This keeps the tokens invisible to frontend JavaScript,
            preventing XSS theft.

    :return: 'response' JSON object (with embedded secure cookies)
    """
    logger.info("Login attempt received")
    data = request.get_json() or {}

    try:
        auth_data = AuthPydantic(**data)
    except ValidationError as e:
        logger.warning("Login validation failed: %s", e.errors())
        send_ntfy(
            topic='error',
            message=f"Login validation failed: {e.errors()}"
        )
        return jsonify(
            {"error": "Validation Failed", "details": e.errors()}), 400

    username = auth_data.username
    password = auth_data.password

    if not username or not password:
        logger.warning("Login failed: username or password missing")
        send_ntfy(
            topic='warning',
            message="Login failed: username or password missing"
        )
        return jsonify({"error": "Username and Password are required"}), 400

    user = User.query.filter_by(username=username).first()

    if not user:
        # In your login function:
        client_ip = get_client_ip()
        logger.warning(f"Failed login attempt from IP: {client_ip}")
        send_ntfy(
            topic='warning',
            message=f"Failed login attempt from IP: {client_ip}",
        )
        return jsonify({"error": "Invalid credentials"}), 401

    try:
        ph.verify(user.password, password)
        logger.info("Password verification successful")
        logger.info(f"User logged in successfully (ID: {user.id})")
    except exceptions.VerifyMismatchError:
        logger.warning("Login failed: incorrect password")
        send_ntfy(
            topic='warning',
            message="Login failed: incorrect password"
        )
        return jsonify({"error": "Invalid credentials"}), 401
    except Exception as e:
        logger.error("Argon2 verification error", exc_info=True)
        send_ntfy(
            topic='warning',
            message=f"Argon2 verification error: {e}"
        )
        return jsonify({"error": "Internal server error"}), 500

    # Token creation
    access_token_created = create_access_token(identity=str(user.id))
    refresh_token_created = create_refresh_token(identity=str(user.id))

    resp = jsonify({
        "message": "Login successful.",
        "user": {
            "id": user.id,
            "username": user.username
        }
    })

    # Set HttpOnly cookies
    set_access_cookies(resp, access_token_created)
    set_refresh_cookies(resp, refresh_token_created)

    logger.info(f"User logged in successfully (ID: {user.id})")
    send_ntfy(
        topic="info",
        message=f"User successfully logged into the system",
    )
    return resp, 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
@limiter.limit('30 per minute')
def logout():
    """
    MECHANICAL WORKFLOW: SESSION TERMINATION (LOGOUT)
    ------------------------------------------------
    1. GUARD GATE (@jwt_required):
       - Ensures only an authenticated user with a valid token can trigger
         the logout sequence, preventing anonymous noise in the system.

    2. RESPONSE INITIALIZATION:
       - Creates a standard JSON acknowledgment message for the frontend.

    3. COOKIE NEUTRALIZATION (JWT Cleanup):
       - unset_jwt_cookies(resp) sends a header instruction to the browser
         to overwrite the existing Access and Refresh cookies with empty
         values and an expired timestamp.
       - This effectively 'evicts' the tokens from the browser's secure
         storage, making future requests unauthorized.

    :return: 'response' JSON object (with 'Clear-Cookie' headers)
    """
    logger.info(
        "Logout request received for user ID: %s",
        current_user.id if current_user else "Unknown")

    resp = jsonify({
        "message": "Logged out successfully."
    })
    unset_jwt_cookies(resp)                     # Clears cookies

    logger.info("User logged out successfully")
    send_ntfy(
        topic="info",
        message=f"User logged out successfully",
    )
    return resp, 200


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
@limiter.limit('30 per minute')
def profile():
    """
    MECHANICAL WORKFLOW: PROTECTED RESOURCE RETRIEVAL (PROFILE)
    ---------------------------------------------------------
    1. IDENTITY VERIFICATION (@jwt_required):
       - Acts as a mandatory 'Security Gate' that validates the incoming
         Access Token from the HttpOnly cookie.
       - If the token is missing, expired, or tampered with, the request is
         rejected before reaching this function.

    2. CONTEXTUAL LOOKUP (current_user):
       - Utilizes the '@jwt.user_lookup_loader' configured in the app factory
         to automatically fetch the SQLAlchemy 'User' object from the database.
       - This prevents manual ID-to-Database queries within the route logic.

    3. INTEGRITY CHECK:
       - Verifies if 'current_user' exists in the database.
       - Returns a 404 'User not found' if the token is valid but the
         corresponding database record has been deleted.

    4. DATA BROADCAST:
       - Returns the authenticated user's non-sensitive identity attributes
         (id and username) as a sanitized JSON object.

    :return: 'response' JSON object (User Profile Data)
    """
    if current_user is None:
        logger.warning("Profile access failed: current_user is None")
        return jsonify({"error": "User not found"}), 404

    logger.info(f"Profile accessed by user ID: {current_user.id}")

    return jsonify({
        "id": current_user.id,
        "username": current_user.username
    }), 200


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
@limiter.limit('30 per minute')
def refresh_token():
    """
    MECHANICAL WORKFLOW: SILENT SESSION RENEWAL (REFRESH)
    ----------------------------------------------------
    1. REFRESH GATE (@jwt_required(refresh=True)):
       - A specialized security gate that ignores the 'Access' token and
         strictly requires the 'Refresh' token cookie.
       - This ensures that only users with an active, long-term session
         can request a new short-term 'Access' pass.

    2. IDENTITY EXTRACTION:
       - get_jwt_identity() pulls the user's unique ID (the 'sub' claim)
         directly from the refresh token without needing a database hit.

    3. TOKEN RE-FORGING:
       - create_access_token() generates a fresh, short-lived 'Access'
         token for the same identity.

    4. AUTOMATED HANDSHAKE (set_access_cookies):
       - Injects the new access token into the response headers.
       - Because this is an HttpOnly cookie, the frontend doesn't need
         to manually handle the token; the browser simply updates its
         secure storage for all future API calls.

    :return: 'response' JSON object (with updated Access-Cookie)
    """
    identity = get_jwt_identity()
    logger.info("Token refresh requested for user ID: %s", identity)

    new_access_token = create_access_token(identity=identity)

    resp = jsonify({"message": "Access token refreshed"})
    set_access_cookies(resp, new_access_token)

    logger.info(
        "Access token refreshed successfully for user ID: %s", identity)
    return resp, 200


@auth_bp.route('/forgot-password', methods=['POST'])
@limiter.limit('5 per hour')  # Strong rate limit
def forgot_password():
    """
    MECHANICAL WORKFLOW: PASSWORD RESET REQUEST
    -------------------------------------------
    1. Accepts email and sends reset link if user exists.
    2. Always returns generic success message (security).
    """
    logger.info("Password reset request received")

    data = request.get_json() or {}
    try:
        validated = ForgotPasswordSchema(**data)
    except Exception as e:
        logger.warning("Forgot password validation failed: %s", str(e))
        return jsonify({"error": "Invalid email format"}), 400

    user = User.query.filter_by(email=validated.email).first()

    if user:
        try:
            serializer = get_password_serializer()
            token = serializer.dumps(user.email, salt='password-reset')
            reset_url = url_for(
                'auth.reset_password', token=token, _external=True)

            msg = Message(
                subject="Reset Your RAD Password",
                recipients=[user.email],
                body=f"""Hello,

You requested to reset your password for PurohitVision RAD.

Click the link below to set a new password:
{reset_url}

This link will expire in 1 hour.

If you didn't make this request, please ignore this email."""
            )
            mail.send(msg)
            logger.info("Password reset email sent to: %s", user.email)
        except Exception as e:
            logger.error("Failed to send password reset email", exc_info=True)

    # Always same message for security
    return jsonify({
        "message": """If an account with that email exists,
                        a password reset link has been sent."""
    }), 200


@auth_bp.route('/reset-password/<token>', methods=['POST'])
def reset_password(token):
    """
    MECHANICAL WORKFLOW: PASSWORD RESET EXECUTION
    --------------------------------------------
    1. Validates token
    2. Updates password using Argon2
    """
    logger.info("Password reset attempt with token")

    try:
        serializer = get_password_serializer()
        expiry = current_app.config.get('PASSWORD_RESET_TOKEN_EXPIRY', 3600)
        email = serializer.loads(
            token,
            salt='password-reset',
            max_age=expiry
        )
    except SignatureExpired:
        logger.warning("Password reset token expired")
        return jsonify({"error": "Reset link has expired. Please request a new one."}), 400
    except BadSignature:
        logger.warning("Invalid password reset token")
        return jsonify({"error": "Invalid reset link"}), 400
    except Exception as e:
        logger.error("Token processing error", exc_info=True)
        return jsonify({"error": "Invalid request"}), 400

    data = request.get_json() or {}
    try:
        validated = ResetPasswordSchema(**data)
        validated.validate_password_match()
    except Exception as e:
        logger.warning("Reset password validation failed: %s", str(e))
        return jsonify({"error": str(e)}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        logger.info("Password reset email sent")
        return jsonify({"error": "User not found"}), 404

    try:
        # Use consistent hashing method (match your register route)
        user.password = ph.hash(validated.new_password)
        db.session.commit()
        logger.info(f"Password reset successful for user ID: {user.id}")

        return jsonify({
            "message": "Password has been reset successfully. You can now login with your new password."
        }), 200
    except Exception as e:
        db.session.rollback()
        logger.error("Error updating password", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500
