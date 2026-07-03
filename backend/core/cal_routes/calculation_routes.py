from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, current_user
import logging
logger = logging.getLogger(__name__)

from .utils import DataOrchestrator
from .basic_cal import BasicCalculations
from .preview_stats import PreviewStats
from .ml_cal import MachineLearningCalculations
from ...extensions import limiter, send_ntfy

calc_bp = Blueprint('calculations', __name__)


@calc_bp.route('/preview', methods=['POST'])
@jwt_required()
@limiter.limit('20 per hour')
def preview():
    """
    Show the overall statistics of the dataset given, like the missing values etc.
    :return: dictionary of the dataframe.
    """
    logger.info('preview route entered...')
    send_ntfy(
        "info",
        f"Preview route entered..."
    )
    # 1. Receive data from the frontend tunnel.
    data = request.get_json()

    # 2. Calling the  loader_cleaner_helper_func function for loading and converting it to dataframe.
    orchestrator = DataOrchestrator(data)
    loaded_df, start_date, end_date = orchestrator.preview_func()

    # 3. Passing the loaded_df to PreviewStats class for Summary Statistics
    preview_data = PreviewStats(loaded_df)
    summary_statistics = preview_data.summary_statistics_func()

    logger.info('Preview statistics route exited...')
    send_ntfy(
        "info",
        f"Preview statistics route exited..."
    )

    return jsonify(summary_statistics)



@calc_bp.route('/unsaved/analytics', methods=['POST'])
@jwt_required()
@limiter.limit('30 per minute')     # 20 per hour (do this later)
def unsaved_analytics():
    """
    Calculate unsaved retail analytics from transaction data in given date range.
    :return: JSON file
    """
    logger.info('Unsaved analytics route entered...')
    send_ntfy(
        "info",
        f"Unsaved analytics route entered..."
    )
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # Calling the  loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    orchestrator = DataOrchestrator(data)
    cleaned_df, start_date, end_date, df_hash = orchestrator.analytics_func(use_cache=True, cache_timeout=300)

    # now calculating kpi by passing the cleaned_df, start_date and end_date
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(cleaned_df, start_date, end_date, df_hash)

    logger.info('Unsaved analytics route exited.')
    send_ntfy(
        "info",
        f"Unsaved analytics route exited..."
    )

    return jsonify(kpi_result)


# NOTE: Need to add premium decorator for checking
@calc_bp.route('/saved/analytics', methods=['POST'])
@jwt_required()
@limiter.limit('30 per minute')
def saved_analytics():
    """
    Calculate machine learning operations from transaction data.
    :return: JSON file
    """
    logger.info('Saved analytics route entered...')
    send_ntfy(
        "info",
        f"Saved analytics route entered..."
    )
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # Calling the loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    orchestrator = DataOrchestrator(data)
    cleaned_df, start_date, end_date, df_hash = orchestrator.analytics_func()

    # creating the kpi class and performing various functions
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(cleaned_df, start_date, end_date, df_hash, use_cache=True)

    # creating the machine learning class and performing various functions
    ml_calculations = MachineLearningCalculations()
    ml_sales_forecast = ml_calculations.ml_sales_forecasting_func(cleaned_df, df_hash)
    ml_customer_segmentation = ml_calculations.ml_customer_segmentation_func(cleaned_df, df_hash)
    ml_customer_lifetime_value = ml_calculations.ml_customer_lifetime_value_func(cleaned_df, df_hash)

    results = {
        "KPIs": kpi_result,
        "Sales Forecast": ml_sales_forecast,
        "Customer Segmentation": ml_customer_segmentation,
        "Customer Lifetime Value": ml_customer_lifetime_value
    }

    logger.info('Saved analytics route exited.')
    send_ntfy(
        "info",
        f"Saved analytics route exited..."
    )
    return jsonify(results)



