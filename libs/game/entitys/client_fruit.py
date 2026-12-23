from libs.dtos.entity import EntityToClientDTO
from libs.loaders.entity_animator_loader import entity_animator_loader
from libs.animator_controller import EntityAnimator

from .fruit import Fruit, BonusType


class ClientFruit(Fruit):
    """Client-side fruit representation with its visual animator."""

    entity_type: str = "ClientFruit"
    animator: EntityAnimator | None

    def __init__(self, bonus_type: BonusType = "fruits"):
        super().__init__(bonus_type)
        self.animator = entity_animator_loader.get_new(self.animator_name)

    def update_from_server(self, data: EntityToClientDTO, animation_tick: int = 0):
        self.__move_on_positions__(data.position)
        if self.animator is not None:
            self.animator.set_type("idle")

    def set_scale(self, scale: float):
        if self.animator is not None:
            self.animator.set_scale(scale)

    def get_surface(self, animation_tick: int | None = None):
        if self.animator is None:
            return None
        return self.animator.get_surface(animation_tick)
