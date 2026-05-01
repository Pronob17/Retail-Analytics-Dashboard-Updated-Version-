import pandas as pd
import logging
logger = logging.getLogger(__name__)
import time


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
        """
        This function calculates the dataframe and gives kpi as results.
        :param main_df:
        :param start_date:
        :param end_date:
        :return: result as dictionary
        """
        start_time = time.time()
        # convert to pandas datetime to make sure it's in datetime format
        start_date_pd = pd.to_datetime(start_date)
        end_date_pd = pd.to_datetime(end_date)

        # set the main_df['Date'] to be datetime
        main_df['Date'] = pd.to_datetime(main_df['Date'], errors='coerce')

        # create filter of date range
        mask = ((main_df['Date'] >= start_date_pd) & (main_df['Date'] <= end_date_pd))

        # create the filtered dataframe and take the copy to not edit the original df
        filtered_df = main_df[mask].copy()

        # Calculating total sales
        try:
            if 'FinalAmount' in filtered_df.columns:

                self.total_sales = filtered_df['FinalAmount'].sum()
                logger.info('Final Amount calculated successfully.')
            else:
                if all(col in filtered_df.columns for col in ['SellingPrice', 'Quantity', 'DiscountPercent']):
                    line_total = (
                            filtered_df['SellingPrice']
                            * filtered_df['Quantity']
                            * (1 - filtered_df['DiscountPercent'].fillna(0) / 100)
                    )
                    self.total_sales = line_total.sum()
                    logger.info('Final Amount calculated successfully.')
        except Exception as e:
            logger.warning(f'Received exception in KPI: {e}')
            print(e)

        # Calculating gross profit margin
        try:
            if 'FinalAmount' in filtered_df.columns and 'CostPrice' in filtered_df.columns:
                revenue = filtered_df['FinalAmount'].sum()
                cogs = (filtered_df['Quantity'] * filtered_df['CostPrice']).sum()
                self.gross_profit_margin = (revenue - cogs) / revenue * 100 if revenue > 0 else 0
                logger.info('Gross profit margin calculated successfully.')
        except Exception as e:
            logger.warning(f'Received exception in KPI: {e}')
            print(e)

        # Calculating total customers
        try:
            self.total_customers = filtered_df['CustomerID'].nunique()
            logger.info('Total customers calculated successfully.')
        except Exception as e:
            logger.warning(f'Received exception in KPI: {e}')
            print(e)

        # Calculating customer frequency
        try:
            self.customer_frequency = filtered_df['TransactionID'].nunique() / filtered_df['CustomerID'].nunique()
            logger.info('Customer frequency calculated successfully.')
        except Exception as e:
            logger.warning(f'Received exception in KPI: {e}')
            print(e)

        # Calculating average order value
        try:
            self.average_order_value = filtered_df['FinalAmount'].sum() / filtered_df['TransactionID'].nunique()
            logger.info('Average order value calculated successfully.')
        except Exception as e:
            logger.warning(f'Received exception in KPI: {e}')
            print(e)
            self.average_order_value = 0

        # Calculating average days between purchases
        try:
            df_sorted = filtered_df.sort_values(['CustomerID', 'Date'])
            prev_date_index = df_sorted.groupby('CustomerID')['Date'].shift(1)
            df_sorted['PrevDate'] = prev_date_index[~prev_date_index.isnull()]

            df_sorted['DaysBetween'] = (df_sorted['Date'] - df_sorted['PrevDate']).dt.days

            self.average_days_between_purchases = df_sorted['DaysBetween'].dropna().mean()
            logger.info('Average days between purchases calculated successfully.')
        except Exception as e:
            logger.warning(f'Received exception in KPI: {e}')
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

        duration = time.time() - start_time
        logger.info(f"KPI Payload generated in {duration:.4f} seconds for {len(filtered_df)} rows.")

        return result
