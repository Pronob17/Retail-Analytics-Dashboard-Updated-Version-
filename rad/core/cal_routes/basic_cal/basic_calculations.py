import pandas as pd
import numpy as np


class BasicCalculations:
    def __init__(self):
        self.start_date = None
        self.end_date = None
        self.total_sales = "n/a"
        self.gross_profit_margin = "n/a"
        self.total_customers = "n/a"
        self.customer_frequency = "n/a"
        self.average_order_value = "n/a"
        self.average_days_between_purchases = "n/a"

    def kpi_calculation_func(self, main_df, start_date, end_date):
        # convert to pandas datetime to make sure it's in datetime format
        start_date_pd = pd.to_datetime(start_date)
        end_date_pd = pd.to_datetime(end_date)

        # set the main_df['Date'] to be datetime
        main_df['Date'] = pd.to_datetime(main_df['Date'], errors='coerce')

        # create filter of date range
        mask = ((main_df['Date'] >= start_date_pd) & (main_df['Date'] <= end_date_pd))

        # create the filtered dataframe and take the copy to not edit the original df
        filtered_df = main_df[mask].copy()

        try:
            if 'FinalAmount' in filtered_df.columns:
                self.total_sales = filtered_df['FinalAmount'].sum()
            elif 'SellingPrice' in filtered_df.columns and 'Discount' in filtered_df.columns:
                # Calculate total sales based on SellingPrice and Discount
                self.total_sales = ((filtered_df['Quantity'] * filtered_df['SellingPrice']) - (
                        filtered_df['Quantity'] * filtered_df['SellingPrice'] * filtered_df[
                    'Discount'] / 100).sum()).mean()
        except Exception as e:
            print(e)
            self.total_sales = "n/a"

        #gross profit margin
        try:
            if 'FinalAmount' in filtered_df.columns and 'CostPrice' in filtered_df.columns:
                revenue = filtered_df['FinalAmount'].sum()
                cogs = (filtered_df['Quantity'] * filtered_df['CostPrice']).sum()
                self.gross_profit_margin = (revenue - cogs) / revenue * 100 if revenue > 0 else 0
            else:
                self.gross_profit_margin = "n/a"
        except Exception as e:
            print(e)
            self.gross_profit_margin = "n/a"

        # total customers
        try:
            self.total_customers = filtered_df['CustomerID'].nunique()
        except Exception as e:
            print(e)

        # customer frequency
        try:
            self.customer_frequency = filtered_df['TransactionID'].nunique() / filtered_df['CustomerID'].nunique()
        except Exception as e:
            print(e)

        # average order value
        try:
            self.average_order_value = filtered_df['FinalAmount'].sum() / filtered_df['TransactionID'].nunique()
        except Exception as e:
            print(e)
            self.average_order_value = 0

        try:
            df_sorted = filtered_df.sort_values(['CustomerID', 'Date'])
            prev_date_index = df_sorted.groupby('CustomerID')['Date'].shift(1)
            df_sorted['PrevDate'] = prev_date_index[~prev_date_index.isnull()]

            df_sorted['DaysBetween'] = (df_sorted['Date'] - df_sorted['PrevDate']).dt.days

            self.average_days_between_purchases = df_sorted['DaysBetween'].dropna().mean()
        except Exception as e:
            print(e)

        # creating the dictionary payload
        result = {
            "totalSales": self.total_sales,
            "grossProfitMargin": self.gross_profit_margin,
            "totalCustomers": self.total_customers,
            "customerFrequency": self.customer_frequency,
            "averageOrderValue": self.average_order_value,
            "averageDaysBetweenPurchases": self.average_days_between_purchases
        }

        # rounding off the values to 2 decimal places
        for key, values in result.items():
            result[key] = round(values, 2)

        return result
