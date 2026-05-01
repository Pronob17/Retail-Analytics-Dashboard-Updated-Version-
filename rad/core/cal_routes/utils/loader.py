# This module converts the JSON data received from request to dataframe.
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
        Converts list of transaction dicts → DataFrame with standardized columns
        """
        logger.info('Loader function entered...')
        # ─── Column standardization ──────────────────────────────────────────────
        cur_loc = os.getcwd()
        mapped_json_file = os.path.join(cur_loc, 'columns_dictionary_restricted.json')

        # Convert the JSON file to dictionary
        with open(mapped_json_file, "r") as f:
            mapper_dictionary = json.load(f)

        # Now convert the 'transactions' list of dictionaries to dataframe
        self.loaded_df = pd.DataFrame(transactions)
        # Take the columns for mapping
        user_col = self.loaded_df.columns

        # Loop through each mapping_dict and columns of the user_col
        for std_key, std_val in mapper_dictionary.items():
            for col in user_col:
                # Now check if the item is available in each of the standard mappings
                if col in std_val:
                    self.loaded_df.rename(columns={col:std_key}, inplace=True)
                    break

        # The original user columns and mapped and standardized columns are printed.
        print(f"The old columns were:\n{user_col}")
        print(f"The updated columns are:{self.loaded_df.columns}")

        logger.info('Loader function exited.')
        return self.loaded_df
