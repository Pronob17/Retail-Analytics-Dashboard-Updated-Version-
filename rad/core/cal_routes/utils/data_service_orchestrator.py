from flask import jsonify
from pydantic import ValidationError
import logging
logger = logging.getLogger(__name__)

from ....extensions import (
    db,
    Calculation,
    KPIPydantic,
    MLPydantic
)
from ..utils import Loader, Cleaner


def loader_cleaner_helper_func(data, route_selection):
    """
    This is a helper function whose purpose is:
     1. To route the data based on the 'route_selection'.
     2. Verify the data using Pydantic.
     3. If the validation is successful, the loader and cleaner modules are used to get a cleaned dataframe.
    :param data:
    :param route_selection:
    :return: cleaned_df, start_date, end_date
    """
    logger.info('Loader & Cleaner Helper function starts...')
    pydantic_verified_data = None

    if route_selection == 'KPI':
        # 1. Verify the data using Pydantic for KPI
        try:
            pydantic_verified_data = KPIPydantic(**data)
        except ValidationError as e:
            logger.warning(f'Validation failed: {e.errors()}')
            return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    elif route_selection == 'ML':
        # 1. Verify the data using Pydantic for ML
        try:
            pydantic_verified_data = MLPydantic(**data)
        except ValidationError as e:
            logger.warning(f'Validation failed: {e.errors()}')
            return jsonify({"error": "Validation Failed", "details": e.errors()}), 400

    # 2. Only if validation succeeds, we reach these lines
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

    logger.info('Loader & Cleaner Helper function ends.')
    return cleaned_df, start_date, end_date