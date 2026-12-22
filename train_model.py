import os

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.model_selection import train_test_split

from app import BASE, CATEGORIES, MODEL_PATH

DATA_PATH = os.path.join(BASE, "data.csv")
demo = not os.path.exists(DATA_PATH)

if demo:
    print("ДЕМО: используются искусственные данные, это не результаты исследования!")
    rng = np.random.default_rng(42)
    profiles = [[50, 15, 10, 10, 10, 5], [20, 10, 10, 40, 15, 5], [20, 10, 45, 10, 10, 5]]
    X = np.vstack([rng.dirichlet(np.array(p) / 2, 30) * 100 for p in profiles])
else:
    data = pd.read_csv(DATA_PATH, encoding="utf-8-sig")[CATEGORIES].dropna()
    data = data[(data >= 0).all(axis=1) & data.sum(axis=1).between(99, 101)]
    X = data.to_numpy(dtype=float)

if len(X) < 30:
    raise SystemExit("Нужно минимум 30 корректных ответов (лучше 50+)")

X_train, X_test = train_test_split(X, test_size=0.2, random_state=42)
print(f"Обучающая выборка: {len(X_train)}, тестовая: {len(X_test)}")

results = {}
for k in range(2, 6):
    model = KMeans(n_clusters=k, n_init=10, random_state=42).fit(X_train)
    labels = model.predict(X_test)
    if 1 < len(set(labels)) < len(X_test):
        score = silhouette_score(X_test, labels)
    else:
        score = -1
    results[k] = (model, score)
    print(f"K={k}  inertia={model.inertia_:.1f}  silhouette={score:.3f}")

best = max(results, key=lambda k: results[k][1])
joblib.dump({"model": results[best][0], "demo": demo}, MODEL_PATH)
print(f"Сохранена модель с K={best}")