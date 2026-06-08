from flask import jsonify
from pydantic import ValidationError
import logging
logger = logging.getLogger(__name__)

from ....extensions import (
    db,
    Calculation,
    DataPydantic,
)
from ..utils import Loader, Cleaner


def validator_func(data):
    try:
        pydantic_verified_data = DataPydantic(**data)
        start_date = pydantic_verified_data.startDate
        end_date = pydantic_verified_data.endDate
        transactions_dict_list = pydantic_verified_data.model_dump()['transactions']

        # converting the data to proper dataframe by passing the dataset
        loader = Loader()
        loaded_df = loader.json_to_df_func(transactions_dict_list)
        return loaded_df, start_date, end_date
    except ValidationError as e:
        logger.warning(f'Validation failed: {e.errors()}')
        return jsonify({"error": "Validation Failed", "details": e.errors()}), 400


class DataOrchestrator:
    def __init__(self, data):
        logger.info('Loader & Cleaner Helper function starts...')
        self.data = data

    def key_performance_indicator_func(self):
        loaded_df, start_date, end_date = validator_func(self.data)
        # cleaning the dataframe
        cleaner = Cleaner()
        # performing the basic cleaning by passing the dataframe df
        cleaned_df = cleaner.basic_cleaner_func(loaded_df)
        return cleaned_df, start_date, end_date

    def machine_learning_func(self):
        loaded_df, start_date, end_date = validator_func(self.data)
        # cleaning the dataframe
        cleaner = Cleaner()
        # performing the basic cleaning by passing the dataframe df
        cleaned_df = cleaner.basic_cleaner_func(loaded_df)
        return cleaned_df, start_date, end_date

    def preview_func(self):
        loaded_df, start_date, end_date = validator_func(self.data)
        return loaded_df, start_date, end_date
