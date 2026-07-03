import requests
from flask import current_app
import logging

logger = logging.getLogger(__name__)

NTFY_URL = 'http://rad-ntfy:80'


def send_ntfy(topic, message, title='Alert', priority=3, tags=None):
    """
        Send a notification to ntfy.

        Args:
            topic (str): The topic to publish to (e.g., 'errors', 'backup', 'user-activity')
            message (str): The notification message
            title (str): Notification title
            priority (int): 1=min, 2=low, 3=default, 4=high, 5=urgent
            tags (list): List of emoji tags (e.g., ['warning', 'skull'])
        """
    try:
        headers = {
            "Title": title,
            "Priority": str(priority),
        }
        if tags:
            headers["Tags"] = ",".join(tags)

        response = requests.post(
            f"{NTFY_URL}/{topic}",
            data=message,
            headers=headers,
            timeout=5
        )
        response.raise_for_status()
        logger.info(f"ntfy sent to {topic}: {message[:50]}...")
        return True
    except Exception as e:
        logger.error(f"Failed to send ntfy: {e}")
        return False