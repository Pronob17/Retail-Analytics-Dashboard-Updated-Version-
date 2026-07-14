from ....extensions import (
    db,
    Calculation,
    DataPydantic,
)
from ..utils import Loader, Cleaner

from flask import jsonify
from pydantic import ValidationError
import logging
import hashlib
logger = logging.getLogger(__name__)


def validator_func(data):
    pydantic_verified_data = DataPydantic(**data)

    start_date = pydantic_verified_data.startDate
    end_date = pydantic_verified_data.endDate
    transactions_dict_list = pydantic_verified_data.model_dump()['transactions']

    # converting the data to proper dataframe by passing the dataset
    loader = Loader()
    loaded_df = loader.json_to_df_func(transactions_dict_list)

    return loaded_df, start_date, end_date


def hash_dataframe(df):
    """
        Generate a deterministic hash of the DataFrame.
        Same DataFrame → Same hash
        Different DataFrame → Different hash
        """
    if df is None or df.empty:
        return hashlib.md5(b"empty").hexdigest()

    try:
        # ✅ FIX: sort_columns doesn't exist in pandas to_csv()
        # Sort columns alphabetically before converting to CSV
        df_sorted = df.sort_index(axis=1)
        return hashlib.md5(df_sorted.to_csv(index=False).encode()).hexdigest()
    except Exception as e:
        logger.error(f"Hash generation failed: {e}")
        # Fallback: hash shape + first row
        fallback = f"{df.shape}{df.iloc[0].to_dict() if not df.empty else 'empty'}"
        return hashlib.md5(fallback.encode()).hexdigest()


class DataOrchestrator:
    def __init__(self, data):
        logger.info('Loader & Cleaner Helper function starts...')
        self.data = data

    def analytics_func(self, use_cache=True, cache_timeout=300):
        loaded_df, start_date, end_date = validator_func(self.data)

        # send the loaded_df to hash_dataframe function as in cleaned_df
        # the data may change in the same df?
        df_hash = hash_dataframe(loaded_df)
        logger.info(f"Dataframe hash: {df_hash[:8]}...")

        # cleaning the dataframe
        cleaner = Cleaner()
        cleaned_df = cleaner.basic_cleaner_func(loaded_df)
        return cleaned_df, start_date, end_date, df_hash

    def preview_func(self):
        loaded_df, start_date, end_date = validator_func(self.data)
        return loaded_df, start_date, end_date
