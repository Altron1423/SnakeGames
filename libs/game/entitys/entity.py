from __future__ import annotations

from libs import MapBlock, MapPlate, PLATE_SIZE, EntityToClientDTO
from libs.game.sub_classes import ProgressBar
from libs.game.sub_classes.progress_bar import TriggersDTO
from libs.math import Position2, Vector2

def get_sign(x: int | float) -> int:
    """Determines the sign of a number.

    Args:
        x (int | float): The number to check.

    Returns:
        int: 1 if x > 0, -1 if x < 0, and 0 otherwise.
    """
    if x > 0:
        return 1
    elif x < 0:
        return -1
    return 0

FIX_CORRECT_DOT = 3

class Entity:
    """Base class for all entities in the game.

    Contains common properties and behaviors for any entity, such as position,
    health, mana, and movement logic.
    """
    entity_type: str = "Entity"
    name: None | str
    id: int
    id_was_created: int = 0

    xp: ProgressBar
    raising_xp: float
    xp_boost: float
    lvl: int

    map_block: MapBlock | None = None
    _position: Position2
    orientation: Vector2
    speed_control: float
    speed: float
    free_moving: bool = True

    collision: Vector2
    step_height: int
    _was_initing: bool
    _is_dead: bool

    def __init__(self):
        """Initializes a new Entity instance with default values."""
        self.name = None
        self.id = Entity.id_was_created
        Entity.id_was_created += 1

        self.xp = ProgressBar(0, 1, unlimit=True)
        # self.xp.set_triggers(TriggersDTO(
        #     _limit=self.__lvl_up__
        # ))
        self.raising_xp = 1.05
        self.xp_boost = 1
        self.lvl = 1

        self._position = Position2()
        self.orientation = Vector2(1, 0)
        self.speed_control = 1
        self.speed = 8

        collision = 46
        self.collision = Vector2(collision, collision) // 2
        self.step_height = 10
        self._was_initing = False
        self._is_dead = False

    def add_xp(self, xp: int) -> None:
        """Adds experience points to the entity.

        Args:
            xp (int): The amount of experience to add (before boost).
        """
        self.xp += int(xp * self.xp_boost)

    def update(self):
        """Updates the entity's state, including attributes and movement."""
        self.__move__()

    def set_default(self, name: str, map_block: MapBlock, position: Position2):
        """Initializes the head and creates the remaining starting segments."""
        try:
            self._was_initing = True
            self.name = name
            self.transition_to(map_block)
            self.__move_on_positions__(position)
        except Exception as exc:
            self._was_initing = False
            raise exc
        return self


    def transition_to(self, map_block: MapBlock):
        """Transitions the entity to a new map block.

        Args:
            map_block (MapBlock): The target map block.
        """
        if not self._was_initing:
            raise
        if self.map_block == map_block:
            return
        if self.map_block is not None:
            self.transition_from()

        map_block.add_entity(self)

    def transition_from(self) -> bool:
        """Removes the entity from the current map block."""
        if not self._was_initing:
            raise
        if self.map_block is None:
            return False
        self.map_block.remove_entity(self)
        return True

    def get_light_data(self) -> EntityToClientDTO:
        """Retrieves data for light calculation.

        Returns:
            EntityToClientDTO: The DTO containing entity light data.
        """
        return EntityToClientDTO(
            class_type=self.entity_type,
            name=self.name,
            id=self.id,
            position=self.position,
            orientation=self.orientation,
            color=self.color
        )

    @classmethod
    def load_from_config(cls, dto) -> "Entity":
        """Loads an entity from a provided configuration DTO.

        Args:
            dto: The DTO containing entity configuration.

        Returns:
            Entity: The loaded entity instance.
        """
        entity = cls()
        entity.xp.set_limit(dto.to_first_lvlup)
        entity.raising_xp = dto.raising_xp
        entity.xp_boost = dto.xp_boost
        return entity


    def __move__(self):
        """Handles entity movement and collision detection."""
        if not self._was_initing:
            raise
        if self.free_moving:
            self.__move_free__()

    def __move_plate__(self) -> tuple[int, Entity | None]:
        """Moves the entity by one plate and reports a collected fruit."""
        if not self._was_initing:
            raise
        move_on = self.orientation * self.speed
        _, _, start_height = self.__get_info_positon__(self.position)
        new_position = self.position + move_on

        # Check map bounds before asking the map for the destination plate.
        if new_position not in self.map_block.size_coordinate:
            return -1, None

        _, new_plate, new_height = self.__get_info_positon__(new_position)
        if abs(new_height - start_height) > self.step_height:
            return -1, None

        entity_interact = None
        for entity in new_plate.entities:
            if entity.entity_type == "SnakeSegment":
                return -1, entity
            if entity.entity_type == "Player":
                return -1, entity
            if entity.entity_type == "Fruit":
                entity_interact = entity
                break

        # The entity must enter the fruit's cell before the caller handles it.
        self.__move_on_positions__(new_position)
        if entity_interact is not None:
            return 1, entity_interact
        return 0, None


    def __move_free__(self):
        """Свободно движение без привязки к сетке клеток"""
        if not self._was_initing:
            raise
        move_on = self.orientation * self.speed * self.speed_control
        _, start_plate, start_heigh = self.__get_info_positon__(self.position)
        for i in (Vector2(1, 0), Vector2(0, 1)):
            move_on_1d: Vector2 = move_on * i
            if move_on_1d.x != 0:
                collision = self.collision * i * get_sign(move_on_1d.x)
                correct_dots = (Vector2(0, self.collision.z-FIX_CORRECT_DOT), Vector2(0, -self.collision.z+FIX_CORRECT_DOT))
            elif move_on_1d.z != 0:
                collision = self.collision * i * get_sign(move_on_1d.z)
                correct_dots = (Vector2(self.collision.x-FIX_CORRECT_DOT, 0), Vector2(-self.collision.x+FIX_CORRECT_DOT, 0))
            else:
                continue
            new_position = self.position + move_on_1d + collision
            if not new_position in self.map_block.size_coordinate:
                continue

            for correct_dot in correct_dots:
                position_plate, new_plate, new_heigh = self.__get_info_positon__(new_position + correct_dot)
                position_plate += 1
                if move_on_1d.x < 0 or move_on_1d.z < 0:
                    position_plate += 72

                if abs(new_heigh - start_heigh) > self.step_height:
                    move_on_1d = (position_plate - self.position)*i
                    if move_on_1d.x > 0 or move_on_1d.z > 0:
                        move_on_1d -= collision
                    break

            self.__move_on_positions__(self.position + move_on_1d)

    def __move_on_positions__(self, position: Position2):
        if not self._was_initing:
            raise
        if (data := self.__get_info_positon__(self.position)) is not None:
            _, now_plate, _ = data
            now_plate.remove_entity(self)

        if (data := self.__get_info_positon__(position) )is not None:
            _, new_plate, _ = data
            new_plate.add_entity(self)
        self._position.set(position)# = position

    def __get_info_positon__(self, pos: Position2 = None) -> tuple[Position2 | Vector2, MapPlate, int]:
        """Helper method to get position info relative to the map structure.

        Args:
            pos (Position2, optional): The position to check. Defaults to self.position.

        Returns:
            tuple[Position2, MapPlate, int]: A tuple containing the position in plate, 
                                            the plate itself, and the height.
        """
        if pos is None:
            pos = self.position
        try:
            plate_position, map_plate, height = self.map_block.get_info_positon(pos)
        except AttributeError as err:
            print("Entity __get_info_positon__", err, self.map_block, self)
            raise err
        return plate_position * PLATE_SIZE, map_plate, height

    def __lvl_up__(self) -> None:
        """Handles the level up process when enough XP is gathered."""
        quantity, max_xp = self.xp.get_full(True)
        quantity -= max_xp
        max_xp = int(max_xp * self.raising_xp)
        self.xp.update(quantity, max_xp)
        self.lvl += 1

    def __copy__(self):
        """Creates a copy of the current entity.

        Returns:
            Entity: A copy of the entity.
        """
        to = self.__class__()
        to.name = self.name
        to.xp = self.xp.__copy__()
        to.raising_xp = self.raising_xp
        to.lvl = self.lvl
        to._position = self.position.copy()
        to.orientation = self.orientation.copy()
        to.speed = self.speed

        return to

    def dead(self):
        self._is_dead = True
        self.map_block.remove_entity(self)

    @property
    def position(self) -> Position2:
        """The position of the entity.
        Returns:
            Position2: The position of the entity.
        """
        return self._position.copy()


    def get_main_class(self):
        return self