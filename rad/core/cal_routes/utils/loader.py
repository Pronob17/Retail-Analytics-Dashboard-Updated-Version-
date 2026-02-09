# this module converts the JSON file to dataframe
import os
import pandas as pd
import json


class Loader:
    def __init__(self):
        self.loaded_df = None

        # Import the column mapper JSON file
        cur_loc = os.getcwd()
        with open(cur_loc + '/columns_dictionary_restricted.json', 'r') as f:
            column_data = json.load(f)
        self.column_data = column_data


    def json_to_df_func(self, transactions):
        self.loaded_df = pd.DataFrame(transactions)
        return self.loaded_df