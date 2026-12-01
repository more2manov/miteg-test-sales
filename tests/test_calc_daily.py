"""Тесты calc_daily на небольшом CSV с граничными случаями."""
import csv
import os
import sys
import tempfile
import unittest
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import calc_daily  # noqa: E402

# 8 строк: дубль order_id 1, статусы "DELIVERED", "delivered ", "canceled",
# пустой quantity у отменённого заказа (id 3), два sku, два дня.
SAMPLE = """order_id,order_date,sku,quantity,price,status
1,2026-01-01,A,2,100,DELIVERED
2,2026-01-01,A,1,100,delivered 
3,2026-01-01,A,,100,canceled
1,2026-01-01,A,2,100,DELIVERED
4,2026-01-01,B,3,50,delivered
5,2026-01-02,A,1,100,Cancelled
6,2026-01-02,B,2,50,delivered
7,2026-01-02,B,1,50,CANCELLED
"""

# Ожидания посчитаны вручную по SAMPLE (дубль строки 1 не считается):
#  A 01-01: заказы 1, 2, 3 -> orders 3; delivered 1 (2*100=200) и 2 (1*100=100),
#           id 3 отменён -> revenue 300
#  A 01-02: заказ 5 (отменён) -> orders 1, revenue 0
#  B 01-01: заказ 4 -> orders 1; revenue 3*50 = 150
#  B 01-02: заказы 6 (delivered 2*50=100) и 7 (отменён) -> orders 2, revenue 100
EXPECTED = [
    ["A", "2026-01-01", "3", "300"],
    ["A", "2026-01-02", "1", "0"],
    ["B", "2026-01-01", "1", "150"],
    ["B", "2026-01-02", "2", "100"],
]


def run_calc(text):
    """Прогоняет текст CSV через расчёт, возвращает (строки результата, stats)."""
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "sales.csv")
        dst = os.path.join(tmp, "out.csv")
        with open(src, "w", newline="", encoding="utf-8") as f:
            f.write(text)
        stats = {"rows": 0, "duplicates": 0, "normalized": 0}
        orders = calc_daily.read_orders(src, stats)
        day_orders, day_revenue = calc_daily.aggregate(orders, stats)
        calc_daily.write_result(dst, day_orders, day_revenue)
        with open(dst, newline="", encoding="utf-8") as f:
            return list(csv.reader(f)), stats


class CalcDailyTest(unittest.TestCase):
    def test_orders_and_revenue(self):
        rows, _ = run_calc(SAMPLE)
        self.assertEqual(rows[0], ["sku", "order_date", "orders", "revenue"])
        self.assertEqual(rows[1:], EXPECTED)

    def test_duplicate_skipped(self):
        _, stats = run_calc(SAMPLE)
        self.assertEqual(stats["rows"], 8)
        self.assertEqual(stats["duplicates"], 1)

    def test_sorted_by_sku_then_date(self):
        # Строки намеренно в обратном порядке: B раньше A, поздняя дата раньше ранней.
        text = ("order_id,order_date,sku,quantity,price,status\n"
                "1,2026-01-02,B,1,10,delivered\n"
                "2,2026-01-01,B,1,10,delivered\n"
                "3,2026-01-02,A,1,10,delivered\n"
                "4,2026-01-01,A,1,10,delivered\n")
        rows, _ = run_calc(text)
        keys = [(r[0], r[1]) for r in rows[1:]]
        self.assertEqual(keys, [("A", "2026-01-01"), ("A", "2026-01-02"),
                                ("B", "2026-01-01"), ("B", "2026-01-02")])


if __name__ == "__main__":
    unittest.main()
