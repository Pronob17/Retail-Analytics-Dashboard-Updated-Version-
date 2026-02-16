from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user
from pydantic import ValidationError

from ...extensions import db, Calculation, KPIPydantic, MLPydantic
from .utils import Loader, Cleaner
from .basic_cal import BasicCalculations
from .ml_cal import MachineLearningCalculations

calc_bp = Blueprint('calculations', __name__, url_prefix='/calculations')


@calc_bp.route('/kpi', methods=['POST'])
@jwt_required()
def kpi():
    """
    Calculate retail KPIs from transaction data in given date range.
    Expected payload:
    {
      "startDate": "YYYY-MM-DD",
      "endDate":   "YYYY-MM-DD",
      "transactions": [ { ... }, ... ]
    }
    :return: JSON file
    """
    # 1. Receive data from the frontend tunnel
    data = request.get_json()

    # 2. Verify the data using Pydantic
    try:
        kpi_data = KPIPydantic(**data)
    except ValidationError as e:
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    # 3. Only if validation succeeds, we reach these lines
    start_date = kpi_data.startDate
    end_date = kpi_data.endDate
    transactions_dict_list = kpi_data.model_dump()['transactions']

    # converting the data to proper dataframe by passing the dataset
    loader = Loader()
    # the loader functions converted the list of datasets to dataframe
    # In the KPI route, right after validation:
    loaded_df, validity_df = loader.json_to_df_func(
        transactions_dict_list  # ← convert each TransactionItem → dict
    )

    # cleaning the dataframe
    cleaner = Cleaner()
    # performing the basic cleaning by passing the dataframe df
    basic_cleaned_df = cleaner.basic_cleaner_func(loaded_df)

    # now calculating kpi by passing the basic_cleaned_df, start_date and end_date
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(basic_cleaned_df, start_date, end_date)

    return jsonify(kpi_result)


@calc_bp.route('/ml', methods=['POST'])
@jwt_required()
def ml():
    """
    Calculate machine learning operations from transaction data.
    Expected payload:
    {
        "transactions": [ { ... }, ... ]
    }
    :return: JSON file
    """
    data = request.get_json()

    try:
        ml_data = MLPydantic(**data)
    except ValidationError as e:
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    transactions_dict_list = ml_data.model_dump()['transactions']

    # converting the data to proper dataframe by passing the dataset
    loader = Loader()
    loaded_df = loader.json_to_df_func(transactions_dict_list)

    # performing the machine learning specific cleaning
    cleaner = Cleaner()
    ml_cleaned_df = cleaner.ml_cleaner_func(loaded_df)

    # creating the machine learning class and performing various functions
    ml_calculations = MachineLearningCalculations()
    ml_sales_forecast = ml_calculations.ml_sales_forecasting_func(ml_cleaned_df)
    ml_customer_segmentation = ml_calculations.ml_customer_segmentation_func(ml_cleaned_df)
    ml_customer_lifetime_value = ml_calculations.ml_customer_lifetime_value_func(ml_cleaned_df)

    ml_result = {
        "salesForecast": ml_sales_forecast,
        "customerSegment": ml_customer_segmentation,
        "customerLifetimeValue": ml_customer_lifetime_value
    }

    return jsonify(ml_result)



