import pandas as pd
import time

import logging
logger = logging.getLogger(__name__)


class PreviewStats:
    def __init__(self, loaded_dict_df):
        self.loaded_df = pd.DataFrame(loaded_dict_df)


    def summary_statistics_func(self):
        """
        A function displaying summary statistics of the dataframe.
        :return:
        """
        logger.info('Summary statistics is being calculated...')
        start_time = time.time()

        result_df = self.loaded_df.describe(include='all')
        print(result_df)

        #summary_statistics =  result_df.to_dict(orient='records')
        summary_statistics = result_df.reset_index().rename(columns={'index': 'statistics'}).to_dict(orient='records')

        duration = time.time() - start_time
        logger.info(f"Summary statistics generated in {duration:.4f} seconds.")
        return summary_statistics