from pathlib import Path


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