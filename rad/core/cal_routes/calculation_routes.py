from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user
from pydantic import ValidationError

from ...extensions import (
    db,
    Calculation,
    KPIPydantic,
    MLPydantic
)
from .utils import Loader, Cleaner
from .basic_cal import BasicCalculations
from .ml_cal import MachineLearningCalculations

calc_bp = Blueprint('calculations', __name__, url_prefix='/calculations')


def loader_cleaner_helper_func(route_data):
    # 1. Receive data from the frontend tunnel
    data = request.get_json()
    pydantic_verified_data = None

    if route_data == 'KPI':
        # 2. Verify the data using Pydantic for KPI
        try:
            pydantic_verified_data = KPIPydantic(**data)
        except ValidationError as e:
            return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    elif route_data == 'ML':
        # 2. Verify the data using Pydantic for ML
        try:
            pydantic_verified_data = MLPydantic(**data)
        except ValidationError as e:
            return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    # 3. Only if validation succeeds, we reach these lines
    start_date = pydantic_verified_data.startDate
    end_date = pydantic_verified_data.endDate
    transactions_dict_list = pydantic_verified_data.model_dump()['transactions']

    # converting the data to proper dataframe by passing the dataset
    loader = Loader()
    # the loader functions converted the list-of-dictionaries datasets to dataframe
    loaded_df = loader.json_to_df_func(
        transactions_dict_list
    )

    # cleaning the dataframe
    cleaner = Cleaner()
    # performing the basic cleaning by passing the dataframe df
    cleaned_df = cleaner.basic_cleaner_func(loaded_df)

    return cleaned_df, start_date, end_date


@calc_bp.route('/kpi', methods=['POST'])
@jwt_required()
def kpi():
    """
    Calculate retail KPIs from transaction data in given date range.
    :return: JSON file
    """
    # Calling the  loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    cleaned_df, start_date, end_date = loader_cleaner_helper_func('KPI')

    # now calculating kpi by passing the cleaned_df, start_date and end_date
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(cleaned_df, start_date, end_date)

    return jsonify(kpi_result)


@calc_bp.route('/ml', methods=['POST'])
@jwt_required()
def ml():
    """
    Calculate machine learning operations from transaction data.
    :return: JSON file
    """
    # Calling the loader_cleaner_helper_func function for loading and cleaning the data and converting it to dataframe.
    cleaned_df, start_date, end_date = loader_cleaner_helper_func('ML')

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

    return jsonify(ml_result)



