"""Шесть районов, по 250 квартир каждого типа. Цены округляются до 500 ₽.
Для 9% и 6% предложений в среднем вводятся множители 1.32 и 0.8 соответственно.
"""
import csv, random
from pathlib import Path
folder = Path(__file__).resolve().parents[1] / 'data'
folder.mkdir(exist_ok=True)
random.seed(42)
r = random.randint
pick = random.choice
rows = []
for d, base in zip('Центральный Набережный Северный Южный Западный Восточный'.split(), [42000, 37000, 31000, 27000, 33000, 29000]):
    for rooms in range(4):
        for i in range(250):
            a = r(*[(21, 34), (31, 49), (45, 72), (63, 98)][rooms])
            n = pick([5, 9, 12, 16, 20, 25])
            f = r(1, n)
            m = r(3, 30)
            q = random.choices(range(3), [25, 55, 20])[0]
            furniture = int(random.random() < 0.82)
            balcony = int(random.random() < 0.66)
            cost = base * (a / 40) ** 0.7 * (1 + 0.035 * (rooms - 1)) * (1 + 0.009 * (15 - m)) * [0.88, 1, 1.17][q] * (0.91 + 0.09 * furniture) * (1 + 0.03 * balcony) * (0.94 if f == 1 else 0.98 if f == n else 1)
            price = round(cost * random.gauss(1, 0.055) * random.choices([1, 1.32, 0.8], [85, 9, 6])[0] / 500) * 500
            rows.append([d, rooms, a, f, n, m, ['простой', 'стандартный', 'улучшенный'][q], furniture, balcony, price])
random.shuffle(rows)
with open(folder / 'rent.csv', 'w', encoding='utf-8-sig', newline='') as file:
    w = csv.writer(file)
    w.writerow('id district rooms area_m2 floor floors_total metro_min renovation furnished balcony rent_rub'.split())
    for i, x in enumerate(rows, 1):
        assert 1 <= x[3] <= x[4] and x[-1] > 0
        w.writerow([i, *x])
