from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from kneed import KneeLocator
from sklearn.metrics import davies_bouldin_score
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
import pandas as pd
import time

import logging
logger = logging.getLogger(__name__)


class MachineLearningCalculations:
    def __init__(self):
        pass

    def ml_sales_forecasting_func(self, cleaned_df):
        """
        Calculates sales forecasting using Linear Regression.
        """
        logger.info('Sales forecasting function entered...')
        start_time = time.time()
        ml_linear_regression_df = cleaned_df.copy()

        num_col = ml_linear_regression_df.select_dtypes(include=['number']).columns.tolist()
        ml_final_df = ml_linear_regression_df[num_col].copy()

        try:
            X = ml_final_df.drop('FinalAmount', axis=1)
            y = ml_final_df['FinalAmount']

            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=17)

            pipeline = Pipeline(steps=[
                ('imputer', SimpleImputer(strategy='median', add_indicator=True)),
                ('scaler', StandardScaler()),
                ('model', LinearRegression())
            ])

            pipeline.fit(X_train, y_train)

            train_score = pipeline.score(X_train, y_train)
            test_score = pipeline.score(X_test, y_test)

            # Next day forecast logic
            last_day = ml_linear_regression_df['Date'].max()
            next_day = f'{(last_day + pd.Timedelta(days=1)).date():%d-%m-%Y}'
            lifetime_avg_features = pd.DataFrame([X.mean()], columns=X.columns)
            next_day_prediction = pipeline.predict(lifetime_avg_features)[0]

        except Exception as e:
            logger.warning(f'Exception happened in Forecasting: {e}')
            train_score, test_score, next_day_prediction = 0, 0, 0
            next_day = 'N/A'

        sales_forecast_dict = {
            'Train R2 Score': round(train_score, 4),
            'Test R2 Score': round(test_score, 4),
            'Reliability Percentage': f"{round(max(0, test_score) * 100, 2)}%",
            'Next Day': next_day,
            'Next Day Predictions': round(next_day_prediction, 2),
        }

        logger.info(f"Time taken in sales forcasting: {(time.time() - start_time):.4f}")
        return sales_forecast_dict

    def ml_customer_segmentation_func(self, cleaned_df, k_range=range(1, 11)):
        """
        Performs RFM-based customer segmentation using KMeans.
        Now accepts cleaned_df as a parameter.
        """
        logger.info('Customer Segmentation function entered...')
        start_time = time.time()
        try:
            df = cleaned_df.copy()
            df['Date'] = pd.to_datetime(df['Date'])

            # Calculate RFM
            snapshot_date = df['Date'].max() + pd.Timedelta(days=1)
            rfm = df.groupby('CustomerID').agg({
                'Date': lambda x: (snapshot_date - x.max()).days,
                'TransactionID': 'nunique',
                'FinalAmount': 'sum'
            }).reset_index()
            rfm.columns = ['CustomerID', 'Recency', 'Frequency', 'Monetary']

            X = rfm[['Recency', 'Frequency', 'Monetary']]

            # Optimal K calculation
            wcss = []
            for k in k_range:
                p = Pipeline([('scaler', StandardScaler()), ('kmeans', KMeans(n_clusters=k, random_state=42, n_init=10))])
                p.fit(X)
                wcss.append(p.named_steps['kmeans'].inertia_)

            kl = KneeLocator(k_range, wcss, curve='convex', direction='decreasing')
            best_k = kl.elbow or 3

            # Final Clustering
            final_pipeline = Pipeline([
                ('scaler', StandardScaler()),
                ('kmeans', KMeans(n_clusters=best_k, random_state=42, n_init=10))
            ])
            rfm['Segment'] = final_pipeline.fit_predict(X)

            summary_df = rfm.groupby('Segment')[['Recency', 'Frequency', 'Monetary']].mean()
            summary_df['CustomerCount'] = rfm['Segment'].value_counts()
            summary_dict = summary_df.round(2).to_dict(orient='index')

            # Reliability (DBI Score)
            scaled_X = final_pipeline.named_steps['scaler'].transform(X)
            dbi_score = davies_bouldin_score(scaled_X, rfm['Segment'])
            reliability_pct = round(max(0.0, 1 - (dbi_score / 2)) * 100, 2)

            logger.info(f"Time taken in customer segmentation: {(time.time() - start_time):.4f}")
            return {
                'status': 'success',
                'best_k': int(best_k),
                'reliability_percentage': f"{reliability_pct}%",
                'segments': summary_dict
            }

        except Exception as e:
            logger.error(f"Segmentation failed: {e}")
            return {'status': 'error', 'message': str(e)}

    def ml_customer_lifetime_value_func(self, cleaned_df):
        """
        Calculates CLV using Regression.
        Now accepts cleaned_df as a parameter.
        """
        logger.info('CLV function entered...')
        start_time = time.time()
        try:
            df = cleaned_df.copy()
            df['Date'] = pd.to_datetime(df['Date'])

            # Feature Engineering for CLV
            customer_df = df.groupby('CustomerID').agg({
                'TransactionID': 'nunique',
                'FinalAmount': 'sum',
                'Quantity': 'mean',
                'Date': [lambda x: (x.max() - x.min()).days, 'count']
            }).reset_index()

            customer_df.columns = ['CustomerID', 'Frequency', 'Monetary', 'AvgQuantity', 'Age', 'TxCount']

            X = customer_df[['Age', 'Frequency', 'AvgQuantity']]
            y = customer_df['Monetary']

            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.33, random_state=42)

            model = LinearRegression()
            model.fit(X_train, y_train)

            r2_test = r2_score(y_test, model.predict(X_test))
            mae = mean_absolute_error(y_test, model.predict(X_test))

            customer_df['CLV_Predicted'] = model.predict(X).round(2)

            top_customers = customer_df[['CustomerID', 'CLV_Predicted']].sort_values(
                by='CLV_Predicted', ascending=False
            ).head(10).to_dict(orient='records')

            logger.info(f"Time taken to find customer lifetime value: {(time.time() - start_time):.4f}")
            return {
                'status': 'success',
                'reliability': f"{round(max(0, r2_test) * 100, 2)}%",
                'mean_absolute_error': round(mae, 2),
                'top_predicted_customers': top_customers
            }

        except Exception as e:
            logger.error(f"CLV calculation failed: {e}")
            return {'status': 'error', 'message': str(e)}