from pathlib import Path
import joblib

# файл лежит в psevdo_bots/compiled -> поднимаемся на два уровня до корня проекта
ROOT = Path(__file__).parents[2]
MODEL_PATH = ROOT / "models" / "tree_left.joblib"

_bundle = joblib.load(MODEL_PATH)
_model = _bundle["model"]
_actions = _bundle["actions"]


def run(snake, map):
    # 1. Берём то же поле 21x21, на котором училась модель
    matrix = map.get_matrix_map()
    flat = [cell for row in matrix for cell in row]

    # 2. Спрашиваем модель, какой класс действия
    index = int(_model.predict([flat])[0])
    action = _actions[index]

    # 3. Переводим ответ в команду змейки:
    #    up = ехать прямо (ничего не делаем), right/left = поворот
    if action == "right":
        snake.Right()
    elif action == "left":
        snake.Left()