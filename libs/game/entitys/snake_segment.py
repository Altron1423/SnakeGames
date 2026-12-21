from libs import EntityToClientDTO
from libs.math import Position2, Vector2
from .entity import Entity
from player import Player

class SnakeSegment(Entity):
    """A single body segment that follows the player head."""

    entity_type: str = "SnakeSegment"
    color: str
    parent: Player

    def __init__(
        self,
        parent: Player,
        orientation: Vector2 | None = None,
        color: str = None
    ):
        super().__init__()
        self.parent = parent
        self.name = ""
        self.free_moving = False
        self.speed = 0
        if color is not None:
            self.color = color
        else:
            self.color = ""

        if orientation is not None:
            self.orientation = orientation.copy()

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

    def __copy__(self) -> "SnakeSegment":
        """Creates an independent copy of this segment."""
        segment: SnakeSegment = super().__copy__()
        segment.position = self.position.copy()
        segment.orientation = self.orientation.copy()
        segment.map_block = self.map_block
        segment.free_moving = self.free_moving
        segment.speed = self.speed
        return segment

    def get_parent(self):
        return self.parent