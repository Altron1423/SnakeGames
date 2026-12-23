from pathlib import Path
from functools import lru_cache


@lru_cache(maxsize=None)
def load_bundle(name: str) -> dict:
    """Загружает models/<name>.joblib один раз и кэширует."""
    import joblib
    from .policies import MODELS_DIR
    return joblib.load(MODELS_DIR / f"{name}.joblib")

class ModelBot:
    """Загрузка и использование сохранённой модели: матрица 21x21 -> действие змейки."""

    def __init__(self, path: Path) -> None:
        import joblib

        bundle = joblib.load(path)
        self.model = bundle["model"]
        self.actions = bundle["actions"]

    def predict(self, matrix) -> str:
        flat = [cell for row in matrix for cell in row]
        index = int(self.model.predict([flat])[0])
        # return "left" # тестовая заглушка
        return self.actions[index]
