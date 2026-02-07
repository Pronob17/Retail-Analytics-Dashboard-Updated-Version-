from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user
import pandas as pd

from ...extensions import db, Calculation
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
    """
    # data is received from the frontend
    data = request.get_json()
    # for filter, beginning date and end date are taken
    start_date = data['startDate']
    end_date = data['endDate']
    # here the real dataset is stored which is in the form of a list
    transactions = data['transactions']

    # converting the data to proper dataframe by passing the dataset
    loader = Loader()
    # the loader functions converted the list of datasets to dataframe
    loaded_df = loader.json_to_df_func(transactions)

    # cleaning the dataframe
    cleaner = Cleaner()
    # performing the basic cleaning by passing the dataframe df
    basic_cleaned_df = cleaner.basic_cleaner_func(loaded_df)

    # now calculating kpi by passing the basic_cleaned_df, start_date and end_date
    kpi_calculations = BasicCalculations()
    kpi_result = kpi_calculations.kpi_calculation_func(basic_cleaned_df, start_date, end_date)

    return jsonify(kpi_result)



