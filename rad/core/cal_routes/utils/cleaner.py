# utils/cleaner.py
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer



class Cleaner:
    def __init__(self):
        pass

    def basic_cleaner_func(self, df):
        if not isinstance(df, pd.DataFrame) or df.empty:
            return pd.DataFrame()

        # Convert Date to datetime - this is the missing step
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

        return df

    def ml_cleaner_func(self, df):
        # some machine learning cleaning operations

        return df