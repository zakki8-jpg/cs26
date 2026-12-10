"""Fill a database with realistic sample data (handy for screenshots / demos).

Usage:  python tools/load_demo_data.py [--db path]   (default: cleanstock.db)
Everything is added through the normal service layer, so the data is
consistent: history rows, purchases and quantities all agree.
Running it twice does nothing the second time.
"""
import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import DEFAULT_DB_PATH, DatabaseManager  # noqa: E402
from app.services import ServiceHub                              # noqa: E402


def load(db_path) -> str:
    db = DatabaseManager(db_path)
    s = ServiceHub(db)
    if s.inventory.list_all() or s.suppliers.list_all():
        db.close()
        return "Database already contains data - nothing added."
    cat = {r["category_name"]: r["category_id"] for r in s.categories.list_all()}
    sup = {
        "CleanPro Trading": s.suppliers.create("CleanPro Trading", "0917 123 4567", "sales@cleanpro.ph", "Davao City"),
        "Bubble Wholesale": s.suppliers.create("Bubble Wholesale", "0922 555 0148", "orders@bubblewholesale.ph", "Tagum City"),
        "PackIt Supplies": s.suppliers.create("PackIt Supplies", "(082) 221 4567", "hello@packit.ph", "Digos City"),
    }
    items = {
        "Liquid Detergent 5L": s.inventory.create("Liquid Detergent 5L", cat["Laundry Detergent"], "bottle", 24, 8, 385),
        "Powder Detergent 1kg": s.inventory.create("Powder Detergent 1kg", cat["Laundry Detergent"], "pack", 40, 15, 72.5),
        "Fabric Conditioner 3.8L": s.inventory.create("Fabric Conditioner 3.8L", cat["Fabric Care"], "gallon", 6, 6, 310),
        "Bleach 1L": s.inventory.create("Bleach 1L", cat["Cleaning Supplies"], "bottle", 4, 10, 58),
        "Stain Remover Spray": s.inventory.create("Stain Remover Spray", cat["Cleaning Supplies"], "bottle", 0, 5, 145),
        "Plastic Laundry Bags": s.inventory.create("Plastic Laundry Bags", cat["Packaging"], "pack", 30, 10, 95),
        "Folding Cartons": s.inventory.create("Folding Cartons", cat["Packaging"], "pcs", 120, 50, 12),
    }
    today = date.today()
    s.stock.record_stock_in(sup["CleanPro Trading"], items["Liquid Detergent 5L"], 12, 390, today - timedelta(days=6), "Weekly delivery")
    s.stock.record_stock_in(sup["Bubble Wholesale"], items["Powder Detergent 1kg"], 20, 70, today - timedelta(days=5), "Bulk order")
    s.stock.record_stock_in(sup["PackIt Supplies"], items["Plastic Laundry Bags"], 15, 92, today - timedelta(days=3))
    s.stock.record_stock_in(sup["CleanPro Trading"], items["Bleach 1L"], 6, 60, today - timedelta(days=2), "Restock")
    s.stock.record_stock_out(items["Liquid Detergent 5L"], 4, "Washing / laundry operations", today - timedelta(days=4))
    s.stock.record_stock_out(items["Powder Detergent 1kg"], 8, "Washing / laundry operations", today - timedelta(days=3), "Heavy week")
    s.stock.record_stock_out(items["Bleach 1L"], 7, "Cleaning and sanitising", today - timedelta(days=1))
    s.stock.record_stock_out(items["Fabric Conditioner 3.8L"], 2, "Washing / laundry operations", today)
    db.close()
    return "Demo data loaded."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    print(load(parser.parse_args().db))
