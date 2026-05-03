from flask import jsonify
import traceback
from flask_limiter.errors import RateLimitExceeded


def register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request(e):
        app.logger.warning(f"Bad Request: {e.description}")
        return jsonify(error="Bad Request", message=e.description), 400

    @app.errorhandler(401)
    def unauthorized(e):
        app.logger.warning("Unauthorized access attempt")
        return jsonify(error="Unauthorized", message="Authentication required"), 401

    @app.errorhandler(404)
    def not_found(e):
        app.logger.warning(f"404 Not Found: {e.description}")
        return jsonify(error="Not Found", message="The requested resource does not exist"), 404

    @app.errorhandler(RateLimitExceeded)
    def ratelimit_handler(e):
        """Handles Valkey/Redis rate limit triggers"""
        app.logger.warning(f"Rate limit exceeded: {e.description}")

        # Fallback logic to get the seconds remaining
        retry_after = getattr(e, 'retry_after', None)

        # We return 429 (Too Many Requests)
        return jsonify(
            error="Rate Limit Exceeded",
            message="Too many attempts. Please slow down.",
            # e.description usually contains the "5 per hour" string
            limit=str(e.description),
            # This is key for the frontend countdown
            retry_after=retry_after if retry_after else "Please wait a moment"
        ), 429

    @app.errorhandler(Exception)
    def handle_exception(e):
        """Catch-all for 500 Global Server Errors"""
        # This captures the full stack trace and writes it to your rad.log file
        app.logger.error(f"Unhandled Exception: {str(e)}\n{traceback.format_exc()}")

        # Return JSON instead of an ugly HTML traceback
        return jsonify(
            error="Internal Server Error",
            message="An unexpected error occurred on the server."
        ), 500