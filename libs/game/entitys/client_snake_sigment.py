from libs import EntityToClientDTO, entity_animator_loader, PLATE_SIZE
from libs.animator_controller import EntityAnimator
from .snake_segment import SnakeSegment
from libs.math import Vector2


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

    def update_from_server(self, data: EntityToClientDTO):
        """Updates the fruit's state from server data.

        Args:
            data (EntityToClientDTO): The server data containing fruit information.
        """
        self.__move_on_positions__(data.position)
        self.color = data.color
        self.orientation = data.orientation
        if self.animator is not None:
            t = self.direction_view
            if self.color:
                t = f"{t[-1:]}_{self.color}"
                self.animator.shift_animation(0)
                self.animator.shift_animation(None)
            else:
                p = self.position // PLATE_SIZE
                self.animator.shift_animation((p.x + p.z) % 2)

            self.animator.set_type(t)

    @property
    def direction_view(self) -> str:
        if self.orientation == Vector2(1, 0):
            return "r_r"
        elif self.orientation == Vector2(0, 1):
            return "d_d"
        elif self.orientation == Vector2(-1, 0):
            return "l_l"
        elif self.orientation == Vector2(0, -1):
            return "u_u"

        if self.orientation == Vector2(1, -2):
            return "r_u"
        elif self.orientation == Vector2(2, 1):
            return "d_r"
        elif self.orientation == Vector2(-1, 2):
            return "l_d"
        elif self.orientation == Vector2(-2, -1):
            return "u_l"

        if self.orientation == Vector2(1, 2):
            return "r_d"
        elif self.orientation == Vector2(-2, -1):
            return "d_l"
        elif self.orientation == Vector2(-1, 2):
            return "l_u"
        elif self.orientation == Vector2(2, -1):
            return "u_r"

        return ""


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
