from flask import Blueprint, jsonify
from ..extensions import Monitor

monitor_bp = Blueprint('monitor', __name__)


@monitor_bp.route('/system')
def system():
    monitor_system = Monitor()
    system_data = monitor_system.monitor()

    return jsonify(system_data)

