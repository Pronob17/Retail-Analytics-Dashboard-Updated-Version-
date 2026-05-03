from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, current_user
import logging
logger = logging.getLogger(__name__)

from .utils import data_service_orchestrator
from .basic_cal import BasicCalculations
from .ml_cal import MachineLearningCalculations
from ...extensions import limiter

calc_bp = Blueprint('calculations', __name__, url_prefix='/calculations')


@calc_bp.route('/kpi', methods=['POST'])
@jwt_required()
@limiter.limit('10 per minute')
def kpi():
    """
    Calculate retail KPIs from transaction data in given date range.
    :return: JSON file
    """
    logger.info('KPI route entered...')
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # Calling the  loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    cleaned_df, start_date, end_date = data_service_orchestrator.loader_cleaner_helper_func(data, 'KPI')

    # now calculating kpi by passing the cleaned_df, start_date and end_date
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(cleaned_df, start_date, end_date)

    logger.info('KPI route exited.')

    return jsonify(kpi_result)


@calc_bp.route('/ml', methods=['POST'])
@jwt_required()
@limiter.limit('10 per minute')
def ml():
    """
    Calculate machine learning operations from transaction data.
    :return: JSON file
    """
    logger.info('ML route entered...')
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # Calling the loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    cleaned_df, start_date, end_date = data_service_orchestrator.loader_cleaner_helper_func(data, 'ML')

    # creating the machine learning class and performing various functions
    ml_calculations = MachineLearningCalculations()
    ml_sales_forecast = ml_calculations.ml_sales_forecasting_func(cleaned_df)
    #ml_customer_segmentation = ml_calculations.ml_customer_segmentation_func(cleaned_df)
    #ml_customer_lifetime_value = ml_calculations.ml_customer_lifetime_value_func(cleaned_df)

    ml_result = {
        "Sales Forecast": ml_sales_forecast,
        #"Customer Segmentation": ml_customer_segmentation,
        #"Customer Lifetime Value": ml_customer_lifetime_value
    }

    logger.info('ML route exited.')
    return jsonify(ml_result)



