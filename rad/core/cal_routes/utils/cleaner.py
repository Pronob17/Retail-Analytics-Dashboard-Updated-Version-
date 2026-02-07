# utils/cleaner.py

import pandas as pd

class Cleaner:
    def __init__(self):
        pass

    def basic_cleaner_func(self, df):
        if not isinstance(df, pd.DataFrame) or df.empty:
            return pd.DataFrame()

        # Convert Date to datetime - this is the missing step
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

            # Optional: drop rows with invalid dates
            """invalid = df['Date'].isna().sum()
            if invalid > 0:
                print(f"Warning: dropped {invalid} rows with invalid dates")
                df = df.dropna(subset=['Date'])"""

        # Your other cleaning steps here...

        return df