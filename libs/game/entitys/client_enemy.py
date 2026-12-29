from __future__ import annotations

from libs import EntityToClientDTO, entity_animator_loader, PLATE_SIZE
from libs.math import Position2, Vector2
from .enemy import Enemy
from ...animator_controller import EntityAnimator


class ClientEnemy(Enemy):
    """Client-side entity with its own animator and optional child segments."""

    entity_type: str = "ClientEnemy"
    scaled_collision: Vector2
    last_direction_view: str
    animator: EntityAnimator | None
    color: str
    is_own: bool = False

    def __init__(self):
        super().__init__()
        self.animator = entity_animator_loader.get_new("snake_red_white_animator")
        self.last_direction_view = "down"
        self.scaled_collision = self.collision * 1
        self.color = ""

    def update_from_server(self, data: EntityToClientDTO):
        """Updates this entity and restarts its animation when it moves."""
        self.id = data.id
        self.name = data.name
        self.__move_on_positions__(data.position)
        self.orientation = data.orientation

        if self.color != data.color:
            self.color = data.color
            anim = entity_animator_loader.get_new(data.color + "_animator")
            if anim is not None:
                self.animator = anim

        if self.animator is not None:
            r = self.animator.set_type(self.preferential_orientation)
            self.animator.shift_animation((self.position // PLATE_SIZE).manhattan % 2)

    def set_scale(self, scale: float):
        if self.animator is not None:
            self.animator.set_scale(scale)
        self.scaled_collision = self.collision * scale

    def get_surface(self, animation_tick: int | None = None):
        """Gets the current surface for rendering the fruit.

        Returns:
            pygame.Surface | None: The current animation frame surface, or None if no animator.
        """
        if self.animator is None:
            return None
        return self.animator.get_surface(animation_tick)

    @property
    def preferential_orientation(self) -> str:
        return self.direction_view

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