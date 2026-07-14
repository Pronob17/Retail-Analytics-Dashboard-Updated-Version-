import pandas as pd
import time

from ....extensions import cache

import logging
logger = logging.getLogger(__name__)


class BasicCalculations:
    def __init__(self):
        self.start_date = None
        self.end_date = None
        self.total_sales = None
        self.gross_profit_margin = None
        self.total_customers = None
        self.customer_frequency = None
        self.average_order_value = None
        self.average_days_between_purchases = None
        self.net_sales = None

    def kpi_calculation_func(self,
                             main_df, start_date, end_date,
                             df_hash=None, use_cache=True):
        """
        This function calculates the dataframe and gives kpi as results.
        :param main_df:
        :param start_date:
        :param end_date:
        :param df_hash:
        :param use_cache:
        :return: result as dictionary
        """
        start_time = time.time()

        # ✅ Check cache if hash provided
        if use_cache and df_hash:
            cache_key = f"kpi:{df_hash}"
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                logger.info(f"✅ KPI Cache HIT (hash: {df_hash[:8]})")
                return cached_result
        # ✅ Add this line for cache miss
        logger.info(
            f"🔄 KPI Cache MISS (hash: {df_hash[:8] if df_hash else 'N/A'})")

        # convert to pandas datetime to make sure it's in datetime format
        start_date_pd = pd.to_datetime(start_date)
        end_date_pd = pd.to_datetime(end_date)

        # set the main_df['Date'] to be datetime
        main_df['Date'] = pd.to_datetime(main_df['Date'], errors='coerce')

        # create filter of date range
        mask = ((main_df['Date'] >= start_date_pd) & (main_df['Date'] <= end_date_pd))

        # create the filtered dataframe and take the copy
        # to not edit the original df
        filtered_df = main_df[mask].copy()

        # 1. SALES CALCULATION (Gross vs Net)
        # Why: In industry, we trust 'FinalAmount' as the cash-in-hand (Net).
        try:
            has_final = 'FinalAmount' in filtered_df.columns
            has_details = all(col in filtered_df.columns for col in ['SellingPrice', 'Quantity'])

            if has_final:
                self.net_sales = filtered_df['FinalAmount'].sum()
                # Total Sales (Gross) is the sticker price before
                # any deductions.
                self.total_sales = (filtered_df['SellingPrice'] * filtered_df[
                    'Quantity']).sum() if has_details else self.net_sales
            elif has_details:
                gross_series = filtered_df['SellingPrice'] * filtered_df['Quantity']
                self.total_sales = gross_series.sum()
                # If no FinalAmount, we manually derive Net using
                # DiscountPercent.
                if 'DiscountPercent' in filtered_df.columns:
                    self.net_sales = (gross_series * (1 - filtered_df['DiscountPercent'].fillna(0) / 100)).sum()
                else:
                    self.net_sales = self.total_sales
            logger.info("Sales metrics calculated successfully.")
        except Exception as e:
            logger.error(f"Error calculating Sales: {e}")

        # 2. CUSTOMER & ORDER VOLUME METRICS
        # Why: .nunique() is used because one transaction
        # or customer can span multiple rows/items.
        try:
            unique_orders = filtered_df['TransactionID'].nunique()
            unique_customers = filtered_df['CustomerID'].nunique()

            self.total_customers = unique_customers
            logger.info("Total customer's count calculated successfully.")
            self.customer_frequency = (unique_orders / unique_customers) if unique_customers > 0 else 0
            logger.info("Customer frequency value calculated successfully.")

            # AOV: Industry standard uses
            # Net Sales (realized revenue) per transaction.
            if unique_orders > 0 and isinstance(self.net_sales, (int, float)):
                self.average_order_value = self.net_sales / unique_orders

            logger.info("Average order value calculated successfully.")
        except Exception as e:
            logger.error(f"Error calculating Customer metrics: {e}")

        # 4. PROFITABILITY (GROSS PROFIT MARGIN)
        # Why: Margin is calculated using Net Sales as the denominator
        # (standard accounting).
        try:
            if 'CostPrice' in filtered_df.columns and isinstance(self.net_sales, (int, float)):
                cogs = (
                    filtered_df['Quantity'] * filtered_df['CostPrice']).sum()
                self.gross_profit_margin = (
                    (self.net_sales - cogs) / self.net_sales * 100) if self.net_sales > 0 else 0
                logger.info("Gross profit margin calculated successfully.")
        except Exception as e:
            logger.error(f"Error calculating Margin: {e}")

        # 5. RETENTION (DAYS BETWEEN PURCHASES)
        # Why: Measures the velocity of repeat business per customer.
        try:
            # Sort by customer and time to find chronological sequences.
            df_sorted = filtered_df.sort_values(['CustomerID', 'Date'])
            # Shift moves the previous purchase date to the current row
            # for a delta calculation.
            df_sorted['PrevDate'] = df_sorted.groupby(
                'CustomerID')['Date'].shift(1)
            days_diff = (df_sorted['Date'] - df_sorted['PrevDate']).dt.days

            self.average_days_between_purchases = days_diff.dropna().mean() if not days_diff.dropna().empty else 0
            logger.info(
                "Average days between purchases calculated successfully.")
        except Exception as e:
            logger.error(f"Error calculating Retention: {e}")

        # creating the dictionary payload
        result = {
            "totalSales": self.total_sales,
            "netSales": self.net_sales,
            "grossProfitMargin": self.gross_profit_margin,
            "totalCustomers": self.total_customers,
            "customerFrequency": self.customer_frequency,
            "averageOrderValue": self.average_order_value,
            "averageDaysBetweenPurchases": self.average_days_between_purchases
        }

        # rounding off the values to 2 decimal places
        for key, values in result.items():
            try:
                result[key] = round(values, 2)
            except Exception as e:
                logger.warning(f'Exception in Rounding off {key}: {e}')
                result[key] = values

        # ✅ Store in cache
        if use_cache and df_hash:
            cache_key = f"kpi:{df_hash}"
            cache.set(cache_key, result, timeout=300)  # 5 minutes TTL
            logger.info(f"💾 KPI Cached (hash: {df_hash[:8]})")

        duration = time.time() - start_time
        logger.info(f"KPI Payload generated in {duration:.4f} seconds for {len(filtered_df)} rows.")

        return result
