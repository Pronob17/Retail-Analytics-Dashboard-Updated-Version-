# This module converts the JSON data received from request to dataframe.
from importlib.resources import files

import os
import pandas as pd
import json
import logging
logger = logging.getLogger(__name__)


class Loader:
    def __init__(self):
        self.loaded_df = pd.DataFrame([])

    def json_to_df_func(self, transactions):
        """
        Converts list of transaction dicts → DataFrame
        with standardized columns
        using the mapping file stored inside the package.
        """
        logger.info('Loader function entered...')

        try:
            # ─── Load mapping file from package resources ────────────────────
            # This works reliably whether running from source,
            # installed package,
            # PyInstaller, Docker, etc.
            json_file = files(__package__)/"columns_dictionary_restricted.json"

            with json_file.open("r", encoding="utf-8") as f:
                mapper_dictionary = json.load(f)

            logger.info(f"Successfully loaded column mapper with {len(mapper_dictionary)} entries.")

        except Exception as e:
            logger.error(
                f"Failed to load columns_dictionary_restricted.json: {e}")
            raise RuntimeError(
                """Column mapping file
                'columns_dictionary_restricted.json' not found."""
                "Make sure it exists in backend/core/cal_routes/utils/"
            ) from e

        # ─── Convert transactions to DataFrame ───────────────────────────────
        self.loaded_df = pd.DataFrame(transactions)

        if self.loaded_df.empty:
            logger.warning("Received empty transaction data.")
            return self.loaded_df

        # Take the columns for mapping
        user_col = self.loaded_df.columns.tolist()

        # Column standardization logic
        for std_key, std_val in mapper_dictionary.items():
            for col in user_col:
                if col in std_val:
                    self.loaded_df.rename(columns={col: std_key}, inplace=True)
                    logger.debug(f"Mapped column '{col}' → '{std_key}'")
                    break

        # Logging for debugging
        logger.info(f"Column mapping completed. Old columns: {user_col}")
        logger.info(f"New columns: {list(self.loaded_df.columns)}")

        # Optional: Print only in development / debug mode
        if logger.isEnabledFor(logging.DEBUG):
            print(f"The old columns were:\n{user_col}")
            print(f"The updated columns are: {self.loaded_df.columns}")

        logger.info('Loader function exited.')
        return self.loaded_df
