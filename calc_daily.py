"""Дневные продажи по артикулам: sales.csv -> daily_by_sku.csv."""
import argparse
import csv
from collections import defaultdict

FIELDS = ("order_date", "sku", "quantity", "price", "status")
KNOWN_STATUSES = ("delivered", "cancelled")


def normalize_status(raw):
    """strip + lower, 'canceled' -> 'cancelled'."""
    status = (raw or "").strip().lower()
    return "cancelled" if status == "canceled" else status


def parse_number(raw):
    """Число из строки или None, если пусто/не число."""
    try:
        return float((raw or "").strip())
    except ValueError:
        return None


def read_orders(path, stats):
    """Читает файл, пропускает дубли по order_id, возвращает список уникальных строк."""
    seen = {}
    orders = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            stats["rows"] += 1
            order_id = (row["order_id"] or "").strip()
            if order_id in seen:
                stats["duplicates"] += 1
                if any(seen[order_id][k] != row[k] for k in FIELDS):
                    print(f"Предупреждение: order_id {order_id} повторяется "
                          f"с другими полями (оставлена первая строка)")
                continue
            seen[order_id] = row
            orders.append(row)
    return orders


def aggregate(orders, stats):
    """Считает orders и revenue по паре (sku, order_date)."""
    day_orders = defaultdict(int)
    day_revenue = defaultdict(int)
    unknown_statuses = 0

    for row in orders:
        key = (row["sku"].strip(), row["order_date"].strip())
        day_orders[key] += 1

        raw_status = row["status"]
        status = normalize_status(raw_status)
        if status != raw_status:
            stats["normalized"] += 1

        if status == "delivered":
            quantity = parse_number(row["quantity"])
            price = parse_number(row["price"])
            if quantity is None or price is None:
                print(f"Предупреждение: order_id {row['order_id']} delivered, "
                      f"но quantity/price пустой или нечисловой - в revenue не идёт")
            else:
                day_revenue[key] += round(quantity * price)
        elif status not in KNOWN_STATUSES:
            unknown_statuses += 1

    if unknown_statuses:
        print(f"Предупреждение: заказов с неизвестным статусом: {unknown_statuses} "
              f"(учтены в orders, не в revenue)")
    return day_orders, day_revenue


def write_result(path, day_orders, day_revenue):
    """Пишет результат, отсортированный по sku, затем по order_date."""
    keys = sorted(day_orders)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["sku", "order_date", "orders", "revenue"])
        for key in keys:
            writer.writerow([key[0], key[1], day_orders[key], day_revenue[key]])
    return len(keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="sales.csv")
    parser.add_argument("--output", default="daily_by_sku.csv")
    args = parser.parse_args()

    stats = {"rows": 0, "duplicates": 0, "normalized": 0}
    orders = read_orders(args.input, stats)
    day_orders, day_revenue = aggregate(orders, stats)
    written = write_result(args.output, day_orders, day_revenue)

    print("--- Сводка ---")
    print(f"Строк прочитано: {stats['rows']}")
    print(f"Дублей пропущено: {stats['duplicates']}")
    print(f"Статусов нормализовано: {stats['normalized']}")
    print(f"Строк записано: {written}")
    print(f"Итого orders: {sum(day_orders.values())}")
    print(f"Итого revenue: {sum(day_revenue.values())}")


if __name__ == "__main__":
    main()
