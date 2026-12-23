from libs import EntityToClientDTO, entity_animator_loader
from libs.animator_controller import EntityAnimator
from .snake_segment import SnakeSegment


class ClientSnakeSegment(SnakeSegment):
    """Client-side representation of a fruit.

    Handles visual rendering and animator updates for fruit entities.
    """

    entity_type: str = "ClientSnakeSegment"
    animator: EntityAnimator | None
    is_own: bool = False

    def __init__(self):
        """Initializes a new ClientFruit instance.
        """
        super().__init__(None)
        self.animator = entity_animator_loader.get_new("snake_segment_animator")

    def update_from_server(self, data: EntityToClientDTO, animation_tick: int = 0):
        """Updates the fruit's state from server data.

        Args:
            data (EntityToClientDTO): The server data containing fruit information.
        """
        moved = self.position != data.position
        self.__move_on_positions__(data.position)
        self.color = data.color
        self.orientation = data.orientation
        if self.animator is not None:
            self.animator.set_type(self.direction_view + self.color)
            if moved:
                self.animator.restart_animation(animation_tick)

    def set_zero(self):
        self.animator.tick._tick_ = 0

    @property
    def direction_view(self) -> str:
        if self.orientation.x > 0:
            self.last_direction_view = "right"
        elif self.orientation.x < 0:
            self.last_direction_view = "left"
        elif self.orientation.z > 0:
            self.last_direction_view = "down"
        elif self.orientation.z < 0:
            self.last_direction_view = "up"
        return self.last_direction_view[0]

    def set_scale(self, scale: float):
        """Sets the scale factor for the fruit's visual representation.

        Args:
            scale (float): The scale factor to apply.
        """
        if self.animator is not None:
            self.animator.set_scale(scale)

    def get_surface(self, animation_tick: int | None = None):
        """Gets the current surface for rendering the fruit.

        Returns:
            pygame.Surface | None: The current animation frame surface, or None if no animator.
        """
        if self.animator is None:
            return None
        return self.animator.get_surface(animation_tick)
