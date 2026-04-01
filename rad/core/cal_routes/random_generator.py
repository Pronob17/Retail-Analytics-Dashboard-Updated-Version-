import os
import json
from datetime import datetime, timedelta
import random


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

# Extend to 1000 stores by cycling through profiles
profiles = (store_profiles * (1000 // len(store_profiles) + 1))[:1000]

base_customers = [f"C{i:03d}" for i in range(1, 81)]  # 80 customers

def random_transaction(day_offset, profile):
    """Generate one transaction with store-specific behavior + FinalAmount"""
    base_date = datetime(2024, 1, 1)
    offset = day_offset + random.randint(-30, 120)
    tx_date = base_date + timedelta(days=offset)

    seasonal_factor = 1.3 if tx_date.month >= 11 else 1.0

    quantity = random.choices(
        [1, 2, 3, 4],
        weights=[0.50, 0.28, 0.15, 0.07]
    )[0]
    quantity = max(1, int(quantity * seasonal_factor * profile["avg_qty"]))

    selling_price = round(random.uniform(profile["price_low"], profile["price_high"]), 2)

    discount = random.choices(
        [0, 5, 10, 15, 20, 25, 30],
        weights=[0.40, 0.15, 0.12, 0.10, 0.10, 0.08, 0.05] if profile["discount_prob_high"] > 0.4 else
                [0.55, 0.18, 0.12, 0.08, 0.05, 0.02, 0.00]
    )[0]

    cost_price = round(selling_price * random.uniform(0.50, 0.75), 2)

    final_amount = round(quantity * selling_price * (1 - discount / 100), 2)

    return {
        "Date": tx_date.strftime("%Y-%m-%d"),
        "TransactionID": f"T{random.randint(100000, 999999)}",
        "CustomerID": random.choice(base_customers),
        "Quantity": quantity,
        "SellingPrice": selling_price,
        "Discount": discount,
        "CostPrice": cost_price,
        "FinalAmount": final_amount
    }


# ────────────────────────────────────────────────
# Generate ALL transactions in one big list
# ────────────────────────────────────────────────
all_transactions = []

for i in range(1, 101):
    profile = profiles[i-1]
    n_rows = random.randint(6, 18)

    # Spread stores across the year
    start_day = (i - 1) * 35

    transactions = [
        random_transaction(start_day + j * 2, profile)
        for j in range(n_rows)
    ]

    # Sort within store, but we'll sort globally later
    transactions.sort(key=lambda x: x["Date"])

    all_transactions.extend(transactions)

# Sort ALL transactions by date (realistic timeline across all stores)
all_transactions.sort(key=lambda x: x["Date"])


# ────────────────────────────────────────────────
# Create single top-level dictionary
# ────────────────────────────────────────────────
output_data = {
    "startDate": "2024-01-01",
    "endDate": "2024-12-31",
    "transactions": all_transactions
}


# ────────────────────────────────────────────────
# Save as SINGLE dictionary (perfect for your Flask /kpi endpoint)
# ────────────────────────────────────────────────
cur_loc = os.getcwd()
with open("../../../retail_transactions_2024.json", "w", encoding="utf-8") as f:
    json.dump(output_data, f, indent=2, ensure_ascii=False)

print("Created retail_transactions_2024.json")
print(f"→ Top-level structure: dictionary")
print(f"→ Contains {len(all_transactions)} total transactions")
print(f"→ From {len(profiles)} simulated stores")
print(f"→ File saved at: {os.path.abspath('../../../retail_transactions_2024.json')}")
print("→ Ready to use directly in Postman / frontend (no outer array)")



"""
const fs = require('fs');
const path = require('path');

// ────────────────────────────────────────────────
// Configuration - Store Personalities
// ────────────────────────────────────────────────
const store_profiles = [
    { name_suffix: "Premium",   price_low: 1200, price_high: 3500, discount_prob_high: 0.15, avg_qty: 1.4 },
    { name_suffix: "Mid-Range", price_low: 600,  price_high: 2200, discount_prob_high: 0.30, avg_qty: 1.8 },
    { name_suffix: "Budget",    price_low: 300,  price_high: 1400, discount_prob_high: 0.50, avg_qty: 2.3 },
    { name_suffix: "Outlet",    price_low: 200,  price_high: 1000, discount_prob_high: 0.65, avg_qty: 2.7 },
    { name_suffix: "Trendy",    price_low: 900,  price_high: 2800, discount_prob_high: 0.25, avg_qty: 1.6 },
];

// Extend to 1000 stores
const profiles = Array.from({ length: 1000 }, (_, i) => store_profiles[i % store_profiles.length]);

const base_customers = Array.from({ length: 80 }, (_, i) => `C${(i + 1).toString().padStart(3, '0')}`);

function randomTransaction(day_offset, profile) {
    const baseDate = new Date(2024, 0, 1); // January 1, 2024
    const offset = day_offset + Math.floor(Math.random() * 151) - 30; // -30 to +120
    const txDate = new Date(baseDate);
    txDate.setDate(txDate.getDate() + offset);

    const seasonalFactor = txDate.getMonth() + 1 >= 11 ? 1.3 : 1.0;

    // Quantity
    const qtyOptions = [1, 2, 3, 4];
    const qtyWeights = [0.50, 0.28, 0.15, 0.07];
    let quantity = qtyOptions[randomWeightedIndex(qtyWeights)];
    quantity = Math.max(1, Math.floor(quantity * seasonalFactor * profile.avg_qty));

    // Selling Price
    const sellingPrice = parseFloat((Math.random() * (profile.price_high - profile.price_low) + profile.price_low).toFixed(2));

    // Discount
    const discountOptions = [0, 5, 10, 15, 20, 25, 30];
    const discountWeights = profile.discount_prob_high > 0.4 
        ? [0.40, 0.15, 0.12, 0.10, 0.10, 0.08, 0.05]
        : [0.55, 0.18, 0.12, 0.08, 0.05, 0.02, 0.00];
    
    const discount = discountOptions[randomWeightedIndex(discountWeights)];

    const costPrice = parseFloat((sellingPrice * (Math.random() * 0.25 + 0.50)).toFixed(2));

    const finalAmount = parseFloat((quantity * sellingPrice * (1 - discount / 100)).toFixed(2));

    return {
        Date: txDate.toISOString().split('T')[0],
        TransactionID: `T${Math.floor(Math.random() * 900000) + 100000}`,
        CustomerID: base_customers[Math.floor(Math.random() * base_customers.length)],
        Quantity: quantity,
        SellingPrice: sellingPrice,
        Discount: discount,
        CostPrice: costPrice,
        FinalAmount: finalAmount
    };
}

// Helper: Weighted random index
function randomWeightedIndex(weights) {
    const total = weights.reduce((a, b) => a + b, 0);
    let randomNum = Math.random() * total;
    for (let i = 0; i < weights.length; i++) {
        randomNum -= weights[i];
        if (randomNum <= 0) return i;
    }
    return weights.length - 1;
}

// ────────────────────────────────────────────────
// Generate All Transactions
// ────────────────────────────────────────────────
const all_transactions = [];

for (let i = 1; i <= 1000; i++) {
    const profile = profiles[i - 1];
    const n_rows = Math.floor(Math.random() * 13) + 6; // 6 to 18

    const start_day = (i - 1) * 35;

    const transactions = [];
    for (let j = 0; j < n_rows; j++) {
        transactions.push(randomTransaction(start_day + j * 2, profile));
    }

    // Sort transactions for this store by date
    transactions.sort((a, b) => a.Date.localeCompare(b.Date));
    all_transactions.push(...transactions);
}

// Sort all transactions globally by date
all_transactions.sort((a, b) => a.Date.localeCompare(b.Date));

// ────────────────────────────────────────────────
// Final Output Structure
// ────────────────────────────────────────────────
const output_data = {
    startDate: "2024-01-01",
    endDate: "2024-12-31",
    transactions: all_transactions
};

// ────────────────────────────────────────────────
// Save to JSON file
// ────────────────────────────────────────────────
const filePath = path.join(__dirname, 'retail_transactions_2024.json');

fs.writeFileSync(filePath, JSON.stringify(output_data, null, 2), 'utf-8');

console.log("✅ Successfully created retail_transactions_2024.json");
console.log(`→ Total transactions: ${all_transactions.length}`);
console.log(`→ Stores simulated: 1000`);
console.log(`→ Date range: 2024-01-01 to 2024-12-31`);
console.log(`→ File saved at: ${filePath}`);
"""