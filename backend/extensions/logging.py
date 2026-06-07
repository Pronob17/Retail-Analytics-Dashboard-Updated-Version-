# backend/extensions/logging.py
import logging
import sys
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime


def setup_logging(app):
    """
    Centralized logging setup.
    Called from create_app() in backend/__init__.py
    """
    # Ensure logs directory exists
    log_dir = os.path.join(app.instance_path, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, 'backend.log')

    # --- INSERT THE BREAK HERE ---
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"\n{'=' * 120}\n")
        f.write(f"{' ' * 30}LOGGING SYSTEM STARTING: {now} | RAD App{' ' * 30}\n")
        f.write(f"{'=' * 120}\n")
    # ------------------------------

    # New and improved formatter
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s'
    )

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Rotating File Handler (5MB per file, keep last 5 files)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    # Configure root logger cleanly
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Remove any existing handlers to prevent duplication
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Configure Flask's app.logger (very important)
    app.logger.handlers = []  # Clear any default handlers
    app.logger.addHandler(console_handler)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)

    # CRITICAL: Stop duplication. Messages won't bubble up to the root logger
    # because the app.logger already handled sending them to console and file.
    app.logger.propagate = False

    # Final confirmation
    app.logger.info(f"Log file: {log_file}")
    app.logger.info(f"Environment: {'TEST' if getattr(app.config, 'TESTING', False) else 'DEVELOPMENT'}")

    return root_logger