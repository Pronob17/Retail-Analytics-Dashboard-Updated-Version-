# utils/cleaner.py
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer



class Cleaner:
    def __init__(self):
        pass

    def basic_cleaner_func(self, loaded_df):
        if not isinstance(loaded_df, pd.DataFrame) or loaded_df.empty:
            return pd.DataFrame()

        # Take the copy of the dataframe
        df = loaded_df.copy()

        # Convert Date to datetime - this is the missing step
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

        # get id column
        all_id_columns = [col for col in df.columns if "ID" in col]

        # filter out the id column
        all_except_id_columns = [col for col in df.columns if 'ID' not in col]

        # filter out the date column
        numerical_categorical_columns = [col for col in all_except_id_columns if col != 'Date']

        # convert the convertable numerical column
        num_col = []
        cat_col = []
        for col in numerical_categorical_columns:
            converted = pd.to_numeric(df[col], errors='coerce')

            # numerical ratio
            numeric_ratio = converted.notna().sum() / len(df)

            # check 50% threshold and then convert to numeric if greater than that
            if numeric_ratio > 0.5:
                df[col] = converted
                num_col.append(col)
            else:
                cat_col.append(col)

        # STARTING THE IMPUTATION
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
        processed_df = pd.DataFrame(processed_array, columns=num_col + cat_col)

        # add the id columns
        processed_final_df = pd.concat([df[all_id_columns].reset_index(drop=True), processed_df], axis=1)
        cleaned_df = pd.concat([processed_final_df, df['Date'].reset_index(drop=True)], axis=1)

        # Ensure key columns have correct types
        df["TransactionID"] = df["TransactionID"].astype(str)
        df["CustomerID"] = df["CustomerID"].astype(str)

        return cleaned_df
