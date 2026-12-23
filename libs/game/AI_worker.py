from pathlib import Path
from typing import Callable

from ..file_works.compilator import Compilator
from libs.math import Vector2, Position2, Size2
from .. import MapBlock, MapPlate, PLATE_SIZE, CORE
from ..snake_ai import DatasetRecorder
from .entitys import ClientPlayer

SV = 21
CONSTANTS = {
    "Grass": 00,
    "Wall": 10,

    "SelfHed": 11,
    "SelfSegment": 12,
    "Snake": 13,
    "Segment": 14,


    # пока что только 2 фрукта...
#    "Fruit": 20,
    "Fruit1": 21,
    "Fruit2": 22,
#    "Fruit3": 23,
#    "Fruit4": 24,
#    "Fruit5": 25,
}
SEE_PIPELINE = [10, 11, 12, 13, 14] + list(range(10)) + [00]

# CONSTANTS = {
#     "Grass": 1,
#     "Wall": 2,
#     "Fruit": 3,
#     "Snake": 4,
#     "Self": 5,
# }
# SEE_PIPELINE = [2, 4, 3, 1]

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

        if other == CONSTANTS["Grass"]:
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
                return True
            return False
        elif other // 10 % 10 == 2:
            fr = other % 10
            for entity in self.plate.entities:
                # Проверить тип фрукта по коду.
                match fr:
                    case 1:
                        return entity.entity_type == "ClientFruit" and entity.bonus_type == "growth"
                    case 2:
                        return entity.entity_type == "ClientFruit" and entity.bonus_type == "fruits"
                return True
            return False
        return False

    def __str__(self) -> str:
        return f"<DataOf_{self.plate.name}>"


class Snake:
    player: ClientPlayer
    action: str
    rd: dict = {
        'right': 1,
        'left': 3,
        'down': 2,
        'up': 0,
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
        return self.rd[self.player.direction_view]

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
    compilator: Compilator
    function: Callable
    dataset_recorder: DatasetRecorder | None

    def __init__(self, player: ClientPlayer):
        self.snake = Snake(player)
        self.map = Map(self.snake)
        self.compilator = Compilator(
            Path().cwd() / "python_compile_code.py"
        )
        self.compilator.set_constants(CONSTANTS)
        self.compilator.compile(
            Path().cwd() / "psevdo_code.py"
        )
        self.function = self.compilator.load()
        self.dataset_recorder = None

    def run(self):
        self.map.clear()
        self.function(self.snake, self.map)
        matr = self.map.get_matrix_map()
        action = self.snake.action

        if CORE.dataset_logging:
            if self.dataset_recorder is None:
                self.dataset_recorder = DatasetRecorder(Path.cwd() / "recordings")
            self.dataset_recorder.record(matr, action)

        self.snake.apply()

    def close(self):
        """Закрываем файл записи датасета, если он был открыт."""
        if self.dataset_recorder is not None:
            self.dataset_recorder.close()
            self.dataset_recorder = None

    @property
    def map_block(self) -> MapBlock:
        return self.map.map_block

    @map_block.setter
    def map_block(self, map_block: MapBlock) -> None:
        self.map.map_block = map_block
