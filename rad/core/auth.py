# Pydantic still need to be implemented.
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    current_user,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    get_jwt_identity
)

from argon2 import PasswordHasher, exceptions
from pydantic import ValidationError

from ..extensions import db, User, AuthPydantic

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
def register():
    data = request.get_json() or {}

    try:
        auth_data = AuthPydantic(**data)
    except ValidationError as e:
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    username = auth_data.username
    password = auth_data.password

    if not username or not password:
        return jsonify({"error": "Username and Password are required"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": f"Username '{username}' already taken"}), 409

    new_user = User(
        username=username,
        password=ph.hash(password)          # ← Argon2
    )
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User created", "username": username}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}

    try:
        auth_data = AuthPydantic(**data)
    except ValidationError as e:
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    username = auth_data.username
    password = auth_data.password

    if not username or not password:
        return jsonify({"error": "Username and Password are required"}), 400

    user = User.query.filter_by(username=username).first()

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    try:
        ph.verify(user.password, password)      # ← Argon2 verify
    except exceptions.VerifyMismatchError:
        return jsonify({"error": "Invalid credentials"}), 401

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

    return resp, 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    resp = jsonify({
        "message": "Logged out successfully."
    })
    unset_jwt_cookies(resp)                     # Clears cookies
    return resp, 200


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    if current_user is None:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "id": current_user.id,
        "username": current_user.username
    }), 200


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh_token():
    """
    Silent refresh endpoint: uses the long-lived refresh token cookie
    to issue a new short-lived access token cookie.
    Frontend calls this automatically on 401.
    """
    identity = get_jwt_identity()
    new_access_token = create_access_token(identity=identity)

    resp = jsonify({"message": "Access token refreshed"})
    set_access_cookies(resp, new_access_token)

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