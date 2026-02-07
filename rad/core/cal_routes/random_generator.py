import os
import json
from datetime import datetime, timedelta
import random

random.seed(42)

# ────────────────────────────────────────────────
# Configuration - different store personalities
# ────────────────────────────────────────────────
store_profiles = [
    {"name_suffix": "Premium",   "price_low": 1200,  "price_high": 3500, "discount_prob_high": 0.15, "avg_qty": 1.4},
    {"name_suffix": "Mid-Range", "price_low": 600,   "price_high": 2200, "discount_prob_high": 0.30, "avg_qty": 1.8},
    {"name_suffix": "Budget",    "price_low": 300,   "price_high": 1400, "discount_prob_high": 0.50, "avg_qty": 2.3},
    {"name_suffix": "Outlet",    "price_low": 200,   "price_high": 1000, "discount_prob_high": 0.65, "avg_qty": 2.7},
    {"name_suffix": "Trendy",    "price_low": 900,   "price_high": 2800, "discount_prob_high": 0.25, "avg_qty": 1.6},
]

# Extend to 100 stores by cycling through profiles
profiles = (store_profiles * (100 // len(store_profiles) + 1))[:100]

base_customers = [f"C{i:03d}" for i in range(1, 81)]  # 80 customers

def random_transaction(day_offset, profile):
    """Generate one transaction with store-specific behavior"""
    base_date = datetime(2024, 1, 1)
    offset = day_offset + random.randint(-30, 120)
    tx_date = base_date + timedelta(days=offset)

    # Seasonal boost: slightly higher quantity in Nov-Dec
    seasonal_factor = 1.3 if tx_date.month >= 11 else 1.0

    # Quantity influenced by store type + season
    quantity = random.choices(
        [1, 2, 3, 4],
        weights=[0.50, 0.28, 0.15, 0.07]
    )[0]
    quantity = max(1, int(quantity * seasonal_factor * profile["avg_qty"]))

    # Price range depends on store profile
    selling_price = round(random.uniform(profile["price_low"], profile["price_high"]), 2)

    # Higher discount probability for budget/outlet stores
    discount = random.choices(
        [0, 5, 10, 15, 20, 25, 30],
        weights=[0.40, 0.15, 0.12, 0.10, 0.10, 0.08, 0.05] if profile["discount_prob_high"] > 0.4 else
                [0.55, 0.18, 0.12, 0.08, 0.05, 0.02, 0.00]
    )[0]

    cost_price = round(selling_price * random.uniform(0.50, 0.75), 2)

    return {
        "Date": tx_date.strftime("%Y-%m-%d"),
        "TransactionID": f"T{random.randint(100000, 999999)}",
        "CustomerID": random.choice(base_customers),
        "Quantity": quantity,
        "SellingPrice": selling_price,
        "Discount": discount,
        "CostPrice": cost_price
    }


# ────────────────────────────────────────────────
# Generate datasets
# ────────────────────────────────────────────────
datasets = []

for i in range(1, 101):
    profile = profiles[i-1]
    n_rows = random.randint(6, 18)  # a bit more variation

    # Each store has its own "active" periods (start_day spread)
    start_day = (i - 1) * 35   # slightly overlapping periods

    transactions = [
        random_transaction(start_day + j * 2, profile)
        for j in range(n_rows)
    ]

    # Sort by date for realism
    transactions.sort(key=lambda x: x["Date"])

    datasets.append({
        "id": i,
        "name": f"Simulated Store {i:02d} - {profile['name_suffix']} 2024",
        "startDate": "2024-01-01",
        "endDate": "2024-12-31",
        "transactions": transactions
    })


# ────────────────────────────────────────────────
# Save as flat list (recommended format)
# ────────────────────────────────────────────────
with open("../../100_test_datasets.json", "w", encoding="utf-8") as f:
    json.dump(datasets, f, indent=2, ensure_ascii=False)

print("Created 100_test_datasets.json")
print(f"→ Contains {len(datasets)} datasets as a flat list")
print(f"→ Total transactions: {sum(len(d['transactions']) for d in datasets)}")
print(f"→ File saved at: {os.path.abspath('../../100_test_datasets.json')}")