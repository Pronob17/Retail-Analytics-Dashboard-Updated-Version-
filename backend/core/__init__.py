from .auth import auth_bp
from .posts import post_bp
from .cal_routes.calculation_routes import calc_bp
from .monitor_route import monitor_bp


__all__ = [
    'auth_bp',
    'post_bp',
    'calc_bp',
    'monitor_bp'
]
