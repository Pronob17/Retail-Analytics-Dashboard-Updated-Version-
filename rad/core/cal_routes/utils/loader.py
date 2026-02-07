# this module converts the json file to dataframe
import pandas as pd

class Loader:
    def __init__(self):
       self.loaded_df = None

    def json_to_df_func(self, transactions):
        self.loaded_df = pd.DataFrame(transactions)
        return self.loaded_df