from pathlib import Path
from typing import Callable

from ..file_works.compilator import load_function
from libs.math import Vector2, Position2, Size2
from .. import MapBlock, MapPlate, PLATE_SIZE
from ..Loger import loger
from ..Settings import SETTINGS
from ..snake_ai import DatasetRecorder # вторженец для бота
from ..snake_ai.model_bot import ModelBot
from ..snake_ai.policies import compiled_path, model_path
from .entitys import ClientPlayer

SV = 21
CONSTANTS = {
    "Void": 00,
    "Wall": 10,

    "SelfHead": 11,
    "SelfSegment": 12,
    "Other": 13,
    "OtherSegment": 14,
    "Snake": 15,


    "Fruit": 20,
    "Fruit1": 21,
    "Fruit2": 22,
    "Fruit3": 23,
    "Fruit4": 24,
    "Fruit5": 25,
}
SEE_PIPELINE = [
    10,              # стена
    11, 12, 13, 14,  # своя/чужая голова и сегменты
    15,              # любая часть змеи (Snake)
    21, 22,          # особые типы фруктов, если появятся
    20,              # фрукт (любой ClientFruit)
    0,               # пустота
]

CONSTANTS_TRANSLATE ={

    "Пусто": 00,
    "Стена": 10,

    "СвояГолова": 11,
    "СвоёТело": 12,
    "ЧужаяГолова": 13,
    "ЧужоеТело": 14,
    "Змея": 15,

    "Фрукт": 20,
    "Фрукт1": 21,
    "Фрукт2": 22,
    "Фрукт3": 23,
    "Фрукт4": 24,
    "Фрукт5": 25,
}

FULL_CONSTANTS = {}
for key, value in CONSTANTS.items():
    FULL_CONSTANTS[key] = value


for key, value in CONSTANTS_TRANSLATE.items():
    FULL_CONSTANTS[key] = value


CONSTANTS_VALUES = list(CONSTANTS.values())

class PositionData:
    plate: MapPlate
    height: int
    _available: bool

    def __init__(self, plate: MapPlate, height: int):
        self.plate = plate
        self.height = height
        self._available = True


    def not_available(self):
        self._available = False

    def __eq__(self, other: int) -> bool:
        if not self._available:
            return other == CONSTANTS["Wall"]

        if other not in CONSTANTS_VALUES:
            return False

        if other == CONSTANTS["Void"]:
            return self.plate.name == "test_plate1" or self.plate.name == "test_spawn"
        elif other == CONSTANTS["Wall"]:
            return self.plate.name == "test_plate2"
        elif other // 10 % 10 == 1:
            en = other % 10
            for entity in self.plate.entities: # перебирает все энтити на клетке plate позишндаты.
                # Определение по телу свой - чужой
                match en:
                    case 1:
                        return entity.entity_type == "ClientEnemy"  and entity.is_own ==True        # Своё тело
                    case 2:
                        return entity.entity_type == "ClientSnakeSegment" and entity.is_own == True   # Своё тело
                    case 3:
                        return entity.entity_type == "ClientEnemy" and entity.is_own == False          # Другое тело
                    case 4:
                        return entity.entity_type == "ClientSnakeSegment" and entity.is_own == False   # Другое тело
                    case 5:
                        return entity.entity_type == "ClientEnemy" or entity.entity_type == "ClientSnakeSegment"
                return True
            return False
        elif other // 10 % 10 == 2:
            fr = other % 10
            for entity in self.plate.entities:
                # Проверить тип фрукта по коду.
                if entity.entity_type == "ClientFruit":
                    match fr:
                        case 1:
                            return entity.bonus_type == "growth"
                        case 2:
                            return entity.bonus_type == "fruits"
                        case 0:
                            return True
            return False
        return False

    def __str__(self) -> str:
        return f"<DataOf_{self.plate.name}>"


class Snake:
    player: ClientPlayer
    action: str
    rd: dict = {
        'r': 1,
        'l': 3,
        'd': 2,
        'u': 0,
    }
    rotate_transformation: list = [
        lambda x, y: (x, -y),
        lambda x, y: (y, x),
        lambda x, y: (-x, y),
        lambda x, y: (-y, -x),
    ]
    rotate_int: int

    def __init__(self, player: ClientPlayer) -> None:
        self.player = player
        self.action = "up"
        self.rotate_int = 2

    def Right(self):
        self.action = "right"

    def Left(self):
        self.action = "left"

    def apply(self):
        if self.action == "right":
            rotate = (1, 0)
        elif self.action == "left":
            rotate = (-1, 0)
        else:
            rotate = (0, 1)
        self.action = "up"
        rotate = Vector2(self.rotate_func(*rotate))
        self.player.orientation = rotate

    @property
    def rotate(self) -> int:
        return self.rd[self.player.direction_view[0]]

    @property
    def rotate_func(self) -> Callable[[int, int], tuple[int, int]]:
        return self.rotate_transformation[self.rotate]


class Map:
    snake: Snake
    map_block: MapBlock
    caching_positions: dict[tuple[int, int], PositionData]
    caching_plate_position: Position2 | None
    size_vision: Size2
    shift_vision: Position2
    not_available: PositionData

    def __init__(self, snake: Snake) -> None:
        self.snake = snake
        self.caching_positions = {}
        self.size_vision = Size2(SV, SV)
        self.shift_vision = Position2()
        self.shift_vision.set(self.size_vision // 2)
        self.shift_vision *= -1

        self.not_available = PositionData(None, None)
        self.not_available.not_available()

    def position_data(self, x, y):
        data = self.caching_positions.get((x, y))
        if data is not None:
            return data
        p = Position2(
            self.rotate(x, y)
        )
        p += self.plate_position
        try:
            pos, plate, height = self.map_block.get_info_positon(abs_plate_position=p)
            pd = PositionData(plate, height)
            self.caching_positions[(x, y)] = pd
            return pd
        except ValueError:
            return self.not_available


    def get_matrix_map(self):
        matrix = [
            [None] * self.size_vision.x
            for _ in range(self.size_vision.z)
        ]
        for pos in self.size_vision:
            data = self.position_data(*(self.shift_vision + pos).tuple)
            matrix[pos.z][pos.x] = self._data_position_in_int(data)

        return matrix

    def PosInfo(self, x, y):
        if abs(x) <= SV // 2 and abs(y) <= SV // 2:
            return self.position_data(x, y)
        return self.not_available

    def clear(self):
        self.caching_positions = {}
        self.caching_plate_position = None

    def _data_position_in_int(self, data_position: PositionData) -> int:
        for i in SEE_PIPELINE:
            if data_position == i:
                return i

    @property
    def plate_position(self) -> Position2:
        if self.caching_plate_position is None:
            self.caching_plate_position = self.position // PLATE_SIZE
        return self.caching_plate_position

    @property
    def rotate(self) -> Callable[[int, int], tuple[int, int]]:
        return self.snake.rotate_func

    @property
    def position(self) -> Position2:
        return self.snake.player.position


class AIWorker:
    snake: Snake
    map: Map
    functions: dict[str, Callable]
    dataset_recorder: DatasetRecorder | None
    model_bot: ModelBot | None
    model_bot_name: str | None

    def __init__(self, player: ClientPlayer):
        self.snake = Snake(player)
        self.map = Map(self.snake)
        self.functions = {}
        self.dataset_recorder = None
        self.model_bot = None
        self.model_bot_name = None

    def warmup(self):
        """Заранее компилирует бота и грузит модель, пока игра на паузе. Без него был пролаг на 2с при 1ом снятии с паузы"""
        self.map.clear()
        self.map.get_matrix_map()
        if SETTINGS["bot"].startswith("model:"):
            self._get_model_bot()
            return
        self._get_function()(self.snake, self.map)
        self.snake.action = "up"

    def run(self):
        self.map.clear()
        matr = self.map.get_matrix_map()
        # matr = []
        # for line in matr[::-1]:
        #     print(str(line).replace(" 0", "  0").replace("[0", "[ 0"))
        # print("="*20)
        if SETTINGS["bot"].startswith("model:"): # смотрим режим, идём по пути МЛ бота или псевдокод бота
            self.snake.action = self._get_model_bot().predict(matr)
        else:
            self._get_function()(self.snake, self.map)

        action = self.snake.action

        if SETTINGS["dataset_logging"]:
            if self.dataset_recorder is None:
                self.dataset_recorder = DatasetRecorder(Path.cwd() / "recordings")
            self.dataset_recorder.record(matr, action)

        self.snake.apply()

    def close(self):
        """Закрываем файл записи датасета, если он был открыт."""
        if self.dataset_recorder is not None:
            self.dataset_recorder.close()
            self.dataset_recorder = None

    def _get_function(self) -> Callable:
        name = SETTINGS["bot"].split(":", 1)[1]
        if name not in self.functions:
            path = compiled_path(name)
            if not path.is_file():
                loger.error(f"Бот не найден: {path}. Нажми «Скомпилировать» в настройках")
                self.functions[name] = self._no_action
            else:
                try:
                    self.functions[name] = load_function(path)
                except Exception as error:
                    loger.error(f"Не удалось загрузить бота {name}: {error}")
                    self.functions[name] = self._no_action
        return self.functions[name]

    def reset_functions(self):
        self.functions.clear()

    @staticmethod
    def _no_action(snake, map):
        """Заглушка, если бот не найден или не загрузился: змейка едет прямо."""
        pass

    def _get_model_bot(self) -> ModelBot:
        name = SETTINGS["bot"].split(":", 1)[1]
        if self.model_bot is None or self.model_bot_name != name:
            self.model_bot = ModelBot(model_path(name))
            self.model_bot_name = name
        return self.model_bot

    @property
    def map_block(self) -> MapBlock:
        return self.map.map_block

    @map_block.setter
    def map_block(self, map_block: MapBlock) -> None:
        self.map.map_block = map_block
