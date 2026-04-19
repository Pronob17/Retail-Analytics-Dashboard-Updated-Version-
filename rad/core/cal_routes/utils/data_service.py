from flask import request, jsonify
from pydantic import ValidationError

from ....extensions import (
    db,
    Calculation,
    KPIPydantic,
    MLPydantic
)
from ..utils import Loader, Cleaner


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