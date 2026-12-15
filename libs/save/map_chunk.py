from random import randint

from libs.math import Position2, Size2
from .map_plate import MapPlate, PLATE_SIZE, PLATE_SIZE_V, HALF_PLATE_SIZE_V

class MapChunk:
    """Represents a chunk of the map within a MapBlock.

    Attributes:
        id (int): Unique identifier for the chunk.
        name (str): The name of the chunk.
        position (Position2): The position of the chunk.
        size (Size2): The size of the chunk.
        map (list[list[MapPlate | None]]): The matrix of plates.
        height_map (list[list[int]]): A 2D matrix representing the height map.
        _fruits (list[]): list with fruits.
        _fruits_limit (int): The maximum amount of fruits to limit the chunk.
    """
    id: int = 1

    name: str
    position: Position2
    size: Size2
    map: list[
        list[
            MapPlate | None
        ]
    ]
    height_map: list[
        list[
            int
        ]
    ]
    _fruits: list
    _fruits_limit: int

    def __init__(self, name: str, size: Size2):
        """Initializes a new MapChunk instance.

        Args:
            name (str): The name of the chunk.
            size (Size2): The size of the chunk.
        """
        self.position = Position2()
        self.name = name
        self.size = size
        self.id = 0
        self.map = [
            [None] * self.size.x for _ in range(self.size.z)
        ]
        # self.height_map = [[None] * self.size.x for _ in range(self.size.z)]
        self._fruits = []
        self._fruits_limit = 2

    def set_plate_on(
            self,
            plate: MapPlate,
            position: Position2
    ) -> None:
        """Sets a plate at a specific position within the chunk.

        Args:
            plate (MapPlate): The plate to set.
            position (Position2): The position within the chunk.
        """
        if position in self.size:
            self.map[position.z][position.x] = plate

    @property
    def Name(self):
        """str: The name of the chunk.
        """
        return self.name

    def get_plate(
            self,
            position: Position2,
    ) -> MapPlate:
        """Gets the plate at the specified position.

        Args:
            position (Position2): The position to get the plate for.

        Returns:
            MapPlate: The plate at the specified position.

        Raises:
            ValueError: If the position is not within the chunk's size.
        """
        if position in self.size:
            return self.map[int(position.z)][int(position.x)]
        raise ValueError(f"{position} not in {self.size}")

    def get_height(
            self,
            position: Position2,
    ) -> int:
        """Gets the height at the specified position.

        Args:
            position (Position2): The position to get the height for.

        Returns:
            int: The height at the specified position.

        Raises:
            ValueError: If the position is not within the chunk's size.
        """
        if position in self.size:
            return self.height_map[int(position.z)][int(position.x)]
        raise ValueError(f"{position} not in {self.size}")

    @property
    def get_fruit_count(self) -> int:
        """Gets the number of fruits in the chunk."""
        return len(self._fruits)

    @property
    def get_fruit_limit(self) -> int:
        """Gets max amount of fruits in the chunk."""
        return self._fruits_limit

    def add_fruit(self, fruit, position_chunk) -> None:
        """Adds a fruit to the chunk.
        Args:
            fruit (): The fruit to add.
        """
        if len(self._fruits) == self._fruits_limit:
            raise
        self._fruits.append(fruit)
        position_start = position_chunk * self.size * PLATE_SIZE
        # print("MapChunk: chunk start on", position_start)
        # random_position_on_chunk = Position2(
        #     randint(0, self.size.x - 1),
        #     randint(0, self.size.z - 1)
        # )

        # Для быстрого теста
        # random_position_on_chunk = Position2(
        #     randint(2, 5),
        #     randint(2, 2)
        # )
        #random_position_on_chunk = Position2(3, 2)

        m = []
        for pos in self.size:
            plate = self.get_plate(pos)
            if len(plate.entities) != 0:
                continue
            height = self.get_height(pos)
            if height % 10 != 1:
                continue
            m.append(pos)

        if len(m) == 0:
            raise Exception(f"No position in this chunk to spawn.")

        random_position_on_chunk = m[randint(0, len(m)-1)]


        position_on_chunk = random_position_on_chunk * PLATE_SIZE_V + HALF_PLATE_SIZE_V
        # print("MapChunk: position on chunk", position_on_chunk)
        fruit.__move_on_positions__(position_start + position_on_chunk)

    def remove_fruits(self, fruit) -> None:
        """Removes fruits from the chunk."""
        self._fruits.remove(fruit)

    def __str__(self) -> str:
        """Returns a string representation of the chunk.

        Returns:
            str: The string representation.
        """
        return f"<{self.name}({self.id})>"

    def __copy__(self) -> "MapChunk":
        """Creates a copy of the MapChunk.

        Returns:
            MapChunk: The copy of the MapChunk.
        """
        map_chunk = MapChunk(self.name, self.size)
        map_chunk.position = self.position + 0
        map_chunk.id = MapChunk.id
        MapChunk.id += 1
        map_chunk.height_map = self.height_map.copy() # This is a shallow copy of the outer list, need to be careful
        map_chunk.__set_clone_map__(self.map)
        return map_chunk

    def __set_clone_map__(self, map: list[list[MapPlate | None]]) -> None:
        """Internal method to copy the plate matrix.

        Args:
            map (list[list[MapPlate | None]]): The matrix to copy from.
        """
        for x, z in self.size:
            map_plate = map[z][x]
            if map_plate.changeable or True: # копирование, вместо шаблонной болванки.
            # if map_plate is not None and hasattr(map_plate, 'changeable') and map_plate.changeable:
                map_plate = map_plate.__copy__()
            self.map[z][x] = map_plate

    def print_map_in_cli(self, line_count:int =2):
        ls = 0
        line_count = line_count + 2
        mp = [[] for _ in range(self.size.z * line_count)]
        for pos in self.size:
            p = self.get_plate(pos)
            lst = list(map(lambda x: str(x).split(".")[4][:-1], p.entities))
            for c, l in enumerate([str(p)] + lst + [""] * (line_count - len(lst) - 2)):
                if len(l) > 0 and l[0] == "<":
                    if p.name == "test_plate1":
                        s = f"|{l:<42}|"
                    elif p.name == "test_plate2":
                        s = f"|{l:>42}|"
                    else:
                        s = f"|{l:^42}|"
                else:
                    s = f"|{l:^42}|"
                mp[pos.z * line_count + c].append(s)
                if c == 0:
                    ls += len(s)
            if pos.x == 0:
                mp[(pos.z + 1) * line_count - 1] = [f"{"=" * ls}"]
                ls = 0
        for line in mp:
            for column in line:
                print(column, end="")
            print()
        print("\n\n")