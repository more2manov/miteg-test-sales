"""Независимая сверка итогов daily_by_sku.csv с sales.csv (без импорта calc_daily)."""
import argparse
import csv
import sys
from decimal import Decimal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="sales.csv")
    parser.add_argument("--output", default="daily_by_sku.csv")
    args = parser.parse_args()

    # Эталон прямо из исходных данных: уникальные order_id и сумма delivered.
    ids = set()
    revenue = Decimal(0)
    with open(args.input, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            oid = row["order_id"].strip()
            if oid in ids:
                continue
            ids.add(oid)
            status = row["status"].strip().lower()
            if status == "delivered":
                revenue += Decimal(row["quantity"].strip()) * Decimal(row["price"].strip())

    # Суммы колонок результата.
    out_orders = 0
    out_revenue = Decimal(0)
    with open(args.output, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out_orders += int(row["orders"])
            out_revenue += Decimal(row["revenue"])

    print(f"sales.csv:        заказов {len(ids)}, выручка delivered {revenue}")
    print(f"daily_by_sku.csv: заказов {out_orders}, выручка {out_revenue}")
    if len(ids) == out_orders and revenue == out_revenue:
        print("OK")
        return 0
    print(f"РАСХОЖДЕНИЕ: orders {out_orders - len(ids):+d}, revenue {out_revenue - revenue:+}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
