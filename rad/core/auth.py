from flask import (
    # A Blueprint is a "plug-and-play" module that records routes and logic in a dormant state so they can be bolted
    # onto the main application later.
    Blueprint,
    # The request object is a thread-safe "work order" that holds all the data (headers, form data, JSON) for a
    # single specific incoming HTTP call.
    request,
    # The jsonify() function is a utility that converts Python dictionaries or lists into a JSON-formatted string
    # and wraps them in a Response object with the correct application/json header.
    jsonify
)
from flask_jwt_extended import (
    # Generates a short-lived "entry pass" (usually 15 mins) that identifies the user to the server.
    create_access_token,
    # Generates a long-lived "master key" (usually 30 days) used solely to get a new entry pass when it expires.
    create_refresh_token,
    # A "security guard" decorator that blocks a route unless a valid, unexpired token is found in the request.
    jwt_required,
    # A global variable that automatically fetches and holds the User object from the database for the person
    # currently logged in.
    current_user,
    # Wraps the access token in a secure, HttpOnly cookie so the browser handles it automatically.
    set_access_cookies,
    # Wraps the refresh token in its own secure cookie, keeping it separate from the access token for safety.
    set_refresh_cookies,
    # Tells the browser to delete the cookies, effectively "locking the door" and logging the user out.
    unset_jwt_cookies,
    # A tool to extract just the User ID (or "sub" claim) from the current token without hitting the database.
    get_jwt_identity
)

from argon2 import (
    # The "industrial-grade forging press" that turns a plain-text password into a mathematically unique,
    # un-crackable hash string using memory-hard computation.
    PasswordHasher,
    # A set of "alarm triggers" that catch specific mechanical failures,
    # such as trying to verify a password against a hash that was tampered with or formatted incorrectly.
    exceptions
)
# A "structural integrity report" triggered when incoming data fails to meet your defined specs
# (e.g., a string was sent where an integer was expected).
from pydantic import ValidationError

# taking all the db (SQLAlchemy object), User class (database model schema) and
# AuthPydantic class (that verifies the data using Pydantic library)
from ..extensions import (
    db,
    User,
    AuthPydantic,
    limiter
)

# Setting up the logging in auth file
import logging
logger = logging.getLogger(__name__)

# creating the auth_bp blueprint object
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# Create Argon2 hasher once (recommended)
ph = PasswordHasher(
    time_cost=2,
    memory_cost=102400,   # 100 MiB – good balance
    parallelism=8,
    hash_len=32,
    salt_len=16
)



@auth_bp.route('/register', methods=['POST'])
@limiter.limit('30 per minute')         # 5 per hour (change to this later)
def register():
    """
    MECHANICAL WORKFLOW: USER REGISTRATION
    --------------------------------------
    1. DATA INTAKE:
       - request.get_json() extracts the payload from the HTTP body.
       - The 'or {}' ensures the logic doesn't crash if the request body is empty.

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
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    username = auth_data.username
    password = auth_data.password

    if not username or not password:
        logger.warning("Registration failed: username or password missing")
        return jsonify({"error": "Username and Password are required"}), 400

    if User.query.filter_by(username=username).first():
        logger.warning("Registration failed: username '%s' already exists", username)
        return jsonify({"error": f"Username '{username}' already taken"}), 409

    try:
        new_user = User(
            username=username,
            password=ph.hash(password)
        )
        db.session.add(new_user)
        db.session.commit()

        logger.info("User registered successfully: %s (ID: %s)", username, new_user.id)
        return jsonify({"message": "User created", "username": username}), 201

    except Exception as e:
        logger.error("Unexpected error during user registration", exc_info=True)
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
       - create_refresh_token() creates a long-lived key for background session renewal.

    5. SECURE ENVELOPE ASSEMBLY (HttpOnly Cookies):
       - A JSON response object is initialized.
       - set_access_cookies() and set_refresh_cookies() inject the tokens into
         secure, HttpOnly, SameSite cookies.
       - This keeps the tokens invisible to frontend JavaScript, preventing XSS theft.

    :return: 'response' JSON object (with embedded secure cookies)
    """
    logger.info("Login attempt received")
    data = request.get_json() or {}

    try:
        auth_data = AuthPydantic(**data)
    except ValidationError as e:
        logger.warning("Login validation failed: %s", e.errors())
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    username = auth_data.username
    password = auth_data.password

    if not username or not password:
        logger.warning("Login failed: username or password missing")
        return jsonify({"error": "Username and Password are required"}), 400

    user = User.query.filter_by(username=username).first()

    if not user:
        logger.warning("Login failed: user '%s' not found", username)
        return jsonify({"error": "Invalid credentials"}), 401

    try:
        ph.verify(user.password, password)
        logger.info("Password verification successful for user: %s", username)
    except exceptions.VerifyMismatchError:
        logger.warning("Login failed: incorrect password for user '%s'", username)
        return jsonify({"error": "Invalid credentials"}), 401
    except Exception as e:
        logger.error("Argon2 verification error", exc_info=True)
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

    logger.info("User logged in successfully: %s (ID: %s)", username, user.id)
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
    logger.info("Logout request received for user ID: %s", current_user.id if current_user else "Unknown")

    resp = jsonify({
        "message": "Logged out successfully."
    })
    unset_jwt_cookies(resp)                     # Clears cookies

    logger.info("User logged out successfully")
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

    logger.info("Profile accessed by user: %s (ID: %s)", current_user.username, current_user.id)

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

    logger.info("Access token refreshed successfully for user ID: %s", identity)
    return resp, 200


"""
================================================================================
          FRONTEND INSTRUCTIONS FOR BRO – AUTHENTICATION FLOW
          (Copy-paste this block to him when ready – Feb 2026)

Our backend now uses modern secure auth:
- HttpOnly + Secure cookies (tokens never visible to JavaScript → safe from XSS)
- Short access token (15 min) + long refresh token (30 days)
- Silent refresh: when access expires, frontend auto-renews it → user never sees re-login

Key rules you MUST follow in frontend code:

1. ALWAYS include credentials: 'include' on EVERY fetch/axios call
   → This sends/receives cookies automatically

   Example:
   fetch('/blog/my', {
     method: 'GET',
     credentials: 'include'
   })

2. For POST / PUT / DELETE / PATCH requests ONLY – add CSRF header
   - Read csrf_access_token cookie
   - Send it as 'X-CSRF-TOKEN' header
   - Without this header → backend returns 422

   Helper function (add once somewhere):
   function getCsrfToken() {
     const name = 'csrf_access_token=';
     const decoded = decodeURIComponent(document.cookie);
     const ca = decoded.split('; ');
     for (let c of ca) {
       if (c.indexOf(name) === 0) return c.substring(name.length);
     }
     return null;
   }

   Then use it:
   fetch('/blog/', {
     method: 'POST',
     credentials: 'include',
     headers: {
       'Content-Type': 'application/json',
       'X-CSRF-TOKEN': getCsrfToken()
     },
     body: JSON.stringify({ title: '...', body: '...' })
   })

3. Implement automatic silent refresh (so user never has to relogin)
   When you get 401 → call POST /auth/refresh → retry original request

   Recommended: Use one central wrapper (fetch or axios interceptor)

   Simple fetch wrapper example:
   async function apiFetch(url, options = {}) {
     const headers = { 'Content-Type': 'application/json', ...options.headers };

     if (['POST','PUT','DELETE','PATCH'].includes((options.method||'GET').toUpperCase())) {
       const csrf = getCsrfToken();
       if (csrf) headers['X-CSRF-TOKEN'] = csrf;
     }

     let res = await fetch(url, {
       ...options,
       credentials: 'include',
       headers
     });

     if (res.status === 401 && !options._retry) {
       console.log('Access expired → refreshing...');
       const refreshRes = await fetch('/auth/refresh', {
         method: 'POST',
         credentials: 'include',
         headers: { 'X-CSRF-TOKEN': getCsrfToken() }
       });

       if (!refreshRes.ok) {
         console.error('Refresh failed');
         // Optional: window.location.href = '/login';
         throw new Error('Session expired');
       }

       console.log('Refresh OK → retrying');
       return apiFetch(url, { ...options, _retry: true });
     }

     if (!res.ok) throw new Error(`Failed: ${res.status}`);
     return res;
   }

   // Then use apiFetch() instead of fetch() everywhere

   Axios version (if you use axios):
   axios.defaults.withCredentials = true;

   axios.interceptors.response.use(
     res => res,
     async err => {
       const req = err.config;
       if (err.response?.status === 401 && !req._retry) {
         req._retry = true;
         try {
           await axios.post('/auth/refresh', {}, {
             headers: { 'X-CSRF-TOKEN': getCsrfToken() }
           });
           return axios(req);
         } catch (refreshErr) {
           console.error('Refresh failed');
           // window.location.href = '/login';
           return Promise.reject(refreshErr);
         }
       }
       return Promise.reject(err);
     }
   );

4. Login / Logout behavior
   - POST /auth/login → cookies set automatically → no need to store tokens
   - POST /auth/logout → clears cookies → user logged out
   - Refresh happens silently → user stays logged in ~30 days or until logout

5. Debugging tips for you
   - DevTools → Application → Cookies → check:
     access_token_cookie, refresh_token_cookie, csrf_access_token
   - Network tab → confirm cookies sent on every request
   - 401 → should trigger refresh automatically
   - 422 → missing/wrong X-CSRF-TOKEN header
   - CORS error → tell Pronob (origins list in backend)

6. Production notes
   - Always use HTTPS (cookies are Secure only)
   - Never log or expose cookies/tokens in console
   - Keep frontend domain in backend CORS origins list

Once you add the wrapper + CSRF logic, auth should feel seamless.
Let Pronob know if you hit 401/422/CORS – we can fix fast.

Happy coding!
================================================================================


# Sample implementation:

// api.js - Centralized Fetch Wrapper
const BASE_URL = "http://localhost:5000"; // Adjust to your Flask port

/**
 * 1. CSRF Helper: Grabs the token from the browser's cookie jar.
 * Your Flask config uses: JWT_ACCESS_CSRF_COOKIE_NAME="csrf_access_token"
 */
function getCsrfToken() {
  const name = 'csrf_access_token=';
  const decoded = decodeURIComponent(document.cookie);
  const cookies = decoded.split('; ');
  for (let c of cookies) {
    if (c.indexOf(name) === 0) return c.substring(name.length);
  }
  return null;
}

/**
 * 2. Main Wrapper: Automatically adds CSRF headers & handles Silent Refresh
 */
export async function apiRequest(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint}`;
  const method = (options.method || 'GET').toUpperCase();

  // Set default headers
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  // Logic: Only POST/PUT/DELETE need the CSRF header in your config
  if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(method)) {
    const token = getCsrfToken();
    if (token) headers['X-CSRF-TOKEN'] = token;
  }

  const config = {
    ...options,
    method,
    headers,
    credentials: 'include', // CRITICAL: This sends the HttpOnly cookies to Flask
  };

  let response = await fetch(url, config);

  // 3. SILENT REFRESH: If we get a 401, the access token is dead.
  // We try to call /auth/refresh to get a new one using the Refresh Cookie.
  if (response.status === 401 && !options._retry) {
    console.warn("Access expired. Attempting silent refresh...");
    
    const refreshRes = await fetch(`${BASE_URL}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'X-CSRF-TOKEN': getCsrfToken() } // Refresh also needs CSRF!
    });

    if (refreshRes.ok) {
      // Retry the original request exactly once
      return apiRequest(endpoint, { ...options, _retry: true });
    } else {
      // Refresh token is also dead (30 days passed) -> Force Login
      console.error("Session expired. Please log in again.");
      // window.location.href = '/login'; 
    }
  }

  return response;
}
"""