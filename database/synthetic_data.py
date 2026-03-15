"""
Synthetic Business Data Generator
Generates realistic business KPIs for demo presentations
"""
import uuid
import json
import random
from datetime import datetime, timedelta
from database.schema import get_connection, init_db

REGIONS = ["North America", "Europe", "APAC", "LATAM", "MEA"]
PRODUCTS = ["Enterprise Suite", "Pro Plan", "Starter", "Add-ons", "Services"]
QUARTERS = ["Q1 2023", "Q2 2023", "Q3 2023", "Q4 2023", "Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def generate_revenue_data():
    """Generate quarterly revenue by region"""
    data = []
    base = {r: random.randint(8_000_000, 25_000_000) for r in REGIONS}
    for q in QUARTERS:
        row = {"period": q}
        for r in REGIONS:
            growth = random.uniform(0.95, 1.18)
            base[r] = int(base[r] * growth)
            row[r] = base[r]
        data.append(row)
    return data

def generate_growth_data():
    """Generate YoY growth rates"""
    data = []
    for product in PRODUCTS:
        base_growth = random.uniform(8, 45)
        for q in QUARTERS[-4:]:
            data.append({
                "period": q,
                "product": product,
                "growth_pct": round(base_growth + random.uniform(-5, 8), 1)
            })
    return data

def generate_cost_data():
    """Generate cost breakdown"""
    categories = ["R&D", "Sales & Marketing", "G&A", "COGS", "Customer Success"]
    data = []
    for q in QUARTERS:
        total = random.randint(15_000_000, 40_000_000)
        weights = [0.28, 0.32, 0.12, 0.18, 0.10]
        row = {"period": q}
        for cat, w in zip(categories, weights):
            row[cat] = int(total * w * random.uniform(0.92, 1.08))
        data.append(row)
    return data

def generate_customer_metrics():
    """Generate customer acquisition and churn data"""
    data = []
    customers = 1200
    for q in QUARTERS:
        new_customers = random.randint(80, 250)
        churned = random.randint(10, 50)
        customers += new_customers - churned
        data.append({
            "period": q,
            "total_customers": customers,
            "new_customers": new_customers,
            "churned": churned,
            "net_revenue_retention": round(random.uniform(108, 128), 1),
            "churn_rate": round(churned / customers * 100, 2)
        })
    return data

def generate_product_mix():
    """Product revenue mix for pie charts"""
    data = []
    for product in PRODUCTS:
        data.append({
            "product": product,
            "revenue": random.randint(5_000_000, 35_000_000),
            "customers": random.randint(200, 2000)
        })
    return data

def generate_monthly_arr():
    """Monthly ARR trend"""
    arr = random.randint(40_000_000, 60_000_000)
    data = []
    for month in MONTHS:
        arr = int(arr * random.uniform(1.01, 1.06))
        data.append({
            "month": month,
            "arr": arr,
            "mrr": arr // 12
        })
    return data

def seed_synthetic_data():
    """Seed database with synthetic datasets"""
    conn = get_connection()
    try:
        cur = conn.cursor()

        datasets = [
            ("revenue_by_region", "Revenue", generate_revenue_data()),
            ("yoy_growth", "Growth", generate_growth_data()),
            ("cost_breakdown", "Costs", generate_cost_data()),
            ("customer_metrics", "Customers", generate_customer_metrics()),
            ("product_mix", "Products", generate_product_mix()),
            ("monthly_arr", "ARR", generate_monthly_arr()),
        ]

        for name, category, data in datasets:
            dataset_id = str(uuid.uuid4())
            cur.execute(
                "INSERT OR REPLACE INTO datasets (id, name, category, data_json) VALUES (?, ?, ?, ?)",
                (dataset_id, name, category, json.dumps(data))
            )

            # Seed metrics table for key lookups
            if name == "monthly_arr":
                for row in data:
                    cur.execute(
                        "INSERT OR IGNORE INTO metrics (id, dataset_id, metric_name, metric_value, period, dimension) VALUES (?, ?, ?, ?, ?, ?)",
                        (str(uuid.uuid4()), dataset_id, "ARR", row["arr"], row["month"], "Overall")
                    )

        # Seed dimensions
        dimensions = [
            ("regions", "geographic", REGIONS),
            ("products", "product", PRODUCTS),
            ("quarters", "time", QUARTERS),
        ]
        for name, dim_type, values in dimensions:
            cur.execute(
                "INSERT OR REPLACE INTO dimensions (id, name, dim_type, values_json) VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), name, dim_type, json.dumps(values))
            )

        conn.commit()
        print("Synthetic data seeded successfully.")
    finally:
        conn.close()

def get_dataset(name: str):
    """Retrieve a dataset by name"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT data_json FROM datasets WHERE name = ?", (name,))
    row = cur.fetchone()
    conn.close()
    if row:
        return json.loads(row["data_json"])
    return []

def get_kpi_summary():
    """Get high-level KPI summary for executive slides"""
    arr_data = get_dataset("monthly_arr")
    customer_data = get_dataset("customer_metrics")
    growth_data = get_dataset("yoy_growth")

    latest_arr = arr_data[-1]["arr"] if arr_data else 75_000_000
    latest_customers = customer_data[-1]["total_customers"] if customer_data else 2800
    avg_growth = sum(d["growth_pct"] for d in growth_data) / len(growth_data) if growth_data else 32.5
    latest_nrr = customer_data[-1]["net_revenue_retention"] if customer_data else 118.5

    return {
        "arr": latest_arr,
        "arr_formatted": f"${latest_arr / 1_000_000:.1f}M",
        "customers": latest_customers,
        "avg_growth_pct": round(avg_growth, 1),
        "nrr": latest_nrr,
        "gross_margin": round(random.uniform(68, 82), 1)
    }

if __name__ == "__main__":
    init_db()
    seed_synthetic_data()
    print("KPI Summary:", get_kpi_summary())
