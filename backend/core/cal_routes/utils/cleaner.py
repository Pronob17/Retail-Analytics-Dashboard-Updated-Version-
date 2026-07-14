# utils/cleaner.py
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
import logging
logger = logging.getLogger(__name__)


class Cleaner:
    def __init__(self):
        pass

    def basic_cleaner_func(self, loaded_df):
        """
        Cleans the dataframe by handling types, identifying feature roles,
        and imputing missing values using Scikit-Learn pipelines.
        :return: cleaned dataframe
        """
        logger.info('Cleaner function entered...')
        # GOOD: Guard clause for empty or invalid inputs
        if not isinstance(loaded_df, pd.DataFrame) or loaded_df.empty:
            logger.warning('Empty or invalid data.')
            return pd.DataFrame()

        # Take the copy of the dataframe
        df = loaded_df.copy()

        # TIP: Converting to datetime early is smart
        # for downstream feature engineering.
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

        # Logic to separate ID columns (metadata) from Features.
        # get id column
        all_id_columns = [col for col in df.columns if "ID" in col]

        # filter out the id column
        all_except_id_columns = [col for col in df.columns if 'ID' not in col]

        # filter out the date column
        numerical_categorical_columns = [
            col for col in all_except_id_columns if col != 'Date']

        # convert the convertable numerical column
        num_col = []
        cat_col = []
        # LOGIC CHECK: Dynamic type inference.
        for col in numerical_categorical_columns:
            converted = pd.to_numeric(df[col], errors='coerce')

            # numerical ratio
            numeric_ratio = converted.notna().sum() / len(df)

            # check 50% threshold and then convert to numeric
            # if greater than that
            if numeric_ratio > 0.5:
                df[col] = converted
                num_col.append(col)
            else:
                cat_col.append(col)

        # STARTING THE IMPUTATION
        # TRANSFORMERS
        # NOTE: SimpleImputer with 'mean' returns floats.
        # If your data had integers, they will stay floats after this.
        # numerical transformation
        numerical_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='mean'))
        ])

        # categorical transformation
        categorical_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='most_frequent'))
        ])

        # full column transformer
        preprocessor = ColumnTransformer(transformers=[
            ('num', numerical_transformer, num_col),
            ('cat', categorical_transformer, cat_col)
        ])

        # fit and transform the data
        processed_array = preprocessor.fit_transform(df)

        # convert to dataframe
        # WARNING: processed_df changes
        # the original column order to [num_cols, cat_cols]
        processed_df = pd.DataFrame(processed_array, columns=num_col + cat_col)

        # add the id columns
        # REASSEMBLY
        # Using reset_index(drop=True) is crucial here
        # to prevent alignment issues—good job.
        processed_final_df = pd.concat(
            [df[all_id_columns].reset_index(drop=True), processed_df], axis=1)

        # Ensure 'Date' exists before trying
        # to concat it back to avoid KeyErrors
        if 'Date' in df.columns:
            cleaned_df = pd.concat(
                [processed_final_df, df['Date'].reset_index(drop=True)],
                axis=1)
        else:
            cleaned_df = processed_final_df

        # Ensure key columns have correct types
        if "TransactionID" in cleaned_df.columns:
            cleaned_df["TransactionID"] = cleaned_df[
                "TransactionID"].astype(str)
        if "CustomerID" in cleaned_df.columns:
            cleaned_df["CustomerID"] = cleaned_df["CustomerID"].astype(str)

        logger.info('Cleaner function exited.')
        return cleaned_df
