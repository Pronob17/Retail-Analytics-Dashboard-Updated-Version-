from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
#from kneed import KneeLocator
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
                Imputes and scales the cleaned_date_main_df dataframe using SimpleImputer for the numerical columns and scales it too.
                Calculates the sales forecasting for test data and most importantly, the next day's Final Amount.
                :return: a dictionary with sales forcast
        """
        logger.info('Sales forcasting function entered...')
        start_time = time.time()
        # take the copy of the item
        ml_linear_regression_df = cleaned_df.copy()

        # only take the numerical column
        num_col = ml_linear_regression_df.select_dtypes(include=['number']).columns.tolist()

        # create new df with only numerical column for ml model
        ml_final_df = ml_linear_regression_df[num_col].copy()

        # split the data for target and feature
        try:
            X = ml_final_df.drop('FinalAmount', axis=1)
            y = ml_final_df['FinalAmount']

            # train-test split
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=17)

            # pipeline
            pipeline = Pipeline(steps=[
                ('imputer', SimpleImputer(strategy='median', add_indicator=True)),
                ('scaler', StandardScaler()),
                ('model', LinearRegression())
            ])

            # fit
            pipeline.fit(X_train, y_train)

            # scores
            train_score = pipeline.score(X_train, y_train)
            test_score = pipeline.score(X_test, y_test)

            # prediction
            y_pred = pipeline.predict(X_test)

            # attach predictions to test set
            test_df = ml_linear_regression_df.loc[y_test.index].copy()
            test_df['Predicted Final Amount'] = y_pred
            test_df['Actual Final Amount'] = y_test
            test_df = test_df.sort_values(by='Date')
            test_df.set_index('Date', inplace=True)

            # monthly resample
            monthly_df = test_df.resample('ME').sum(numeric_only=True).reset_index()

            # next day forecast
            last_day = ml_linear_regression_df['Date'].max()
            next_day = f'{(last_day + pd.Timedelta(days=1)).date():%d-%m-%Y}'

            # average features for prediction
            lifetime_avg_features = pd.DataFrame([X.mean()], columns=X.columns)
            next_day_prediction = pipeline.predict(lifetime_avg_features)[0]
            logger.info('Next day prediction calculated successfully.')

        except Exception as e:
            logger.warning(f'Exception happened: {e}')
            print(e)
            train_score = 0
            test_score = 0
            next_day = 'N/A'
            next_day_prediction = 0

        sales_forecast_dict = {
            'Train R2 Score': round(train_score, 4),
            'Test R2 Score': round(test_score, 4),
            'Reliability Percentage': f"{round(max(0, test_score) * 100, 2)}%",
            'Next Day': next_day,
            'Next Day Predictions': next_day_prediction,
        }

        duration = time.time() - start_time
        logger.info(f"Sales forcasting done in {duration:.4f} seconds.")
        logger.info('Sales forcasting function exited.')
        return sales_forecast_dict
    def ml_customer_segmentation_func(self, cleaned_df):
        # perform customer segmentation operations
        return cleaned_df

    def ml_customer_lifetime_value_func(self, cleaned_df):
        # perform clv operations
        return cleaned_df