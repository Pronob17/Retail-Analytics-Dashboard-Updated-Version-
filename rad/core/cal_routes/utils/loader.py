# this module converts the JSON file to dataframe
import os
import pandas as pd
import json


class Loader:
    def __init__(self):
        self.loaded_df = pd.DataFrame([])

    def json_to_df_func(self, transactions):
        """
        Converts list of transaction dicts → DataFrame with standardized columns
        """
        if not transactions:
            raise ValueError("No transactions provided (empty list)")

        # ─── Defensive: force all keys to strings ───────────────────────────────
        cleaned_transactions = [
            {str(key): value for key, value in tx.items()}
            for tx in transactions
        ]

        # Create DataFrame
        self.loaded_df = pd.DataFrame(cleaned_transactions)

        # Debug: show what we actually received
        print("🔍 Raw incoming columns (before any renaming):")
        print(self.loaded_df.columns.tolist())
        print("\nFirst record (sample):")
        if not self.loaded_df.empty:
            print(self.loaded_df.iloc[0].to_dict())
        else:
            print("(DataFrame is empty)")

        # ─── Column standardization ──────────────────────────────────────────────
        cur_loc = os.getcwd()
        mapping_path = os.path.join(cur_loc, 'columns_dictionary_restricted.json')

        try:
            with open(mapping_path, 'r') as f:
                alternative_names = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Mapping file not found: {mapping_path}")
        except json.JSONDecodeError:
            raise ValueError("Invalid JSON in columns_dictionary_restricted.json")

        standard_columns = list(alternative_names.keys())

        matched_columns = {}
        invalid_columns = []

        # Case-insensitive matching
        df_cols_lower = {col.lower(): col for col in self.loaded_df.columns}

        for std_col in standard_columns:
            alternatives = alternative_names.get(std_col, [])
            alternatives_lower = [alt.lower() for alt in alternatives] + [std_col.lower()]

            matched_col_lower = next(
                (col for col in alternatives_lower if col in df_cols_lower),
                None
            )

            if matched_col_lower:
                original_col = df_cols_lower[matched_col_lower]
                matched_columns[std_col] = original_col
            else:
                invalid_columns.append(std_col)

        # Perform renames
        for std_col, orig_col in matched_columns.items():
            self.loaded_df.rename(columns={orig_col: std_col}, inplace=True)

        # Debug: show result after renaming
        print("\n📋 Columns AFTER renaming / standardization:")
        print(self.loaded_df.columns.tolist())

        if 'Date' not in self.loaded_df.columns:
            print("⚠️  WARNING: No 'Date' column found after mapping!")
            print("   Possible original names in data:",
                  [c for c in self.loaded_df.columns if 'date' in c.lower()])

        # ─── Derived columns (only if needed) ────────────────────────────────────
        if "FinalAmount" not in self.loaded_df.columns:
            required = ["SellingPrice", "Quantity", "DiscountPercent"]
            if all(col in self.loaded_df.columns for col in required):
                price = self.loaded_df["SellingPrice"].fillna(0)
                qty = self.loaded_df["Quantity"].fillna(0)
                disc = self.loaded_df["DiscountPercent"].clip(0, 100).fillna(0) / 100
                self.loaded_df["FinalAmount"] = (price * qty * (1 - disc)).round(2)

        if "DiscountPercent" not in self.loaded_df.columns:
            required = ["CostPrice", "Quantity", "FinalAmount"]
            if all(col in self.loaded_df.columns for col in required):
                cp = self.loaded_df["CostPrice"]
                qty = self.loaded_df["Quantity"]
                fa = self.loaded_df["FinalAmount"]
                self.loaded_df["DiscountPercent"] = ((cp * qty - fa) / (cp * qty + 1e-10)) * 100

        # Validity report
        validity_df = pd.DataFrame(
            [(std, matched_columns.get(std, None)) for std in standard_columns],
            columns=["Standard Column", "Matched Column"]
        )

        print("\n🔑 Validity Mapping:")
        print(validity_df)

        return self.loaded_df, validity_df
