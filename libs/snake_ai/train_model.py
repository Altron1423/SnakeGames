from pathlib import Path

import joblib
from sklearn.metrics import confusion_matrix

from .dataset import ACTIONS, load
from .trainers import TRAINERS

# libs/snake_ai/train_model.py -> корень проекта
ROOT = Path(__file__).parents[2]


def main(recordings: list[str], model_name: str, trainer: str) -> None:
    if trainer not in TRAINERS:
        raise ValueError(f"нет обучателя {trainer}, доступны: {list(TRAINERS)}")

    X, y = load(recordings, ROOT / "recordings")
    print("кадров:", len(X))

    split = int(len(X) * 0.8)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    model = TRAINERS[trainer]()
    model.fit(X_train, y_train)

    print("train accuracy:", model.score(X_train, y_train))
    print("test accuracy:", model.score(X_test, y_test))
    print(confusion_matrix(y_test, model.predict(X_test), labels=[0, 1, 2]))

    models = ROOT / "models"
    models.mkdir(exist_ok=True)
    path = models / f"{model_name}.joblib"
    joblib.dump({"model": model, "actions": ACTIONS, "trainer": trainer}, path)
    print("сохранено:", path)