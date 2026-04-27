# tests/test_calculations.py
def test_kpi_endpoint(authenticated_client):
    test_data = {
        "startDate": "2024-01-01",
        "endDate": "2024-12-31",
        "transactions": [
            {
                "TransactionID": "T001",
                "CustomerID": "C001",
                "Date": "2024-06-15",
                "Quantity": 2,
                "SellingPrice": 1500.0,
                "CostPrice": 900.0,
                "Discount": 10,
                "FinalAmount": 2700.0
            }
        ]
    }

    response = authenticated_client.post("/calculations/kpi", json=test_data)
    assert response.status_code == 200, f"KPI failed: {response.status_code} - {response.get_data(as_text=True)}"
    data = response.get_json()
    assert "totalSales" in data


def test_ml_endpoint(authenticated_client):
    test_data = {
        "startDate": "2024-01-01",
        "endDate": "2024-12-31",
        "transactions": [
            {
                "TransactionID": "T001",
                "CustomerID": "C001",
                "Date": "2024-06-15",
                "Quantity": 2,
                "SellingPrice": 1500.0,
                "CostPrice": 900.0,
                "Discount": 10,
                "FinalAmount": 2700.0
            }
        ]
    }

    response = authenticated_client.post("/calculations/ml", json=test_data)
    assert response.status_code == 200, f"ML failed: {response.status_code} - {response.get_data(as_text=True)}"
    data = response.get_json()
    assert "Sales Forecast" in data