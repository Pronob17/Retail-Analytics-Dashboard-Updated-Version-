from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, current_user
import logging
logger = logging.getLogger(__name__)

from .utils import DataOrchestrator
from .basic_cal import BasicCalculations
from .preview_stats import PreviewStats
from .ml_cal import MachineLearningCalculations
from ...extensions import limiter

calc_bp = Blueprint('calculations', __name__, url_prefix='/calculations')


@calc_bp.route('/preview', methods=['POST'])
@jwt_required()
@limiter.limit('20 per hour')
def preview():
    """
    Show the overall statistics of the dataset given, like the missing values etc.
    :return: dictionary of the dataframe.
    """
    logger.info('preview route entered...')
    # 1. Receive data from the frontend tunnel.
    data = request.get_json()

    # 2. Calling the  loader_cleaner_helper_func function for loading and converting it to dataframe.
    orchestrator = DataOrchestrator(data)
    loaded_df, start_date, end_date = orchestrator.preview_func()

    # 3. Passing the loaded_df to PreviewStats class for Summary Statistics
    preview_data = PreviewStats(loaded_df)
    summary_statistics = preview_data.summary_statistics_func()

    return jsonify(summary_statistics)



@calc_bp.route('/kpi', methods=['POST'])
@jwt_required()
@limiter.limit('30 per minute')     # 20 per hour (do this later)
def kpi():
    """
    Calculate retail KPIs from transaction data in given date range.
    :return: JSON file
    """
    logger.info('KPI route entered...')
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # Calling the  loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    orchestrator = DataOrchestrator(data)
    cleaned_df, start_date, end_date = orchestrator.key_performance_indicator_func()

    # now calculating kpi by passing the cleaned_df, start_date and end_date
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(cleaned_df, start_date, end_date)

    logger.info('KPI route exited.')

    return jsonify(kpi_result)


@calc_bp.route('/ml', methods=['POST'])
@jwt_required()
@limiter.limit('30 per minute')
def ml():
    """
    Calculate machine learning operations from transaction data.
    :return: JSON file
    """
    logger.info('ML route entered...')
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # Calling the loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    orchestrator = DataOrchestrator(data)
    cleaned_df, start_date, end_date = orchestrator.machine_learning_func()

    # creating the machine learning class and performing various functions
    ml_calculations = MachineLearningCalculations()
    ml_sales_forecast = ml_calculations.ml_sales_forecasting_func(cleaned_df)
    ml_customer_segmentation = ml_calculations.ml_customer_segmentation_func(cleaned_df)
    ml_customer_lifetime_value = ml_calculations.ml_customer_lifetime_value_func(cleaned_df)

    ml_result = {
        "Sales Forecast": ml_sales_forecast,
        "Customer Segmentation": ml_customer_segmentation,
        "Customer Lifetime Value": ml_customer_lifetime_value
    }

    logger.info('ML route exited.')
    return jsonify(ml_result)



