import csv
import os

from app import BASE, CATEGORIES

DATA_PATH = os.path.join(BASE, "data.csv")

while True:
    try:
        values = []
        for category in CATEGORIES:
            values.append(float(input(f"{category}, %: ")))
    except ValueError:
        print("Введите число")
        continue

    if min(values) >= 0 and 99 <= sum(values) <= 101:
        is_new = not os.path.exists(DATA_PATH)
        with open(DATA_PATH, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if is_new:
                writer.writerow(CATEGORIES)
            writer.writerow(values)
        print("Сохранено")
    else:
        print("Доли должны быть неотрицательными, а их сумма равна 100")

    if input("Ещё ответ? (да/нет): ").strip().lower() != "да":
        break