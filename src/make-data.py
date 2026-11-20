"""Kestrine's numbers, made up but consistent: monthly sales by channel, online orders, and costs.

    python3 src/make-data.py        (writes data/*.csv; the seed is fixed, so the files never change)

The story the numbers tell, for whoever writes a task on them:
- Revenue grows about 18% a year, mostly from the Airport café (opened June 2025) and the subscription.
- Wholesale falls about 35% from April 2026, when the largest account (a hotel group) left.
- Green coffee rose from $4.10 a pound (Jan 2024) to a $6.45 peak (Feb 2025) and eased to about $5.70; bag prices went
  up $2 on 1 March 2025, so gross margin dips through early 2025 and partly recovers.
- Cafés are slow in January and February and busiest October to December; online peaks in December.
"""
import csv
import math
import os
import random

R = random.Random(20261118)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data")
os.makedirs(OUT, exist_ok=True)

MONTHS = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)][: 12 + 12 + 10]  # Jan 2024 to Oct 2026
COFFEES = {  # name: price from March 2025 (two dollars less before), share of bags sold
    "Hover House Blend": (17, 0.30), "First Light": (21, 0.15), "Dive": (18, 0.14),
    "Field Notes": (23, 0.10), "Night Shift Decaf": (19, 0.09), "Ridgeline Espresso": (18, 0.22),
}
SEASON_CAFE = [0.86, 0.88, 0.97, 1.0, 1.02, 1.04, 1.03, 1.02, 1.01, 1.06, 1.08, 1.12]
SEASON_ONLINE = [0.85, 0.82, 0.9, 0.92, 0.95, 0.9, 0.88, 0.9, 0.95, 1.02, 1.25, 1.85]


# Online orders: one-off shop orders and subscription deliveries. Every month's orders add up to that month's
# "Online shop" and "Subscription" rows in sales-monthly.csv; orders-online.csv keeps January 2025 to October 2026.
STATES = [("TN", 24), ("GA", 14), ("NC", 8), ("AL", 7), ("TX", 6), ("FL", 6), ("NY", 5), ("CA", 5), ("VA", 4), ("OH", 4), ("IL", 3), ("KY", 4), ("SC", 4), ("CO", 3), ("WA", 3)]
state_pool = [s for s, n in STATES for _ in range(n)]
names = list(COFFEES)
weights = [COFFEES[n][1] for n in names]
orders = []
oid = [100000]
customers = {}
subscribers = []
next_customer = [5000]


def new_customer(state=None):
    next_customer[0] += 1
    cid = f"C{next_customer[0]}"
    customers[cid] = state or R.choice(state_pool)
    return cid


def shop(i, month, online_bags, sub_bags, cost_per_bag):
    """Make this month's orders; return the two channel rows (channel, bags, revenue, cost of goods)."""
    global subscribers
    m = int(month[5:]) - 1
    days = 31 if m in (0, 2, 4, 6, 7, 9, 11) else 30 if m != 1 else 28
    keep = month >= "2025-01"
    made = []
    # Subscribers: each gets a bag every 2 or 4 weeks; about 4% cancel each month; new ones join until the month's
    # deliveries reach its target.
    subscribers = [x for x in subscribers if R.random() > 0.04]
    def deliveries():
        return sum(len(range(x["next"], days + 1, x["every"])) for x in subscribers)
    while deliveries() < sub_bags:
        subscribers.append({"id": new_customer(), "every": R.choice([14, 28, 28]), "coffee": R.choices(names, weights)[0], "next": R.randint(1, days), "grind": R.choice(["whole bean", "whole bean", "ground"])})
    sub_rev = sub_n = 0
    for x in subscribers:
        day = x["next"]
        while day <= days:
            oid[0] += 1
            price = COFFEES[x["coffee"]][0] - (0 if price_up(i) else 2)
            total = round(price * 0.9, 2)
            sub_rev += total
            sub_n += 1
            if keep:
                orders.append((f"K{oid[0]}", f"{month}-{day:02d}", x["id"], customers[x["id"]], x["coffee"], x["grind"], 1, price, "SUB10", total, "yes", "no"))
            day += x["every"]
        x["next"] = day - days
    shop_rev = shop_n = 0
    while shop_n < online_bags:
        oid[0] += 1
        returning = bool(customers) and R.random() < 0.38
        cid = R.choice(list(customers)) if returning else new_customer()
        coffee = R.choices(names, weights)[0]
        bags = R.choices([1, 2, 3, 4], [55, 30, 10, 5])[0]
        price = COFFEES[coffee][0] - (0 if price_up(i) else 2)
        code = "HOLIDAY15" if m == 11 and R.random() < 0.4 else ("WELCOME10" if not returning and R.random() < 0.3 else "")
        total = round(price * bags * {"HOLIDAY15": 0.85, "WELCOME10": 0.9, "": 1}[code], 2)
        shop_rev += total
        shop_n += bags
        if keep:
            orders.append((f"K{oid[0]}", f"{month}-{R.randint(1, days):02d}", cid, customers[cid], coffee, R.choice(["whole bean", "ground"]), bags, price, code, total, "no", "no" if returning else "yes"))
    return [("Online shop", shop_n, shop_rev, shop_n * (cost_per_bag + 4.3)), ("Subscription", sub_n, sub_rev, sub_n * (cost_per_bag + 3.8))]


def green_price(i):
    """Dollars a pound of green coffee in month i (0 = Jan 2024)."""
    if i <= 13:
        return 4.10 + (6.45 - 4.10) * (i / 13) ** 1.3
    return 6.45 - (6.45 - 5.70) * min(1, (i - 13) / 12)


def price_up(i):
    return i >= 14  # March 2025


def noise(spread=0.04):
    return 1 + R.uniform(-spread, spread)


rows = []
for i, month in enumerate(MONTHS):
    m = int(month[5:]) - 1
    growth = 1.0 + 0.012 * i
    cafes = {"Downtown café": 92000, "North Shore café": 68000}
    if i >= 17:  # Airport from June 2025, ramping over four months
        cafes["Airport café"] = 112000 * min(1, 0.45 + 0.14 * (i - 17))
    for name, base in cafes.items():
        rev = base * SEASON_CAFE[m] * (growth if name != "Airport café" else 1 + 0.006 * (i - 17)) * noise()
        drinks = rev / (5.10 + (0.35 if price_up(i) else 0))
        rows.append((month, name, round(drinks), "drinks", round(rev), round(rev * (0.29 + 0.03 * (green_price(i) - 4.1) / 2.35))))
    bag_cost = lambda: 0.75 * 0.34 / 0.84 * 2.2046 * green_price(i) + 0.92 + 0.004 * i  # 12 oz roasted, 16% roast loss
    avg_bag = sum(p * s for p, s in COFFEES.values()) - (0 if price_up(i) else 2)
    online_bags = 1000 * SEASON_ONLINE[m] * (1 + 0.004 * i) * noise()
    sub_bags = 420 * 1.045 ** i * noise(0.02)
    wholesale_kg = 2050 * (0.65 if i >= 27 else 1) * (1 + 0.003 * i) * noise()
    for channel, bags, rev, cost in shop(i, month, online_bags, sub_bags, bag_cost()):
        rows.append((month, channel, bags, "bags", round(rev), round(cost)))
    rows.append((month, "Wholesale", round(wholesale_kg), "kg", round(wholesale_kg * 21.5), round(wholesale_kg * (1.19 * 2.2046 * green_price(i) + 2.4))))

with open(os.path.join(OUT, "sales-monthly.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["month", "channel", "units", "unit", "revenue_usd", "cost_of_goods_usd"])
    w.writerows(rows)

costs = []
for i, month in enumerate(MONTHS):
    roasted = sum(r[2] * 0.34 for r in rows if r[0] == month and r[3] == "bags") + sum(r[2] for r in rows if r[0] == month and r[3] == "kg")
    roasted += sum(r[2] for r in rows if r[0] == month and r[3] == "drinks") * 0.018
    sites = 2 + (1 if i >= 17 else 0)
    costs.append((month, round(green_price(i), 2), round(roasted), round(15.5 + R.uniform(-0.6, 0.6), 1), round(0.92 + 0.004 * i, 3),
                  round(sites * 1180 * noise(0.03) + 1400), round(17.5 + 0.045 * i, 2), 8200 + (5400 if i >= 17 else 0) + 6500, round(9000 * noise(0.15))))
with open(os.path.join(OUT, "costs-monthly.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["month", "green_coffee_usd_per_lb", "coffee_roasted_kg", "roast_loss_pct", "bag_and_label_usd_each", "staff_hours", "avg_hourly_wage_usd", "rent_usd", "marketing_usd"])
    w.writerows(costs)

orders.sort(key=lambda o: (o[1], o[0]))
with open(os.path.join(OUT, "orders-online.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["order_id", "date", "customer_id", "state", "coffee", "grind", "bags", "unit_price_usd", "discount_code", "total_usd", "subscription", "first_order"])
    w.writerows(orders)

print(f"{len(rows)} sales rows, {len(costs)} cost rows, {len(orders)} orders")
