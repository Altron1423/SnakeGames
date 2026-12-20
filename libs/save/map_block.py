from libs.save.map_chunk import MapChunk
from libs.save.map_plate import MapPlate, PLATE_SIZE
from libs.math import Size2, Position2, Vector2
from libs.dtos.entity import EntityToClientDTO

from random import choices
from collections import Counter

class MapBlock:
    """Represents a map block containing chunks and entities.

    Attributes:
        id (int): Unique identifier for the map block.
        size (Size2): The dimensions of the map block.
        size_coordinate (Size2): The size in pixels/coordinates.
        position (Position2): The position of the map block.
        name (str): The name of the map block.
        form (list[list[MapChunk | None]]): The matrix of chunks.
        players_in_game (list["Player"]): List of players in this block.
        players (dict[str, "Player"]): Dictionary of players by name.
        enemies (list["Enemy"]): List of enemies in this block.
        entities_dto (list[EntityToClientDTO]): DTOs for entities.
        entities_ranges (dict[tuple[str, str], int]): Distances between entities.
    """
    id: int = 1

    size: Size2
    size_chunk: Size2 | None
    size_coordinate: Size2
    position: Position2
    name: str
    form: list[
        list[
            MapChunk | None
        ]
    ]
    players_in_game: list["Player"]
    players:         dict[str, "Player"]
    enemies:         list["Enemy"]
    entities_dto:    list[EntityToClientDTO]
    entities_ranges: dict[tuple[str, str], int]
    fruits_on_chunk: dict[int, Position2]

    def __init__(self, size: Size2, name: str):
        """Initializes a new MapBlock instance.

        Args:
            size (Size2): The size of the block.
            name (str): The name of the block.
        """
        self.size = size
        self.size_chunk = None
        self.size_coordinate = Size2(1, 1)
        self.name = name
        self.position = Position2()
        self.id = 0
        self.form = []
        for z in range(size.z):
            self.form.append([None] * size.x)
        self.players_in_game = []
        self.players = {}
        self.enemies = []
        self.entities_dto = []
        self.entities_ranges = {}
        self.fruits_on_chunk = {}
        self.fruit_settings = None

    def set_form(self, form: list[list[MapChunk | None]]):
        """Sets the chunk matrix for the map block.

        Args:
            form (list[list[MapChunk | None]]): The new chunk matrix.
        """
        for z in range(self.size.z):
            for x in range(self.size.x):
                chunk = form[z][x]
                if chunk is None:
                    self.form[z][x] = None
                else:
                    self.set_chunk_on(chunk, Position2(x, z))

    def set_chunk_on(
            self,
            chunk: MapChunk | None,
            position: Position2
    ) -> None:
        """Sets a chunk at a specific position within the block.

        Args:
            chunk (MapChunk | None): The chunk to set.
            position (Position2): The position within the block.
        """
        if chunk is None:
            return
        if self.size_chunk is None:
            self.size_chunk = chunk.size
            self.size_coordinate.set(self.size * PLATE_SIZE * chunk.size)
        elif self.size_chunk != chunk.size:
            raise ValueError("Все чанки в map block должны быть одного размера")

        if position in self.size:
            self.form[position.z][position.x] = chunk

    def get_chunk(
            self,
            position: Position2,
    ) -> MapChunk:
        """Gets the chunk at the specified position.

        Args:
            position (Position2): The position to get the chunk for.

        Returns:
            MapChunk: The chunk at the specified position.

        Raises:
            ValueError: If the position is not within the block's size.
        """
        if position in self.size:
            return self.form[int(position.z)][int(position.x)]
        raise ValueError(f"{position} not in {self.size}")

    def update(self):
        """Updates the data for all entities in the block.

        If no players are in the block, no updates are performed.
        """
        if len(self.players_in_game) == 0 and False:
            return

        self.entities_dto = []
        self.entities_ranges = {}
        # for player in self.players_in_game:
        #     self.entities_dto.append(
        #         player.get_light_data()
        #     )
        for enemy in self.enemies:
            self.entities_dto.append(
                enemy.get_light_data()
            )

        for entity_1 in self.entities_dto:
            for entity_2 in self.entities_dto:
                if entity_1 == entity_2:
                    continue
                elif (entity_2.name, entity_1.name) in self.entities_ranges:
                    continue
                x1, z1 = entity_1.position
                x2, z2 = entity_2.position
                self.entities_ranges[(entity_1.name, entity_2.name)] = abs(x1 - x2) + abs(z1 - z2)

    def get_near_entity(
            self, name: str, max_range: int
    ) -> dict[str, int]:
        """Returns a dictionary of entities within a certain range of a given name.

        Args:
            name (str): The name of the entity to check proximity to.
            max_range (int): The maximum distance.

        Returns:
            dict[str, int]: A dictionary where keys are entity names and values are distances.
        """
        entities_ranges = {}
        # max_range *= max_range
        for pair in self.entities_ranges:
            if name in pair:
                if self.entities_ranges[pair] <= max_range:
                    if pair[0] == name:
                        second_name = pair[1]
                    else:
                        second_name = pair[0]
                    entities_ranges[second_name] = self.entities_ranges[pair]
        return entities_ranges

    def get_entity_dto(self):
        """Returns the list of entity DTOs.

        Returns:
            list[EntityToClientDTO]: The list of entity DTOs.
        """
        return self.entities_dto

    def add_entity(self, entity: "Entity", plate_add: bool=True):
        """Adds an entity to the block.

        Args:
            entity ("Entity"): The entity instance to add.
        """
        entity.map_block = self

        if entity in self.enemies: raise
        self.enemies.append(entity)

        if plate_add:
            d = self.get_info_positon(
                abs_position=entity.position,
            )
            if d is None:
                raise
            plate_position, plate, _ = d
            plate.add_entity(entity)

    def add_player(self, player: "Player"):
        """Adds a player to the block."""
        self.players_in_game.append(player)
        self.players[player.name] = player
        # self.add_entity(player, is_player=True)

    def remove_player(self, player: "Player"):
        """Removes a player from the block."""

        self.players_in_game.remove(player)
        self.players.pop(player.name)
        # self.remove_entity(player, is_player=True)


    def remove_entity(self, entity: "Entity", plate_remove: bool=True):
        """Removes an entity to the block.

        Args:
            entity ("Entity"): The entity instance to add.
        """
        entity.map_block = None

        # print("MapBlock ", self.enemies, entity)
        self.enemies.remove(entity)

        if plate_remove:
            d = self.get_info_positon(
                abs_position=entity.position,
            )
            if d is None:
                raise
            plate_position, plate, _ = d
            plate.remove_entity(entity)
            fruit_chunk_position = self.fruits_on_chunk.get(entity.id)
            if fruit_chunk_position is None:
                return
            self.fruits_on_chunk.pop(entity.id)
            chunk = self.get_chunk(fruit_chunk_position)
            chunk.remove_fruits(entity)

    def spawn_fruit(self) -> bool:
        """Choose the type independently of the size and density of its zones."""
        from ..game.entitys.fruit import Fruit, BONUS_SCORE_MAP, BONUS_TEXTURE_MAP

        if self.fruit_settings is None:
            return self.add_fruit(Fruit("fruits"))
        counts = Counter(e.bonus_type for e in self.enemies if e.entity_type == "Fruit")
        eligible = {}
        rules = self.fruit_settings
        if any(isinstance(c.fruit_weights, dict) and "*" in c.fruit_weights
               for row in self.form for c in row if c is not None):
            # Отображение на картах с общим слоем недавно добавленных видов фруктов
            rules = rules.copy()
            for kind in BONUS_SCORE_MAP:
                if kind in BONUS_TEXTURE_MAP and kind not in rules:
                    rules[kind] = dict(enabled=True, weight=40, limit=4)
        for kind, rule in rules.items():
            if not rule["enabled"] or rule["weight"] <= 0 or counts[kind] >= rule["limit"]:
                continue
            if kind not in BONUS_SCORE_MAP or kind not in BONUS_TEXTURE_MAP:
                raise ValueError(f"Unknown fruit: {kind}")
            if any(next(chunk.fruit_cells(kind), None) is not None
                   for row in self.form for chunk in row if chunk is not None):
                eligible[kind] = rule["weight"]
        if not eligible:
            return False
        kind = choices(list(eligible), weights=list(eligible.values()), k=1)[0]
        return self.add_fruit(Fruit(kind))

    def add_fruit(self, fruit) -> bool:
        """Choose across the entire block so weights also work across chunk borders."""
        cells, weights = [], []
        for origin in self.size:
            chunk = self.get_chunk(origin)
            if chunk is None:
                continue
            for local, weight in chunk.fruit_cells(fruit.bonus_type):
                cells.append((origin, chunk, local))
                weights.append(weight)
        if not cells:
            return False
        origin, chunk, local = choices(cells, weights=weights, k=1)[0]
        cell = origin * chunk.size + local
        fruit.set_default(name="", map_block=self, position=cell * PLATE_SIZE + PLATE_SIZE // 2)
        chunk.add_fruit(fruit)
        self.fruits_on_chunk[fruit.id] = origin
        return True

    def get_info_positon(
            self,
            abs_position:       Position2 | None = None,
            abs_plate_position: Position2 | None = None,
    ) -> tuple[Position2 | Vector2, MapPlate, int] | None:
        if abs_plate_position is None:
            if abs_position is None:
                return None
            abs_plate_position = abs_position // PLATE_SIZE

        if self.size_chunk is None:
            return None
        cx, x = divmod(abs_plate_position.x, self.size_chunk.x)
        cz, z = divmod(abs_plate_position.z, self.size_chunk.z)
        chunk_position = Position2(cx, cz)
        plate_position = Position2(x, z)
        chunk = self.get_chunk(chunk_position)
        return abs_plate_position, chunk.get_plate(plate_position), chunk.get_height(plate_position)

    @property
    def Size(self):
        """Size2: The size of the map block."""
        return self.size

    @Size.setter
    def Size(self, size: Size2):
        """Sets the size of the map block."""
        self.size = size
        self.size_coordinate = size * PLATE_SIZE

    @property
    def Name(self):
        """str: The name of the map block."""
        return self.name

    def __str__(self) -> str:
        """Returns a string representation of the block.

        Returns:
            str: The string representation.
        """
        return f"<{self.name}({self.id})>"

    def __copy__(self) -> "MapBlock":
        """Creates a copy of the MapBlock.

        Returns:
            MapBlock: The copy of the MapBlock.
        """
        map_block = MapBlock(self.size, self.name)
        map_block.size_chunk = self.size_chunk
        map_block.fruit_settings = self.fruit_settings
        map_block.id = MapBlock.id
        MapBlock.id += 1
        map_block.size_coordinate = self.size_coordinate
        map_block.__set_clone_form__(self.form)
        return map_block

    def __set_clone_form__(self, form: list[list[MapChunk | None]]) -> None:
        """Internal method to copy the chunk matrix.

        Args:
            form (list[list[MapChunk | None]]): The matrix to copy from.
        """
        for x, z in self.size:
            if form[z][x] is not None:
                self.form[z][x] = form[z][x].__copy__()
