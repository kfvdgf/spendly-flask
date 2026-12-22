import os
import sqlite3
from contextlib import closing
from datetime import date

import joblib
from flask import Flask, render_template, request, redirect, abort

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "spendly.db")
MODEL_PATH = os.path.join(BASE, "model.joblib")
CATEGORIES = ["Питание", "Транспорт", "Образование", "Развлечения", "Покупки", "Прочее"]

app = Flask(__name__, template_folder=os.path.join(BASE, "templates"))


def query(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as con:
        con.row_factory = sqlite3.Row
        with con:
            return con.execute(sql, params).fetchall()


query("""CREATE TABLE IF NOT EXISTS expenses(
    id INTEGER PRIMARY KEY, title TEXT, amount REAL,
    category TEXT, day TEXT, note TEXT)""")


def totals_by_category(rows):
    totals = {c: 0 for c in CATEGORIES}
    for row in rows:
        totals[row["category"]] += row["amount"]
    return totals


def read_form():
    form = request.form
    title = form.get("title", "").strip()
    try:
        amount = float(form.get("amount", "").replace(",", "."))
        day = date.fromisoformat(form.get("day", "")).isoformat()
    except ValueError:
        return None, "Проверьте сумму и дату"
    if not title:
        return None, "Введите название покупки"
    elif not 0 < amount <= 100_000_000:
        return None, "Сумма должна быть больше нуля и не больше 100 млн"
    elif form.get("category") not in CATEGORIES:
        return None, "Выберите категорию"
    return (title, amount, form["category"], day, form.get("note", "").strip()), None


@app.route("/", methods=["GET", "POST"])
@app.route("/edit/<int:item_id>", methods=["GET", "POST"])
def index(item_id=None):
    item = None
    error = None
    if item_id is not None:
        found = query("SELECT * FROM expenses WHERE id=?", (item_id,))
        if not found:
            abort(404)
        item = found[0]

    if request.method == "POST":
        data, error = read_form()
        if not error:
            if item_id is None:
                query("INSERT INTO expenses(title,amount,category,day,note) VALUES(?,?,?,?,?)", data)
            else:
                query("UPDATE expenses SET title=?,amount=?,category=?,day=?,note=? WHERE id=?",
                      (*data, item_id))
            return redirect("/")

    month = request.args.get("month", "")
    rows = query("SELECT * FROM expenses WHERE day LIKE ? ORDER BY day DESC, id DESC",
                 (month + "%",))
    totals = totals_by_category(rows)
    total = sum(totals.values())
    top = max(totals, key=totals.get) if total else "нет данных"

    months = {}
    for row in query("SELECT * FROM expenses ORDER BY day"):
        key = row["day"][:7]
        months[key] = months.get(key, 0) + row["amount"]

    values = request.form if request.method == "POST" else (item or {})
    return render_template("index.html", rows=rows, totals=totals, total=total, top=top,
                           months=months, month=month, item_id=item_id, values=values,
                           error=error, categories=CATEGORIES, today=date.today().isoformat())


@app.post("/delete/<int:item_id>")
def delete(item_id):
    query("DELETE FROM expenses WHERE id=?", (item_id,))
    return redirect("/")


@app.route("/analysis")
def analysis():
    totals = totals_by_category(query("SELECT * FROM expenses"))
    total = sum(totals.values())
    if not total:
        return render_template("analysis.html", message="Сначала добавьте расходы.")
    if not os.path.exists(MODEL_PATH):
        return render_template("analysis.html", message="Сначала запустите python train_model.py")

    bundle = joblib.load(MODEL_PATH)
    shares = [totals[c] / total * 100 for c in CATEGORIES]
    cluster = int(bundle["model"].predict([shares])[0])
    center = bundle["model"].cluster_centers_[cluster]
    return render_template("analysis.html", message=None, demo=bundle["demo"],
                           cluster=cluster + 1, leader=CATEGORIES[int(center.argmax())],
                           rows=list(zip(CATEGORIES, shares, center)))


if __name__ == "__main__":
    app.run()