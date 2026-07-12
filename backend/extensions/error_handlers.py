from flask import jsonify, request
import requests
import traceback
from flask_limiter.errors import RateLimitExceeded
from pydantic import ValidationError
from jwt.exceptions import (
    InvalidTokenError,
    ExpiredSignatureError,
)

from flask_jwt_extended.exceptions import (
    NoAuthorizationError,
    InvalidHeaderError,
    CSRFError,
    RevokedTokenError
)

from .ntfy import send_ntfy
import logging
logger = logging.getLogger(__name__)

def monitor_push_func(request_data):
    response = requests.post(
        'http://127.0.0.1:8020/api/monitor/schedules',
        json={
            "message": request_data
        }
    )
    return response.status_code


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(e):

        logger.warning(f"Validation error: {e.errors()}")
        monitor_status_code = monitor_push_func(e.errors())
        logger.warning(f"Monitor status code: {monitor_status_code}")

        send_ntfy(
            topic='warning',
            message=f"Validation error: {e.errors()}",
        )

        return jsonify(error="Validation Failed", details=e.errors()), 400

    @app.errorhandler(400)
    def bad_request(e):
        logger.warning(f"Bad Request: {e.description}")
        monitor_status_code = monitor_push_func(e.description())
        logger.warning(f"Monitor status code: {monitor_status_code}")

        send_ntfy(
            topic='warning',
            message=f"Bad Request: {e.description}",
        )
        return jsonify(error="Bad Request", message=e.description), 400

    # ========== JWT ERRORS (Explicit) ==========
    @app.errorhandler(CSRFError)
    def csrf_error(e):
        logger.warning(f"CSRF validation failed: {str(e)}")
        monitor_status_code = monitor_push_func(str(e))
        logger.warning(f"Monitor status code: {monitor_status_code}")

        send_ntfy(
            topic='warning',
            message=f"CSRF validation failed: {str(e)}",
        )
        return jsonify(error="CSRF Failed", message="Invalid CSRF token. Refresh the page."), 401

    @app.errorhandler(NoAuthorizationError)
    def no_auth(e):
        logger.warning(f"No authorization token: {str(e)}")
        monitor_status_code = monitor_push_func(str(e))
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"No authorization token: {str(e)}",
        )
        return jsonify(error="Authentication Required", message="No token provided. Please login."), 401

    @app.errorhandler(InvalidHeaderError)
    def invalid_header(e):
        logger.warning(f"Invalid authorization header: {str(e)}")
        monitor_status_code = monitor_push_func(str(e))
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"Invalid authorization header: {str(e)}",
        )
        return jsonify(error="Invalid Token Format", message="Authorization header is malformed."), 401

    @app.errorhandler(ExpiredSignatureError)
    def token_expired(e):
        logger.warning(f"Token expired: {str(e)}")
        monitor_status_code = monitor_push_func(str(e))
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"Token expired: {str(e)}",
        )
        return jsonify(error="Token Expired", message="Your session has expired. Please login again."), 401

    @app.errorhandler(InvalidTokenError)
    def invalid_token(e):
        logger.warning(f"Invalid token: {str(e)}")
        monitor_status_code = monitor_push_func(str(e))
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"Invalid token: {str(e)}",
        )
        return jsonify(error="Invalid Token", message="Invalid token. Please login again."), 401

    @app.errorhandler(RevokedTokenError)
    def revoked_token(e):
        logger.warning(f"Token revoked: {str(e)}")
        monitor_status_code = monitor_push_func(str(e))
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"Token revoked: {str(e)}",
        )
        return jsonify(error="Token Revoked", message="You have been logged out. Please login again."), 401

    @app.errorhandler(404)
    def not_found(e):
        logger.warning(f"404 Not Found: {e.description}")
        monitor_status_code = monitor_push_func(e.description)
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"404 Not Found: {e.description}",
        )
        return jsonify(error="Not Found", message="The requested resource does not exist"), 404

    @app.errorhandler(RateLimitExceeded)
    def ratelimit_handler(e):
        """Simple and reliable rate limit handler"""
        logger.warning(f"Rate limit exceeded for IP {request.remote_addr}: {e.description}")
        monitor_status_code = monitor_push_func(e.description)
        logger.warning(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='warning',
            message=f"Rate limit exceeded: {e.description}",
        )
        # Use a safe default (60 seconds) since exact time is often not available
        retry_after = 60

        response = jsonify({
            "error": "Rate Limit Exceeded",
            "message": "Too many requests. Please slow down.",
            "limit": str(e.description),
            "retry_after_seconds": retry_after,
            "retry_after": f"Please try again after {retry_after} seconds."
        })

        # Add standard HTTP header (important for frontend)
        response.headers['Retry-After'] = str(retry_after)

        return response, 429

    @app.errorhandler(Exception)
    def handle_exception(e):
        """Catch-all for 500 Global Server Errors"""
        # This captures the full stack trace and writes it to your backend.log file
        logger.error(f"Unhandled Exception: {str(e)}\n{traceback.format_exc()}")
        monitor_status_code = monitor_push_func(str(e))
        logger.error(f"Monitor status code: {monitor_status_code}")
        send_ntfy(
            topic='error',
            message=f"Unhandled Exception: {str(e)}\n{traceback.format_exc()}",
        )

        # Return JSON instead of an ugly HTML traceback
        return jsonify(
            error="Internal Server Error",
            message="An unexpected error occurred on the server."
        ), 500
